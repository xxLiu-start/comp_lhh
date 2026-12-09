"""Incremental LLM graph operations with extractive, line-addressed evidence."""
from __future__ import annotations

from copy import deepcopy
import re

from .backend import JSONBackend
from .schema import ContextNode, ContextEdge
from .storage import FileStore, digest, estimate_tokens, read_text, scoped_path


def terms(text: str) -> set[str]:
    words = set(re.findall(r"[a-z0-9_./-]+", text.lower()))
    # Character bigrams also retrieve Chinese topics without a tokenizer service.
    for span in re.findall(r"[\u4e00-\u9fff]+", text):
        words.update(span[i:i + 2] for i in range(max(1, len(span) - 1)))
    return words


def relevance(query: set[str], node: dict) -> int:
    content = node["content"]
    return len(query & terms(" ".join([content["title"], content["search_description"], content["summary"], *content.get("aliases", []), *node["metadata"].get("task_tags", [])])))


class GraphMaintainer:
    def __init__(self, store: FileStore, llm: JSONBackend, max_candidates: int = 48, max_anchors: int = 64):
        self.store, self.llm = store, llm
        self.max_candidates, self.max_anchors = max_candidates, max_anchors

    async def ingest(self, role: str, round_id: str, raw_file: str, *, completion_key: str = "", trusted_audit: bool = True) -> None:
        if role not in {"executor", "auditor"}:
            raise ValueError("only execution/audit reports are optional graph sources")
        text = read_text(scoped_path(self.store.root, raw_file))
        processed = f"{role}:{round_id}:{digest(text)}"
        state = self.store.snapshot()
        if processed in state["processed"]:
            return
        query = terms(text)
        ranked = sorted(state["nodes"].values(), key=lambda n: (-relevance(query, n), n["node_id"]))
        related = [n for n in ranked if n["node_type"] != "semantic_anchor" and relevance(query, n)][:self.max_candidates]
        anchors = [n for n in ranked if n["node_type"] == "semantic_anchor" and relevance(query, n)][:self.max_anchors]
        result = await self.llm("maintain_graph", {
            "instructions": (
                "Split ONLY the new report's historical actions/results/audits into independently retrievable semantic fragments. "
                "Never extract role prompts, original instructions, current task contract/state, or acceptance instructions. "
                "Summary MUST be an exact contiguous quote from its inclusive 1-based line range; details are derived from those lines by code. "
                "Do not invent facts. Search descriptions are retrieval hints only. Reuse anchors by existing node_id or topic title. "
                "Do not link adjacent rounds without semantic evidence. Execution statements start claimed; unknown if uncertain. "
                "Independent verification requires an explicit verbatim independent_evidence quote in an audit fragment. "
                "Use local keys for new fragments; relation endpoints may use these keys or listed existing IDs. "
                "Relations involving old nodes must be justified by an exact evidence_quote from this report. "
                "Return {fragments:[{key,title,summary,search_description,start_line,end_line,anchors:[string|{title,aliases:[string]}],task_tags:[string],"
                "reliability:'claimed|verified|disputed|invalid|unknown',independent_evidence?:string}],"
                "relations:[{source,target,relation,reason,evidence_quote}]}. Empty arrays are allowed. "
                "Supported relations: verifies, depends_on, supports, revalidates, supersedes, contradicts, related_to. "
                "Suggest merges using related_to, preserve evidence. Do not emit unrestricted file or node edits."
            ),
            "role": role, "round_id": round_id,
            "report_lines": [{"line": i, "text": line} for i, line in enumerate(text.splitlines(), 1)],
            "related_nodes": [{k: n[k] for k in ("node_id", "node_type", "source", "content", "metadata", "anchors")} for n in related],
            "existing_anchors": [{"node_id": n["node_id"], "title": n["content"]["title"], "aliases": n["content"].get("aliases", [])} for n in anchors],
        })
        self.apply_operations(state, result, role, round_id, raw_file, [processed, completion_key] if completion_key else processed, trusted_audit=trusted_audit)

    def apply_operations(self, state: dict, operations: dict, role: str, round_id: str, raw_file: str, processed: str | list[str], *, trusted_audit: bool = True) -> None:
        if set(operations) - {"fragments", "relations"} or not isinstance(operations.get("fragments"), list) or not isinstance(operations.get("relations", []), list):
            raise ValueError("invalid graph operations")
        records, edges, aliases = [], [], {}
        known = deepcopy(state["nodes"])
        counters = {p: max([int(key[1:]) for key in known if key.startswith(p)] or [0]) for p in "AET"}

        def new_id(prefix: str) -> str:
            counters[prefix] += 1
            return f"{prefix}{counters[prefix]:03d}"

        raw = read_text(scoped_path(self.store.root, raw_file))
        lines = raw.splitlines(keepends=True)
        for fragment in operations["fragments"]:
            key = fragment["key"]
            if not isinstance(key, str) or not key or key in aliases or key in known:
                raise ValueError("duplicate/ambiguous fragment key")
            start, end = fragment["start_line"], fragment["end_line"]
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
                raise ValueError("invalid fragment line range")
            quote = "".join(lines[start - 1:end])
            summary = fragment["summary"]
            if not isinstance(summary, str) or not summary.strip() or summary not in quote:
                raise ValueError("ungrounded summary")
            if len(quote) > 4000 and len(operations["fragments"]) == 1:
                raise ValueError("whole-report node rejected; split semantic fragments")
            kind = "audit_context" if role == "auditor" else "execution_context"
            duplicate = next((n for n in known.values() if n["node_type"] == kind and any(r["content_hash"] == digest(quote) for r in n["raw_refs"])), None)
            if duplicate:
                aliases[key] = duplicate["node_id"]
                continue
            node_id = new_id("A" if role == "auditor" else "E")
            ref = self.store.archive.reference(raw_file, node_id, start, end)
            independent = fragment.get("independent_evidence", "")
            if independent and (role != "auditor" or independent not in quote):
                raise ValueError("ungrounded independent audit evidence")
            reliability = fragment.get("reliability", "unknown")
            if role == "executor" and reliability == "verified":
                reliability = "claimed"
            if role == "auditor" and reliability == "verified" and not independent:
                reliability = "unknown"
            if role == "auditor" and not trusted_audit:
                reliability, independent = "unknown", ""
            anchor_ids = []
            for topic_value in fragment.get("anchors", []):
                topic = topic_value.get("title") if isinstance(topic_value, dict) else topic_value
                topic_aliases = topic_value.get("aliases", []) if isinstance(topic_value, dict) else []
                if not isinstance(topic, str) or not topic.strip():
                    raise ValueError("invalid semantic topic")
                if not isinstance(topic_aliases, list) or not all(isinstance(alias, str) and alias.strip() for alias in topic_aliases):
                    raise ValueError("invalid semantic aliases")
                anchor = next((n for n in known.values() if n["node_type"] == "semantic_anchor" and (n["node_id"] == topic or topic.casefold() in [n["content"]["title"].casefold(), *[a.casefold() for a in n["content"].get("aliases", [])]])), None)
                if anchor is None:
                    aid = new_id("T")
                    anchor = ContextNode(aid, "semantic_anchor", {"role": role, "round_id": round_id, "report_id": raw_file},
                        {"title": topic, "summary": topic, "search_description": topic, "aliases": topic_aliases},
                        {"task_tags": fragment.get("task_tags", []), "applicable_roles": ["manager", "auditor"], "reliability": "unknown", "validity": "active"}).to_dict()
                    known[aid] = anchor
                    records.append(anchor)
                anchor_ids.append(anchor["node_id"])
                edges.append(ContextEdge(node_id, anchor["node_id"], "about", f"Semantic topic: {topic}", [ref]).to_dict())
            record = ContextNode(node_id, kind, {"role": role, "round_id": round_id, "report_id": raw_file},
                {"title": fragment["title"], "summary": summary, "search_description": fragment["search_description"], "details": {"independent_evidence": independent}},
                {"task_tags": fragment.get("task_tags", []), "applicable_roles": ["manager" if role == "auditor" else "auditor"], "reliability": reliability, "validity": "active"},
                list(dict.fromkeys(anchor_ids)), [ref], token_estimate={"summary": estimate_tokens(summary), "details": estimate_tokens(quote), "raw": estimate_tokens(quote)}).to_dict()
            records.append(record)
            known[node_id] = record
            aliases[key] = node_id
        for relation in operations.get("relations", []):
            source = aliases.get(relation["source"], relation["source"])
            target = aliases.get(relation["target"], relation["target"])
            evidence = relation.get("evidence_quote", "")
            if not evidence or evidence not in raw:
                raise ValueError("relationship evidence is missing")
            # Bind evidence to an archived fragment, not a free-form LLM assertion.
            evidence_node = next((n for n in records if any(r["raw_file"] == raw_file and evidence in self.store.archive.resolve(r) for r in n["raw_refs"])), None)
            if evidence_node is None:
                raise ValueError("relation evidence must belong to a new fragment")
            edge = ContextEdge(source, target, relation["relation"], relation["reason"], evidence_node["raw_refs"])
            edge.validate(known)
            if edge.relation == "about":
                raise ValueError("about edges are generated by code")
            edges.append(edge.to_dict())
            if edge.relation in {"verifies", "revalidates"}:
                if role != "auditor":
                    raise ValueError("only a new audit can verify execution")
                audit = known[source]
                if audit["metadata"]["reliability"] != "verified" or not audit["content"].get("details", {}).get("independent_evidence") or evidence not in "\n".join(self.store.archive.resolve(r) for r in audit["raw_refs"]):
                    raise ValueError("verification requires independent audit evidence")
                updated = deepcopy(known[target])
                if updated["metadata"]["reliability"] != "verified":
                    updated["metadata"]["reliability"] = "verified"
                    self._update(records, state, known, updated)
            elif edge.relation == "supersedes":
                updated = deepcopy(known[target])
                updated["metadata"]["validity"] = "superseded"
                self._update(records, state, known, updated)
            elif edge.relation == "contradicts":
                for node_id in (source, target):
                    updated = deepcopy(known[node_id])
                    updated["metadata"].update(validity="disputed", reliability="disputed")
                    self._update(records, state, known, updated)
        self.store.commit(records, edges, processed=processed, expected_revision=state["revision"])

    @staticmethod
    def _update(records: list[dict], state: dict, known: dict, updated: dict) -> None:
        node_id = updated["node_id"]
        if node_id in state["nodes"]:
            updated["version"] = state["nodes"][node_id]["version"] + 1
        records[:] = [n for n in records if n["node_id"] != node_id]
        records.append(updated)
        known[node_id] = updated
