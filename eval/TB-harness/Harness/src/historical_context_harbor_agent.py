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
from historical_context_bridge import EpisodeAdapter, TBHistoricalContextBridge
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

    @property
    def excludes_graph_time(self):
        return self._history_options.enabled and self._history_exclude_graph_time

    async def run(self, instruction, environment, context):
        if not self._history_options.enabled:
            return await super().run(instruction, environment, context)
        if self.excludes_graph_time and not self._history_budget_bound:
            raise RuntimeError("graph time exclusion requires the historical_context.harbor_runner entry point")
        try:
            return await self._history_clock.run(
                super().run(instruction, environment, context),
                self._history_timeout_seconds if self.excludes_graph_time else None)
        finally:
            timing = self._history_clock.report()
            timing["time_accounting"] = "exclude_graph" if self.excludes_graph_time else "wall"
            timing["budget_elapsed_seconds"] = timing["task_elapsed_seconds"] if self.excludes_graph_time else timing["wall_elapsed_seconds"]
            # Also persist on timeout/cancellation, when the original agent
            # cannot reach its normal final-report/usage aggregation path.
            try:
                atomic_json(Path(self.logs_dir) / "graph_time.json", timing)
            except OSError:
                logger.warning("could not persist graph timing sidecar", exc_info=True)
            context.metadata = {**(context.metadata or {}), "graph_time": timing}
            if self.excludes_graph_time:
                context.metadata["elapsed_seconds"] = timing["task_elapsed_seconds"]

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
            task_id, run_id = trial_identity(Path(self.logs_dir), self.context_id)
            graph = HistoricalContextGraph(config=self._history_options,
                benchmark=self._history_benchmark, task_id=task_id, run_id=run_id)
            graph.execution_clock = self._history_clock
            self._history_bridge = TBHistoricalContextBridge(graph, self._history_graph_agent)
            self._history_bridge.exclude_graph_time = self.excludes_graph_time
            config.historical_context_graph_bridge = self._history_bridge
        return config

    def _backend_context_metadata(self):
        metadata = super()._backend_context_metadata()
        if self._history_bridge is not None:
            metadata["historical_context"] = {"enabled": True,
                "root": str(self._history_bridge.graph.store.root),
                "usage_included_in_harbor_totals": True}
        return metadata
