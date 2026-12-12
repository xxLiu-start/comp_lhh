from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config import tomllib


@dataclass(frozen=True)
class HistoricalContextConfig:
    enabled: bool = False
    root: str = "runtime/historical_context"
    maintenance: bool = True
    retrieval: bool = True
    manager: bool = True
    auditor: bool = True
    max_expansion_depth: int = 2
    default_expansion_depth: int = 1
    max_candidates: int = 48
    max_anchors: int = 64
    manager_budget: int | str = "auto"
    auditor_budget: int | str = "auto"
    context_window: int | None = None
    output_reserve: int = 4096
    retrieval_failure: str = "original_history"
    maintenance_timeout_seconds: int = 60
    retrieval_timeout_seconds: int = 30
    graph_max_output_tokens: int = 4096
    version: str = "v1"
    construction: bool = True
    active_retrieval: bool = True
    active_retrieval_strategy: str = 'active'
    cross_role_retrieval: bool = True
    utility_auditor: bool = False
    retrieval_cache: bool = False
    max_retrieval_rounds: int = 5
    max_tool_calls: int = 12
    active_max_expansion_depth: int = 3
    active_timeout_seconds: int = 30
    active_max_output_tokens: int = 4096
    safety_margin: int = 256
    tokenizer_path: str | None = None
    require_exact_tokens: bool = False
    max_source_retries: int = 2
    max_operation_repairs: int = 1
    context_chunk_lines: int = 80
    context_chunk_chars: int = 6000
    context_chunk_batch_size: int = 4
    context_candidate_limit: int = 10
    context_neighbor_limit: int = 8
    context_construction_retries: int = 2
    context_semantic_search: bool = False
    context_embedding_base_url: str | None = None
    context_embedding_model: str | None = None
    context_embedding_api_key_env: str | None = "OPENAI_API_KEY"
    context_embedding_batch_size: int = 32
    context_max_navigation_hops: int = 2
    context_max_navigation_nodes: int = 32

    def __post_init__(self) -> None:
        for name in ("enabled", "maintenance", "retrieval", "manager", "auditor", "construction", "active_retrieval", "cross_role_retrieval", "utility_auditor", "retrieval_cache", "require_exact_tokens"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(f"{name} must be boolean")
        if not isinstance(self.root, str) or not self.root.strip():
            raise ValueError("storage root must be a nonempty path string")
        if self.version not in {"v1", "v2", "v3", "v4"}:
            raise ValueError("version must be v1, v2, v3 or v4")
        if self.active_retrieval_strategy not in {'active', 'legacy'}:
            raise ValueError('unknown retrieval strategy')
        if type(self.max_operation_repairs) is not int or not 0 <= self.max_operation_repairs <= 3:
            raise ValueError('max_operation_repairs must be 0..3')
        for name in ("max_retrieval_rounds", "max_tool_calls", "active_max_expansion_depth", "active_timeout_seconds", "active_max_output_tokens", "max_source_retries"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.active_max_expansion_depth > 8 or type(self.safety_margin) is not int or self.safety_margin < 0:
            raise ValueError("invalid active retrieval safety limits")
        if self.tokenizer_path is not None and (not isinstance(self.tokenizer_path, str) or not self.tokenizer_path):
            raise ValueError("tokenizer_path must be a local path")
        for name in ("max_expansion_depth", "default_expansion_depth", "max_candidates", "max_anchors", "output_reserve"):
            if type(getattr(self, name)) is not int:
                raise ValueError(f"{name} must be an integer")
        if not 1 <= self.default_expansion_depth <= self.max_expansion_depth <= 2:
            raise ValueError("invalid storage root/expansion depth")
        if self.max_candidates < 1 or self.max_anchors < 1 or self.output_reserve < 0:
            raise ValueError("invalid retrieval limits")
        if self.context_window is not None and (type(self.context_window) is not int or self.context_window < 1):
            raise ValueError("context_window must be positive")
        if self.retrieval_failure not in {"original_history", "mandatory_only"}:
            raise ValueError("invalid retrieval failure mode")
        for budget in (self.manager_budget, self.auditor_budget):
            if budget != "auto" and (type(budget) is not int or budget < 0):
                raise ValueError("history budgets must be nonnegative integers or auto")
        for name in ("maintenance_timeout_seconds", "retrieval_timeout_seconds", "graph_max_output_tokens", "context_chunk_lines", "context_chunk_chars", "context_chunk_batch_size", "context_candidate_limit", "context_neighbor_limit", "context_embedding_batch_size", "context_max_navigation_hops", "context_max_navigation_nodes"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        if type(self.context_construction_retries) is not int or self.context_construction_retries < 0:
            raise ValueError("context_construction_retries must be a nonnegative integer")
        if self.context_max_navigation_hops > 4 or self.context_max_navigation_nodes > 128:
            raise ValueError("V4 graph navigation limits exceed safe bounds")
        if type(self.context_semantic_search) is not bool:
            raise ValueError("context_semantic_search must be boolean")
        if bool(self.context_embedding_base_url) != bool(self.context_embedding_model):
            raise ValueError("context embedding base URL and model must be configured together")
        if self.context_semantic_search and not self.context_embedding_base_url:
            raise ValueError("semantic search requires an embedding base URL and model")
        for name in ("context_embedding_base_url", "context_embedding_model", "context_embedding_api_key_env"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{name} must be a string or None")

    @classmethod
    def load(cls, path: str | Path) -> HistoricalContextConfig:
        with Path(path).open("rb") as stream:
            data = tomllib.load(stream)
        if set(data) != {"historical_context"}:
            raise ValueError("expected [historical_context]")
        h = data["historical_context"]
        if not isinstance(h, dict):
            raise ValueError("historical_context must be a TOML table")
        allowed = {"enabled", "version", "storage_backend", "storage", "graph", "maintenance", "retrieval", "manager", "executor", "auditor", "token_budget", "fallback", "construction", "active_retrieval", "utility_auditor", "roles", "cache", "context_graph"}
        if set(h) - allowed:
            raise ValueError("unknown historical_context configuration")
        sections: dict[str, dict[str, Any]] = {}
        keys = {
            "storage": {"root", "preserve_raw", "versioning"},
            "graph": {"semantic_anchors", "directed_multi_relation", "bidirectional_retrieval", "max_expansion_depth", "default_expansion_depth"},
            "maintenance": {"enabled", "llm_extraction", "llm_summarization", "llm_relation_building", "incremental_update", "timeout_seconds", "max_output_tokens"},
            "retrieval": {"enabled", "llm_query_generation", "llm_selection", "adaptive_detail_retrieval", "deduplicate", "max_candidates", "max_anchors", "timeout_seconds"},
            "manager": {"enabled", "allowed_node_types"}, "auditor": {"enabled", "allowed_node_types"},
            "executor": {"enabled"}, "token_budget": {"manager", "auditor", "executor", "context_window", "output_reserve", "safety_margin", "tokenizer_path", "require_exact_tokens"},
            "fallback": {"maintenance_failure", "retrieval_failure"},
            "construction": {"enabled", "max_source_retries", "max_operation_repairs"},
            "active_retrieval": {"enabled", "strategy", "cross_role", "max_retrieval_rounds", "max_tool_calls", "max_expansion_depth", "timeout_seconds", "max_output_tokens"},
            "utility_auditor": {"enabled"}, "roles": {"manager", "executor", "auditor"}, "cache": {"enabled"},
            "context_graph": {"chunk_lines", "chunk_chars", "chunk_batch_size", "candidate_limit", "neighbor_limit", "construction_retries", "semantic_search", "embedding_base_url", "embedding_model", "embedding_api_key_env", "embedding_batch_size", "max_navigation_hops", "max_navigation_nodes"},
        }
        for section, names in keys.items():
            value = h.get(section, {})
            if not isinstance(value, dict) or set(value) - names:
                raise ValueError(f"invalid historical_context.{section}")
            sections[section] = value
        if h.get("storage_backend", "filesystem") != "filesystem":
            raise ValueError("only filesystem storage is supported")
        # These are invariants, not silently ignored feature switches.
        for section, names in {
            "storage": ("preserve_raw", "versioning"),
            "graph": ("semantic_anchors", "directed_multi_relation", "bidirectional_retrieval"),
            "maintenance": ("llm_extraction", "llm_summarization", "llm_relation_building", "incremental_update"),
            "retrieval": ("llm_query_generation", "llm_selection", "adaptive_detail_retrieval", "deduplicate"),
        }.items():
            if any(sections[section].get(key, True) is not True for key in names):
                raise ValueError(f"{section}: disabling v1 invariants is unsupported")
        for role, kind in (("manager", "audit_context"), ("auditor", "execution_context")):
            if sections[role].get("allowed_node_types", [kind]) != [kind]:
                raise ValueError("role whitelist cannot be broadened")
        if sections["executor"].get("enabled", False) is not False or sections["token_budget"].get("executor", 0) != 0:
            raise ValueError("executor history injection is unsupported in v1")
        if sections["roles"].get("executor", False) is not False:
            raise ValueError("executor history injection is unsupported")
        if sections["fallback"].get("maintenance_failure", "preserve_raw_and_continue") != "preserve_raw_and_continue":
            raise ValueError("maintenance must preserve raw and continue")
        return cls(enabled=h.get("enabled", False), root=sections["storage"].get("root", "runtime/historical_context"),
            maintenance=sections["maintenance"].get("enabled", True), retrieval=sections["retrieval"].get("enabled", True),
            manager=sections["roles"].get("manager", sections["manager"].get("enabled", True)), auditor=sections["roles"].get("auditor", sections["auditor"].get("enabled", True)),
            max_expansion_depth=sections["graph"].get("max_expansion_depth", 2),
            default_expansion_depth=sections["graph"].get("default_expansion_depth", 1),
            max_candidates=sections["retrieval"].get("max_candidates", 48), max_anchors=sections["retrieval"].get("max_anchors", 64),
            manager_budget=sections["token_budget"].get("manager", "auto"), auditor_budget=sections["token_budget"].get("auditor", "auto"),
            context_window=sections["token_budget"].get("context_window"), output_reserve=sections["token_budget"].get("output_reserve", 4096),
            retrieval_failure=sections["fallback"].get("retrieval_failure", "original_history"),
            maintenance_timeout_seconds=sections["maintenance"].get("timeout_seconds", 60),
            retrieval_timeout_seconds=sections["retrieval"].get("timeout_seconds", 30),
            graph_max_output_tokens=sections["maintenance"].get("max_output_tokens", 4096),
            version=h.get("version", "v1"), construction=sections["construction"].get("enabled", True),
            active_retrieval=sections["active_retrieval"].get("enabled", True),
            active_retrieval_strategy=sections['active_retrieval'].get('strategy','active'),
            cross_role_retrieval=sections["active_retrieval"].get("cross_role", True),
            max_retrieval_rounds=sections["active_retrieval"].get("max_retrieval_rounds", 5),
            max_tool_calls=sections["active_retrieval"].get("max_tool_calls", 12),
            active_max_expansion_depth=sections["active_retrieval"].get("max_expansion_depth", 3),
            active_timeout_seconds=sections["active_retrieval"].get("timeout_seconds", 30),
            active_max_output_tokens=sections["active_retrieval"].get("max_output_tokens", 4096),
            utility_auditor=sections["utility_auditor"].get("enabled", False), retrieval_cache=sections["cache"].get("enabled", False),
            safety_margin=sections["token_budget"].get("safety_margin", 256), tokenizer_path=sections["token_budget"].get("tokenizer_path"),
            require_exact_tokens=sections["token_budget"].get("require_exact_tokens", False),
            max_source_retries=sections["construction"].get("max_source_retries", 2),
            max_operation_repairs=sections['construction'].get('max_operation_repairs',1),
            context_chunk_lines=sections['context_graph'].get('chunk_lines',80),
            context_chunk_chars=sections['context_graph'].get('chunk_chars',6000),
            context_chunk_batch_size=sections['context_graph'].get('chunk_batch_size',4),
            context_candidate_limit=sections['context_graph'].get('candidate_limit',10),
            context_neighbor_limit=sections['context_graph'].get('neighbor_limit',8),
            context_construction_retries=sections['context_graph'].get('construction_retries',2),
            context_semantic_search=sections['context_graph'].get('semantic_search',False),
            context_embedding_base_url=sections['context_graph'].get('embedding_base_url') or None,
            context_embedding_model=sections['context_graph'].get('embedding_model') or None,
            context_embedding_api_key_env=sections['context_graph'].get('embedding_api_key_env','OPENAI_API_KEY'),
            context_embedding_batch_size=sections['context_graph'].get('embedding_batch_size',32),
            context_max_navigation_hops=sections['context_graph'].get('max_navigation_hops',2),
            context_max_navigation_nodes=sections['context_graph'].get('max_navigation_nodes',32))
