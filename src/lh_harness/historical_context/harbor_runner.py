"""Launch Harbor with a graph-only timeout adapter; installed Harbor is untouched."""
from __future__ import annotations

from functools import wraps


def install_time_accounting(trial_class=None, timeout_error=None):
    if trial_class is None:
        from harbor.trial.trial import Trial as trial_class
        from harbor.trial.errors import AgentTimeoutError as timeout_error
    original = trial_class._run_agent_phase
    if getattr(original, "_graph_time_accounting", False):
        return

    @wraps(original)
    async def run_agent_phase(self, *, timeout_sec, **kwargs):
        agent = self.agent
        if not getattr(agent, "excludes_graph_time", False):
            return await original(self, timeout_sec=timeout_sec, **kwargs)
        # Only this agent's run() replaces the wall watchdog with an active-time
        # watchdog. All environment, verification, reward and error handling
        # still belongs to the original Harbor phase implementation.
        agent._history_timeout_seconds = timeout_sec
        agent._history_budget_bound = True
        try:
            return await original(self, timeout_sec=None, **kwargs)
        except timeout_error as exc:
            raise timeout_error(f"Agent execution timed out after {timeout_sec} seconds of task time (graph work excluded)") from exc
        finally:
            agent._history_budget_bound = False

    run_agent_phase._graph_time_accounting = True
    trial_class._run_agent_phase = run_agent_phase


def main():
    install_time_accounting()
    from harbor.cli.main import app
    app()


if __name__ == "__main__":
    main()
