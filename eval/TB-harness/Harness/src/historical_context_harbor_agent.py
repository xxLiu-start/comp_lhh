"""Graph-enabled TB agent retaining the prepared baseline's setup and scoring."""
from __future__ import annotations

import json
import logging
from pathlib import Path

from lh_harness.historical_context.legacy_runtime import load_baseline

load_baseline()
from lh_harness.original_harness_eval import OriginalHarnessHarborAgent
from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.historical_context.storage import atomic_json
from lh_harness.historical_context.timing import GraphExecutionClock
from historical_context_bridge import EpisodeAdapter, TBHistoricalContextBridge, UnavailableContextGraphV3
from harbor_backends import ORCHESTRATOR_DENYLIST

logger = logging.getLogger(__name__)


def trial_identity(logs_dir: Path, context_id=None):
    for parent in [logs_dir, *logs_dir.parents]:
        config_path = parent / "config.json"
        if config_path.is_file():
            payload = json.loads(config_path.read_text())
            if payload.get("trial_name") and payload.get("task", {}).get("path"):
                task_id = Path(payload["task"]["path"]).name
                return task_id, str(context_id or payload["trial_name"])
    raise ValueError("cannot locate Harbor trial identity; refusing a shared historical graph")


class GraphHistoricalHarborAgent(OriginalHarnessHarborAgent):
    # Compatibility with Harbor releases exposing extra_env as a read-only
    # property. The original adapter constructor assigns this same dictionary.
    @property
    def extra_env(self):
        return dict(self._extra_env)

    @extra_env.setter
    def extra_env(self, value):
        self._extra_env = dict(value or {})

    def __init__(self, *args, historical_context_options=None,
                 historical_context_benchmark="terminal-bench-2.0-inspect",
                 historical_context_exclude_graph_time=False, **kwargs):
        super().__init__(*args, **kwargs)
        self._history_options = HistoricalContextConfig(**(historical_context_options or {}))
        self._history_benchmark = historical_context_benchmark
        self._history_graph_agent = None
        self._history_bridge = None
        self._history_exclude_graph_time = historical_context_exclude_graph_time
        self._history_clock = GraphExecutionClock()
        self._history_budget_bound = False
        self._history_init_error=None

    @property
    def excludes_graph_time(self):
        return self._history_options.enabled and self._history_exclude_graph_time

    async def run(self, instruction, environment, context):
        if not self._history_options.enabled:
            return await super().run(instruction, environment, context)
        if self.excludes_graph_time and not self._history_budget_bound:
            raise RuntimeError("graph time exclusion requires the historical_context.harbor_runner entry point")
        self._history_context = context
        try:
            return await self._history_clock.run(
                super().run(instruction, environment, context),
                self._history_timeout_seconds if self.excludes_graph_time else None)
        finally:
            timing = self._history_clock.report()
            timing["time_accounting"] = "exclude_graph" if self.excludes_graph_time else "wall"
            timing["budget_elapsed_seconds"] = timing["task_elapsed_seconds"] if self.excludes_graph_time else timing["wall_elapsed_seconds"]
            if getattr(self,'_history_bridge',None) is not None:
                timing['graph_root']=str(self._history_bridge.graph.store.root)
            # Also persist on timeout/cancellation, when the original agent
            # cannot reach its normal final-report/usage aggregation path.
            try:
                atomic_json(Path(self.logs_dir) / "graph_time.json", timing)
            except OSError:
                logger.warning("could not persist graph timing sidecar", exc_info=True)
            context.metadata = {**(context.metadata or {}), "graph_time": timing}
            if self.excludes_graph_time:
                context.metadata["elapsed_seconds"] = timing["task_elapsed_seconds"]

    async def graph_utility_feedback(self, rewards):
        if not self._history_options.enabled or not self._history_options.utility_auditor or self._history_bridge is None:
            return
        graph = self._history_bridge.graph
        if graph._utility_runtime is None:
            return
        clock, extra = graph.execution_clock, GraphExecutionClock()
        before = dict(self._history_graph_agent.usage_totals)
        graph.execution_clock = extra
        try:
            await extra.run(graph.audit_utilities(*graph._utility_runtime,final_reward=rewards), None)
        finally:
            graph.execution_clock = clock
        context = self._history_context
        timing = dict(context.metadata['graph_time'])
        overhead = extra.report()['wall_elapsed_seconds']
        for field in ['wall_elapsed_seconds','end_to_end_seconds','graph_overhead_seconds','graph_utility_seconds']:
            timing[field] += overhead
        timing['post_verifier_utility_seconds'] = timing.get('post_verifier_utility_seconds',0) + overhead
        timing['graph_overhead_by_kind'] = {**timing['graph_overhead_by_kind'], 'utility': timing['graph_utility_seconds']}
        context.metadata['graph_time'] = timing
        for field in ('n_input_tokens','n_output_tokens','n_cache_tokens'):
            delta = self._history_graph_agent.usage_totals[field] - before[field]
            setattr(context, field, (getattr(context,field) or 0) + delta)
        context.metadata['historical_context_final_metrics'] = graph.metrics.report()
        atomic_json(Path(self.logs_dir)/'graph_time.json',timing)

    def _make_role_agents(self, **kwargs):
        roles = super()._make_role_agents(**kwargs)
        if self._history_options.enabled:
            # Independent episode counter, output directory and usage ledger;
            # all model/transport/sampling parameters come from the original.
            graph_options = {k: kwargs[k] for k in ("environment", "env_adapter", "output_dir", "api_key", "base_url", "workspace_path", "event_logger")}
            graph_options.update(role="historical_context", model=kwargs["verifier_model"],
                disallowed_tools=ORCHESTRATOR_DENYLIST + ",Read,Glob,Grep,mcp__*")
            graph_adapter = self._make_episode_adapter(**graph_options)
            original, seen = graph_adapter, set()
            while hasattr(original, "original") and id(original) not in seen:
                seen.add(id(original))
                original = original.original
            original.sampling_config = {**original.sampling_config,
                "max_tokens": self._history_options.graph_max_output_tokens}
            self._history_graph_agent = EpisodeAdapter(graph_adapter)
            roles["historical_context"] = self._history_graph_agent
        return roles

    def _build_harness_config(self, **kwargs):
        config = super()._build_harness_config(**kwargs)
        if self._history_options.enabled:
            try:
                with self._history_clock.exclude('maintenance'):
                    task_id, run_id = trial_identity(Path(self.logs_dir), self.context_id)
                    graph = HistoricalContextGraph(config=self._history_options,
                        benchmark=self._history_benchmark, task_id=task_id, run_id=run_id)
                    graph.execution_clock = self._history_clock
                    self._history_bridge = TBHistoricalContextBridge(graph, self._history_graph_agent)
                    self._history_bridge.exclude_graph_time = self.excludes_graph_time
                    config.historical_context_graph_bridge = self._history_bridge
            except Exception as exc:
                self._history_init_error=str(exc)
                logger.warning('historical graph initialization failed',exc_info=True)
                if self._history_options.version == 'v3':
                    # Continue with mandatory current-task context only. Never
                    # fall back to the raw historical rounds when the graph is unavailable.
                    unavailable = UnavailableContextGraphV3(
                        Path(self._history_options.root).expanduser().absolute(),
                        self._history_clock,
                    )
                    self._history_bridge = TBHistoricalContextBridge(unavailable, self._history_graph_agent)
                    self._history_bridge.exclude_graph_time = self.excludes_graph_time
                    config.historical_context_graph_bridge = self._history_bridge
        return config

    def _backend_context_metadata(self):
        metadata = super()._backend_context_metadata()
        if self._history_bridge is not None:
            metadata["historical_context"] = {"enabled": True,
                "version": self._history_options.version,
                "root": str(self._history_bridge.graph.store.root),
                "usage_included_in_harbor_totals": True}
            if self._history_init_error:
                metadata["historical_context"].update(
                    graph_available=False,
                    initialization_error=self._history_init_error,
                    fallback="mandatory_only",
                )
        elif self._history_options.enabled and self._history_init_error:
            metadata['historical_context']={'enabled':True,'version':self._history_options.version,'initialization_error':self._history_init_error,'fallback':'original_history'}
        return metadata
