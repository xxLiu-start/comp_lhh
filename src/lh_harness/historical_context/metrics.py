"""Keep provider usage separate from prompt estimates; never invent billed usage."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .storage import atomic_json, estimate_tokens


def provider_usage(result: Any) -> dict[str, int] | None:
    if result.status in {'timeout','cancelled'}:
        return None
    for line in result.actions_log.splitlines():
        try:terminal=json.loads(line)
        except (ValueError,TypeError):continue
        if isinstance(terminal,dict) and terminal.get('type')=='result' and terminal.get('is_error') and terminal.get('subtype')!='error_max_turns':
            # Synthetic CLI API errors often carry all-zero usage, which is
            # not evidence that an interrupted/retried provider call was free.
            return None
    def normalized(value: Any) -> dict[str, int] | None:
        if not isinstance(value, dict):
            return None
        inp = value.get("input_tokens", value.get("prompt_tokens"))
        out = value.get("output_tokens", value.get("completion_tokens"))
        if type(inp) is int and type(out) is int:
            inp += sum(value.get(key, 0) for key in ("cache_read_input_tokens", "cache_creation_input_tokens") if type(value.get(key, 0)) is int)
            return {"input_tokens": inp, "output_tokens": out, "total_tokens": inp + out}
        return None
    aggregates=[]
    for line in result.actions_log.splitlines():
        try:record=json.loads(line)
        except (ValueError,TypeError):continue
        if not isinstance(record,dict) or record.get('type')!='result' or not isinstance(record.get('modelUsage'),dict):continue
        models=list(record['modelUsage'].values())
        if models and all(isinstance(m,dict) and type(m.get('inputTokens')) is int and type(m.get('outputTokens')) is int for m in models):
            inputs=sum(m['inputTokens']+sum(m.get(k,0) for k in ['cacheReadInputTokens','cacheCreationInputTokens'] if type(m.get(k,0)) is int) for m in models)
            outputs=sum(m['outputTokens'] for m in models)
            aggregates.append({'input_tokens':inputs,'output_tokens':outputs,'total_tokens':inputs+outputs})
    if aggregates:
        return {key:sum(value[key] for value in aggregates) for key in aggregates[0]}
    direct = normalized(result.metadata.get("usage"))
    if direct:
        return direct
    usages = []
    for line in result.actions_log.splitlines():
        try:
            record = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(record, dict):
            continue
        # Codex turn.completed and Claude result contain aggregate usage. Avoid
        # counting streaming deltas and cumulative snapshots more than once.
        if record.get("type") in {"turn.completed", "result"}:
            usage = normalized(record.get("usage"))
            if usage:
                usages.append(usage)
    if not usages:
        return None
    return {key: sum(item[key] for item in usages) for key in usages[0]}


class Metrics:
    def __init__(self, path: Path):
        self.path = path
        try:
            self.records = json.loads(path.read_text())["records"]
        except FileNotFoundError:
            self.records = []

    def add(self, kind: str, **values: Any) -> None:
        self.records.append({"kind": kind, **values})
        atomic_json(self.path, self.report())

    def episode(self, kind: str, prompt: str, result: Any, elapsed: float = 0, *, purpose: str | None = None) -> None:
        from ..auditor_agent import VISIBLE_OUTPUT_KEYS
        from ..agent_logs import visible_output
        output = next((result.metadata[k] for k in VISIBLE_OUTPUT_KEYS if isinstance(result.metadata.get(k), str)), None)
        output = output if output is not None else (visible_output(result.actions_log) or result.actions_log)
        self.add(kind, estimated_input_tokens=estimate_tokens(prompt), estimated_output_tokens=estimate_tokens(output), provider_usage=provider_usage(result), elapsed_seconds=elapsed,
                 provider_usage_scope='cli_modelUsage_including_background' if '"modelUsage"' in result.actions_log else 'adapter_or_cli_result_usage',
                 **({"purpose": purpose} if purpose is not None else {}))

    def report(self) -> dict:
        calls = [r for r in self.records if "estimated_input_tokens" in r]
        actual = [r["provider_usage"] for r in calls if r.get("provider_usage") is not None]
        by_kind = {}
        for record in calls:
            group = by_kind.setdefault(record["kind"], {"estimated_input_tokens": 0, "estimated_output_tokens": 0, "elapsed_seconds": 0.0, "provider_tokens_known": 0, "calls": 0})
            group["estimated_input_tokens"] += record["estimated_input_tokens"]
            group["estimated_output_tokens"] += record.get("estimated_output_tokens", 0)
            group["elapsed_seconds"] += record.get("elapsed_seconds", 0)
            group["provider_tokens_known"] += (record.get("provider_usage") or {}).get("total_tokens", 0)
            group["calls"] += 1
        graph_kinds = {'graph_maintenance','retrieval','utility_audit'}
        def total_usage(records):
            return sum(r['provider_usage']['total_tokens'] for r in records) if all(r.get('provider_usage') is not None for r in records) else None
        graph_calls = [r for r in calls if r['kind'] in graph_kinds]
        agent_calls = [r for r in calls if r['kind'] not in graph_kinds]
        costs = {'graph_maintenance_tokens':total_usage([r for r in graph_calls if r['kind']=='graph_maintenance']),
                 'graph_retrieval_tokens':total_usage([r for r in graph_calls if r['kind']=='retrieval']),
                 'graph_utility_tokens':total_usage([r for r in graph_calls if r['kind']=='utility_audit']),
                 'graph_total_tokens':total_usage(graph_calls), 'agent_tokens':total_usage(agent_calls),
                 'total_tokens':total_usage(calls),
                 'graph_provider_tokens_known':sum((r.get('provider_usage') or {}).get('total_tokens',0) for r in graph_calls),
                 'graph_unknown_usage_calls':sum(r.get('provider_usage') is None for r in graph_calls),
                 'graph_estimated_tokens':sum(r['estimated_input_tokens']+r.get('estimated_output_tokens',0) for r in graph_calls)}
        construction = [r for r in self.records if r['kind'] in {'construction','construction_rejected'}]
        sessions = [r for r in self.records if r['kind'] in {'active_retrieval','active_retrieval_failure'}]
        quality = [r for r in self.records if r['kind']=='utility']
        v4_sources = [r for r in self.records if r["kind"] == "context_graph_source_ready"]
        v4_retrieval = [r for r in self.records if r["kind"] == "context_graph_retrieval"]
        v4_research = {
            "sources_ready": len(v4_sources),
            "source_failures": sum(r["kind"] == "context_graph_construction_error" for r in self.records),
            "episode_roots_created": sum(r["kind"] == "context_graph_episode_root_created" for r in self.records),
            "experience_nodes_created": sum(r["kind"] == "context_graph_node_created" for r in self.records),
            "chunks_skipped": sum(r["kind"] == "context_graph_chunk_skipped" for r in self.records),
            "chunk_batch_retries": sum(r["kind"] == "context_graph_chunk_batch_retry" for r in self.records),
            "embedding_nodes_indexed": sum(r.get("count", 0) for r in self.records if r["kind"] == "context_graph_embeddings_indexed"),
            "embedding_input_tokens": sum(r.get("input_tokens", 0) for r in self.records if r["kind"] in {"context_graph_embeddings_indexed", "context_graph_query_embeddings"}),
            "retrieval_sessions": len(v4_retrieval),
            "bm25_candidates": sum(r.get("bm25_candidate_count", 0) for r in v4_retrieval),
            "semantic_candidates": sum(r.get("semantic_candidate_count", 0) for r in v4_retrieval),
            "episode_root_candidates": sum(r.get("episode_root_candidate_count", 0) for r in v4_retrieval),
            "navigation_hops": sum(r.get("navigation_hops", 0) for r in v4_retrieval),
            "navigation_nodes_visited": sum(r.get("navigation_nodes_visited", 0) for r in v4_retrieval),
            "selected_nodes": sum(len(r.get("selected_node_ids", [])) for r in v4_retrieval),
            "expanded_nodes": sum(len(r.get("expanded_node_ids", [])) for r in v4_retrieval),
            "injected_nodes": sum(len(r.get("injected_node_ids", [])) for r in v4_retrieval),
            "retrieval_errors": sum(
                r["kind"] in {"context_graph_retrieval_error", "active_retrieval_failure"}
                or (r["kind"] == "context_graph_retrieval"
                    and r.get("stop_reason") in {
                        "no_graph_candidates", "model_selected_no_context",
                        "context_budget_exhausted",
                    })
                for r in self.records
            ),
        }
        research = {'construction':{k:sum(r.get(k,0) for r in construction) for k in ['nodes_created','nodes_validated','nodes_rejected','relations_created','relations_validated']},
            'active_retrieval':{k:sum(r.get(k,0) for r in sessions) for k in ['retrieval_sessions','retrieval_rounds','graph_tool_calls']},
            'graph_v4': v4_research,
            'retrieval_fallback_count':sum(r['kind']=='retrieval_failure' for r in self.records),
            'utility_observations':len(quality), 'context_quality_observed':bool(quality),
            'useful_context_tokens':sum(r.get('useful_context_tokens',0) for r in quality) if quality else None,
            'redundant_context_tokens':sum(r.get('redundant_context_tokens',0) for r in quality) if quality else None}
        return {"records": self.records,
            'costs':costs, 'research':research,
            "by_kind": by_kind,
            "estimated_total_input_tokens": sum(r["estimated_input_tokens"] for r in calls),
            "estimated_total_tokens": sum(r["estimated_input_tokens"] + r.get("estimated_output_tokens", 0) for r in calls),
            "provider_total_tokens_known": sum(r["total_tokens"] for r in actual),
            "provider_usage_complete": len(actual) == len(calls),
            "provider_total_tokens": sum(r["total_tokens"] for r in actual) if len(actual) == len(calls) else None}
