from __future__ import annotations

from collections import defaultdict, deque

from .assembly import ContextAssembler, duplicate, history_budget
from .backend import JSONBackend
from .config import HistoricalContextConfig
from .maintenance import relevance, terms
from .metrics import Metrics
from .schema import RELATIONS, ROLE_TYPES
from .storage import FileStore, estimate_tokens


class RoleAwareContextSelector:
    def __init__(self, store: FileStore, llm: JSONBackend, config: HistoricalContextConfig, metrics: Metrics):
        self.store, self.llm, self.config, self.metrics = store, llm, config, metrics

    @staticmethod
    def expand(state: dict, seeds: list[str], *, depth: int = 1, relations: set[str] | None = None,
               direction: str = "both", max_nodes: int = 48, allowed_types: set[str] | None = None) -> dict[str, list[dict]]:
        if not 0 <= depth <= 2 or direction not in {"incoming", "outgoing", "both"}:
            raise ValueError("invalid expansion bounds")
        permitted = RELATIONS if relations is None else relations
        if permitted - RELATIONS:
            raise ValueError("unknown expansion relation")
        adjacency = defaultdict(list)
        for edge in state["edges"]:
            if edge["relation"] not in permitted:
                continue
            if direction in {"both", "outgoing"}:
                adjacency[edge["source"]].append((edge["target"], edge))
            if direction in {"both", "incoming"}:
                adjacency[edge["target"]].append((edge["source"], edge))
        paths: dict[str, list[dict]] = {key: [] for key in seeds[:max_nodes] if key in state["nodes"]}
        queue = deque((key, 0) for key in paths)
        while queue and len(paths) < max_nodes:
            current, hops = queue.popleft()
            if hops >= depth:
                continue
            for target, edge in adjacency[current]:
                node = state["nodes"][target]
                if target in paths or node["metadata"]["validity"] in {"invalid", "superseded"}:
                    continue
                if allowed_types is not None and node["node_type"] not in allowed_types:
                    continue
                paths[target] = [*paths[current], edge]
                queue.append((target, hops + 1))
                if len(paths) >= max_nodes:
                    break
        return paths

    async def select(self, role: str, mandatory: str, original_history: str, round_id: str, *, query_context: str | None = None) -> str:
        if role not in ROLE_TYPES:
            raise ValueError("executor cannot retrieve historical nodes")
        state = self.store.snapshot()
        historical = {key: n for key, n in state["nodes"].items() if n["node_type"] == ROLE_TYPES[role] and n["source"]["round_id"] != round_id and n["metadata"]["validity"] not in {"invalid", "superseded"} and n["metadata"]["reliability"] != "invalid"}
        if not historical:
            self.metrics.add("history", role=role, round_id=round_id, original_history_tokens=estimate_tokens(original_history), injected_history_tokens=0, raw_retrieval_tokens=0, selected_nodes=[])
            return ""
        query = await self.llm("generate_query", {
            "instructions": "Return {queries:[string], topics:[string], evidence_types:[string], mandatory_contains:[string], max_hops:1|2, relations:[relation]}. Identify only missing useful history; empty queries allowed. Default max_hops=1; request 2 only for evidence dependencies. Mandatory context is for query/deduplication only, never graph storage.",
            "role": role, "allowed_node_types": [ROLE_TYPES[role]], "mandatory_context": mandatory if query_context is None else query_context,
        })
        search = terms(" ".join(query.get("queries", []) + query.get("topics", []) + query.get("evidence_types", [])))
        if not search:
            self._empty(role, round_id, original_history)
            return ""
        anchors = [n for n in state["nodes"].values() if n["node_type"] == "semantic_anchor" and relevance(search, n)]
        anchors.sort(key=lambda n: (-relevance(search, n), n["node_id"]))
        anchor_ids = {n["node_id"] for n in anchors[:self.config.max_anchors]}
        seeds = [n["node_id"] for n in historical.values() if anchor_ids.intersection(n["anchors"])]
        # Lexical context fallback also handles reports with no extracted anchor.
        seeds += [n["node_id"] for n in historical.values() if relevance(search, n) and n["node_id"] not in seeds]
        seeds.sort(key=lambda key: (-relevance(search, historical[key]), key))
        relations = set(query.get("relations", ["verifies", "depends_on", "supports", "revalidates", "supersedes", "contradicts", "related_to"]))
        requested = query.get("max_hops", self.config.default_expansion_depth)
        if type(requested) is not int or not 1 <= requested <= 2:
            raise ValueError("invalid query depth")
        paths = self.expand(state, seeds, depth=min(requested, self.config.max_expansion_depth), relations=relations,
            max_nodes=self.config.max_candidates, allowed_types={"audit_context", "execution_context"})
        candidates = [dict(node_id=key, summary=n["content"]["summary"], search_description=n["content"]["search_description"],
            source_role=n["source"]["role"], round_id=n["source"]["round_id"], reliability=n["metadata"]["reliability"], validity=n["metadata"]["validity"],
            anchors=n["anchors"], relation_path=paths[key], token_estimate=n["token_estimate"]) for key in paths if (n := historical.get(key)) is not None]
        if not candidates:
            self._empty(role, round_id, original_history)
            return ""
        budget = history_budget(self.config, role, mandatory, original_history, sum(c["token_estimate"].get("summary", 0) for c in candidates))
        selection = await self.llm("select_nodes", {
            "instructions": "Choose only useful nonduplicate history. Empty selection is valid. Return {selected_nodes:[{node_id,read_level:'summary|details|raw|full_raw',reason,already_in_mandatory:false,duplicate:false}],rejected_nodes:[{node_id,reason}],raw_requests:[]}. Prefer summary, then details; raw only for ambiguity/conflict/original evidence. Full raw only with an explicit reason needing the entire report. Raw requests may upgrade a selected node using {node_id,read_level,reason}. Executor history remains claims. Never fill a token budget for its own sake.",
            "role": role, "already_in_mandatory": query.get("mandatory_contains", []), "query": query, "candidates": candidates, "history_token_budget": budget,
        })
        entries, raw_tokens = self.resolve(selection, role, mandatory, state, {c["node_id"] for c in candidates}, budget)
        rendered = ContextAssembler.render(role, entries)
        if estimate_tokens(rendered) > budget:
            compact = await self.llm("compact_selection", {
                "instructions": "The selection exceeded the history budget including provenance/wrapper. Return the same selection schema with a smaller combination; prefer summary or empty. No mandatory context may be removed.",
                "candidates": candidates, "previous_selection": selection, "history_token_budget": budget,
            })
            entries, extra = self.resolve(compact, role, mandatory, state, {c["node_id"] for c in candidates}, budget)
            raw_tokens += extra
            rendered = ContextAssembler.render(role, entries)
        # Enforce budget on the exact serialized injection, including provenance.
        while entries and estimate_tokens(rendered) > budget:
            entries.pop()
            rendered = ContextAssembler.render(role, entries)
        self.metrics.add("history", role=role, round_id=round_id, original_history_tokens=estimate_tokens(original_history),
            injected_history_tokens=estimate_tokens(rendered), raw_retrieval_tokens=raw_tokens,
            selected_nodes=[{"node_id": n["node_id"], "read_level": level} for n, _, level in entries], selection=selection)
        return rendered

    def _empty(self, role: str, round_id: str, original_history: str) -> None:
        self.metrics.add("history", role=role, round_id=round_id, original_history_tokens=estimate_tokens(original_history),
            injected_history_tokens=0, raw_retrieval_tokens=0, selected_nodes=[])

    def resolve(self, selection: dict, role: str, mandatory: str, state: dict, allowed: set[str], budget: int) -> tuple[list[tuple[dict, str, str]], int]:
        chosen = selection.get("selected_nodes")
        if not isinstance(chosen, list):
            raise ValueError("invalid node selection")
        upgrades = {r["node_id"]: r for r in selection.get("raw_requests", [])}
        entries, seen, used_ids, raw_tokens = [], [], set(), 0
        for original in chosen:
            request = {**original, **upgrades.get(original["node_id"], {})}
            key, level = request["node_id"], request["read_level"]
            if key not in allowed or key not in state["nodes"]:
                raise ValueError("selection is outside permitted candidates")
            node = state["nodes"][key]
            if node["node_type"] != ROLE_TYPES[role]:
                raise ValueError("role history whitelist violation")
            if key in used_ids or request.get("already_in_mandatory") or request.get("duplicate"):
                continue
            used_ids.add(key)
            if level not in {"summary", "details", "raw", "full_raw"} or not request.get("reason"):
                raise ValueError("read level and reason required")
            # Even summaries require live, hash-verified provenance. Never invent
            # details from a summary when the underlying evidence has disappeared.
            for ref in node["raw_refs"]:
                self.store.archive.resolve(ref)
            text = node["content"]["summary"] if level == "summary" else "\n".join(self.store.archive.resolve(r, level) for r in node["raw_refs"])
            if level in {"raw", "full_raw"}:
                raw_tokens += estimate_tokens(text)
            if duplicate(node["content"]["summary"], mandatory, seen):
                continue
            if estimate_tokens(text) > budget:
                text, level = node["content"]["summary"], "summary"
            seen.append(" ".join(text.split()).casefold())
            entries.append((node, text, level))
        return entries, raw_tokens
