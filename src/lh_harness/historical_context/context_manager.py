from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
import re

from ..role_prompts import build_role_manager_prompt, format_verified_intermediate_context
from ..auditor_agent import parse_audit_report
from .assembly import ContextAssembler
from .backend import AdapterJSONBackend
from .config import HistoricalContextConfig
from .maintenance import GraphMaintainer
from .metrics import Metrics
from .retrieval import RoleAwareContextSelector
from .storage import FileStore, digest, estimate_tokens
from .timing import GraphExecutionClock, graph_work

logger = logging.getLogger(__name__)


def path_component(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,160}", value) or value in {".", ".."}:
        raise ValueError("invalid benchmark/task/run identity")
    return value


class HistoricalContextGraph:
    def __init__(self, *, config: HistoricalContextConfig, benchmark: str, task_id: str, run_id: str, llm=None):
        self.config = config
        self.store = FileStore(Path(config.root).expanduser().absolute() / path_component(benchmark) / path_component(task_id) / path_component(run_id))
        self.metrics = Metrics(self.store.root / "metrics.json")
        self.llm = llm
        self._failed_sources: set[str] = set()
        self.execution_clock = GraphExecutionClock()

    def bind(self, agent, env, budget):
        return self.llm or AdapterJSONBackend(agent, env, budget, self.metrics,
            maintenance_timeout_seconds=self.config.maintenance_timeout_seconds,
            retrieval_timeout_seconds=self.config.retrieval_timeout_seconds)

    def record_episode(self, role, prompt, result):
        try:
            self.metrics.episode(role, prompt, result, result.duration_ms / 1000)
        except Exception:
            logger.warning("historical context metric write failed", exc_info=True)

    @graph_work("maintenance")
    async def archive(self, role, round_id, text, result, agent, env, budget, *, archive_name=None, extract=True, extraction_raw_file=None):
        try:
            # Save full output and trajectory before any LLM call. Manager
            # output is archived for provenance but never extracted into nodes.
            name = archive_name or {"manager": "manager_output.md", "executor": "executor_output.md", "auditor": "auditor_report.md"}[role]
            raw = self.store.archive.save(round_id, name, text)
            self.store.archive.save(round_id, f"{role}_tool_trace.jsonl", result.actions_log)
            if role != "manager" and self.config.maintenance and extract and result.status != "cancelled":
                if role in self._failed_sources:
                    # This source already has an unprocessed historical report,
                    # so its role cannot use complete graph history in this run.
                    # Keep raw output but avoid repeatedly paying for unusable
                    # incremental extraction. Other source roles stay enabled.
                    self.metrics.add("maintenance_skipped", role=role, round_id=round_id,
                        reason="earlier source extraction failed; original history fallback remains active")
                    return
                trusted = True
                if role == "auditor":
                    audit = parse_audit_report(text, int(round_id.split("_")[1]))
                    trusted = result.status == "done" and audit.integrity_status == "clean"
                await GraphMaintainer(self.store, self.bind(agent, env, budget), self.config.max_candidates, self.config.max_anchors).ingest(
                    role, round_id, extraction_raw_file or raw,
                    completion_key=f"{role}:{round_id}:{digest(text)}", trusted_audit=trusted)
        except Exception as exc:
            if role != "manager":
                self._failed_sources.add(role)
            logger.warning("historical context archive/maintenance failed; original run continues: %s", exc)
            try:
                self.metrics.add("maintenance_failure", role=role, round_id=round_id, error=str(exc))
            except Exception:
                logger.warning("could not persist historical context failure metric", exc_info=True)

    def complete(self, role, rounds) -> bool:
        source = "auditor" if role == "manager" else "executor"
        field = "auditor_report" if source == "auditor" else "executor_output"
        processed = self.store.snapshot()["processed"]
        return all(f'{source}:round_{r.round_index:03d}:{digest(getattr(r, field))}' in processed for r in rounds if getattr(r, field))

    @graph_work("retrieval")
    async def choose(self, role, mandatory, original, round_id, rounds, agent, env, budget, *, query_context=None):
        try:
            if not self.complete(role, rounds):
                raise ValueError("history graph is incomplete; preserving original history")
            return await RoleAwareContextSelector(self.store, self.bind(agent, env, budget), self.config, self.metrics).select(role, mandatory, original, round_id, query_context=query_context)
        except Exception as exc:
            logger.warning("historical context retrieval failed: %s", exc)
            try:
                self.metrics.add("retrieval_failure", role=role, round_id=round_id, error=str(exc), fallback=self.config.retrieval_failure,
                    original_history_tokens=estimate_tokens(original), injected_history_tokens=estimate_tokens(original) if self.config.retrieval_failure == "original_history" else 0)
            except Exception:
                logger.warning("could not persist retrieval failure metric", exc_info=True)
            return None if self.config.retrieval_failure == "original_history" else ""

    def role_enabled(self, role):
        return self.config.retrieval and getattr(self.config, role, False)

    async def manager_prompt(self, *, original_prompt, rounds, round_id, agent, env, budget, builder_args, operator_suffix=""):
        if not self.role_enabled("manager"):
            return original_prompt
        gate = ContextAssembler.latest_gate(rounds, builder_args["language"])
        mandatory = build_role_manager_prompt(**builder_args, historical_context="", latest_audit_gate=gate) + operator_suffix
        original_history = format_verified_intermediate_context(rounds, max_chars=builder_args["max_history_chars"], language=builder_args["language"])
        query_context = json.dumps({key: builder_args[key] for key in ("task", "task_state", "task_contract")}, ensure_ascii=False) + "\n" + gate + operator_suffix
        selected = await self.choose("manager", mandatory, original_history, round_id, rounds, agent, env, budget, query_context=query_context)
        if selected is None:
            return original_prompt
        return build_role_manager_prompt(**builder_args, historical_context=selected, latest_audit_gate=gate) + operator_suffix

    async def auditor_prompt(self, *, original_prompt, mandatory, original_history, rounds, round_id, agent, env, budget, query_context=None):
        if not self.role_enabled("auditor"):
            return original_prompt
        selected = await self.choose("auditor", mandatory, original_history, round_id, rounds, agent, env, budget, query_context=query_context)
        if selected is None:
            return original_prompt
        return mandatory + ("\n\n" + selected if selected else "")


def from_harness(config, task: str):
    options = config.historical_context
    if options is None or not options.enabled:
        return None
    benchmark = config.benchmark_name
    if benchmark != "standalone" and not config.benchmark_task_id:
        raise ValueError("enabled benchmark history requires its real benchmark_task_id")
    task_id = config.benchmark_task_id or hashlib.sha256(task.encode()).hexdigest()[:24]
    # Standalone API callers without a run id are isolated by their actual log
    # location; CLI always supplies its reserved run id, including on resume.
    run_id = config.run_id or ("logs-" + hashlib.sha256(str(Path(config.log_dir).absolute()).encode()).hexdigest()[:24])
    return HistoricalContextGraph(config=options, benchmark=benchmark, task_id=task_id, run_id=run_id)
