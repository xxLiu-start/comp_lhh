import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

from lh_harness.historical_context.harbor_runner import install_time_accounting
from lh_harness.historical_context.timing import GraphExecutionClock
from lh_harness.historical_context.evaluate import ROOT, harbor_command


@pytest.mark.asyncio
async def test_graph_work_exceeds_wall_budget_but_roles_keep_their_budget():
    clock = GraphExecutionClock()

    async def task():
        await asyncio.sleep(.01)
        with clock.exclude('maintenance'):
            await asyncio.sleep(.12)
        with clock.exclude('retrieval'):
            await asyncio.sleep(.12)
        await asyncio.sleep(.01)
        return 'completed'

    assert await clock.run(task(), .15) == 'completed'
    report = clock.report()
    assert report['wall_elapsed_seconds'] > .24
    assert report['task_elapsed_seconds'] < .15
    assert report['graph_overhead_by_kind']['maintenance'] >= .12
    assert report['graph_overhead_by_kind']['retrieval'] >= .12
    assert report['wall_elapsed_seconds'] == pytest.approx(report['task_elapsed_seconds'] + report['graph_overhead_seconds'])


@pytest.mark.asyncio
async def test_roles_still_timeout_after_graph_work_and_are_cleaned_up():
    clock = GraphExecutionClock()
    cleaned = False

    async def task():
        nonlocal cleaned
        try:
            with clock.exclude('maintenance'):
                await asyncio.sleep(.12)
            await asyncio.sleep(10)
        finally:
            cleaned = True

    with pytest.raises(asyncio.TimeoutError):
        await clock.run(task(), .06)
    report = clock.report()
    assert cleaned
    assert report['task_elapsed_seconds'] >= .06
    assert report['wall_elapsed_seconds'] >= .18


@pytest.mark.asyncio
async def test_graph_failure_resumes_budget_and_nested_scopes_do_not_double_count():
    clock = GraphExecutionClock()

    async def task():
        try:
            with clock.exclude('maintenance'):
                with clock.exclude('retrieval'):
                    await asyncio.sleep(.04)
                    raise ValueError('graph failed')
        except ValueError:
            pass
        await asyncio.sleep(10)

    with pytest.raises(asyncio.TimeoutError):
        await clock.run(task(), .06)
    report = clock.report()
    assert report['graph_overhead_seconds'] == pytest.approx(sum(report['graph_overhead_by_kind'].values()))
    assert report['graph_overhead_by_kind']['retrieval']>=.04
    assert report['task_elapsed_seconds'] >= .06


@pytest.mark.asyncio
async def test_operator_cancellation_is_not_suppressed_during_excluded_time():
    clock = GraphExecutionClock()
    entered, cleaned = asyncio.Event(), asyncio.Event()

    async def task():
        try:
            with clock.exclude('retrieval'):
                entered.set()
                await asyncio.Event().wait()
        finally:
            cleaned.set()

    running = asyncio.create_task(clock.run(task(), .1))
    await entered.wait()
    running.cancel()
    with pytest.raises(asyncio.CancelledError):
        await running
    assert cleaned.is_set() and clock.finished is not None


@pytest.mark.asyncio
async def test_concurrent_trials_have_independent_budgets():
    first, second = GraphExecutionClock(), GraphExecutionClock()

    async def graph_work():
        with first.exclude('maintenance'):
            await asyncio.sleep(.14)
        return 'first done'

    results = await asyncio.gather(first.run(graph_work(), .08), second.run(asyncio.sleep(10), .05), return_exceptions=True)
    assert results[0] == 'first done'
    assert isinstance(results[1], asyncio.TimeoutError)
    assert second.report()['graph_overhead_seconds'] == 0


@pytest.mark.asyncio
async def test_harbor_extension_changes_only_opted_in_graph_agent():
    class TimeoutErrorFromHarbor(Exception):
        pass

    class Trial:
        async def _run_agent_phase(self, *, timeout_sec, target):
            self.received_timeout = timeout_sec
            try:
                await asyncio.wait_for(self.agent.run(), timeout_sec)
            except asyncio.TimeoutError as exc:
                raise TimeoutErrorFromHarbor(str(timeout_sec)) from exc

    install_time_accounting(Trial, TimeoutErrorFromHarbor)
    installed = Trial._run_agent_phase
    install_time_accounting(Trial, TimeoutErrorFromHarbor)
    assert installed is Trial._run_agent_phase

    class Agent:
        excludes_graph_time = True

        def __init__(self):
            self.clock = GraphExecutionClock()

        async def run(self):
            assert self._history_budget_bound
            async def body():
                with self.clock.exclude('maintenance'):
                    await asyncio.sleep(.10)
                await asyncio.sleep(10)
            await self.clock.run(body(), self._history_timeout_seconds)

    graph = Trial()
    graph.agent = Agent()
    with pytest.raises(TimeoutErrorFromHarbor, match='0.04 seconds of task time'):
        await graph._run_agent_phase(timeout_sec=.04, target=object())
    assert graph.received_timeout is None and not graph.agent._history_budget_bound

    original = Trial()
    original.agent = SimpleNamespace(excludes_graph_time=False, run=lambda: asyncio.sleep(.001))
    await original._run_agent_phase(timeout_sec=.5, target=object())
    assert original.received_timeout == .5
    assert not hasattr(original.agent, '_history_budget_bound')


def test_only_graph_exclusion_uses_the_custom_launcher():
    assert harbor_command('harbor', graph_enabled=True, exclude_graph_time=True)[1:] == ['-m', 'lh_harness.historical_context.harbor_runner']
    assert harbor_command('harbor', graph_enabled=False, exclude_graph_time=True) == ['harbor']
    assert harbor_command('harbor', graph_enabled=True, exclude_graph_time=False) == ['harbor']


def test_real_harbor_phase_uses_clock_without_changing_installed_sources(tmp_path):
    """Use the prepared Harbor interpreter, fake environment/roles, no model/Docker."""
    python = Path('/data0/liuxule/anaconda3/envs/terminal-bench-2-1/bin/python')
    if not python.is_file():
        pytest.skip('prepared Harbor interpreter unavailable')
    script = r'''
import asyncio, hashlib, inspect, json
from contextlib import asynccontextmanager, nullcontext
from pathlib import Path
from types import SimpleNamespace
from harbor.trial.trial import Trial
from harbor.trial.errors import AgentTimeoutError
from historical_context_harbor_agent import GraphHistoricalHarborAgent
from lh_harness.original_harness_eval import OriginalHarnessHarborAgent
from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.historical_context.timing import GraphExecutionClock
from lh_harness.historical_context.harbor_runner import install_time_accounting
from lh_harness.types import EpisodeResult

root = Path(__import__('sys').argv[1])
source = Path(inspect.getfile(Trial)); before = hashlib.sha256(source.read_bytes()).hexdigest()
events = []
async def original_run(self, instruction, environment, context):
    async def llm(purpose, payload):
        await asyncio.sleep(.13)
        raise ValueError('mock graph model failed')
    graph = HistoricalContextGraph(config=HistoricalContextConfig(enabled=True, root=str(root/'history')),
        benchmark='fixture', task_id='hash', run_id=self.run_id, llm=llm)
    graph.execution_clock = self._history_clock
    report = EpisodeResult(status='done', actions_log='Executor computed the hash.')
    await graph.archive('executor', 'round_001', report.actions_log, report, None, None, None)
    assert (graph.store.root/'raw/round_001/executor_output.md').is_file()
    await asyncio.sleep(.35 if self.hang else .005)
    context.metadata = {'original_role_finished': True}
OriginalHarnessHarborAgent.run = original_run
class FakeTrial:
    async def _emit(self, event): events.append(event.value)
    def _now(self):
        from datetime import datetime, timezone
        return datetime.now(timezone.utc)
    def _network_plan(self, step): return SimpleNamespace(agent_env_baseline=None, agent_phase=None)
    @asynccontextmanager
    async def _phase_network_policy(self, *args, **kwargs): yield
    def _log_context(self, *args): return nullcontext()
class Environment:
    def with_default_user(self, user): return nullcontext()
    def scoped_exec_env(self, env): return nullcontext()
async def check(exclude, hang, name):
    agent = object.__new__(GraphHistoricalHarborAgent)
    agent._history_options = HistoricalContextConfig(enabled=True)
    agent._history_exclude_graph_time = exclude
    agent._history_budget_bound = False
    agent._history_clock = GraphExecutionClock()
    agent.logs_dir = root/name
    agent._extra_env = {}
    agent.hang, agent.run_id = hang, name
    trial = FakeTrial(); trial.agent = agent; trial.agent_environment = Environment()
    target = SimpleNamespace()
    error = None
    try:
        await Trial._run_agent_phase(trial, target=target, instruction='hash', timeout_sec=.09, user=None)
    except AgentTimeoutError as exc: error = str(exc)
    timing = json.loads((agent.logs_dir/'graph_time.json').read_text())
    assert target.agent_execution.finished_at is not None
    assert target.agent_result.metadata['graph_time'] == timing
    if exclude and not hang:
        assert error is None and timing['wall_elapsed_seconds'] > .13
        assert timing['task_elapsed_seconds'] < .09
    else:
        assert error and '0.09' in error
    return {'case':name, 'error':error, **timing}
async def main():
    install_time_accounting()
    rows = [await check(True,False,'excluded'), await check(False,False,'wall'), await check(True,True,'role-timeout')]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    assert events.count('agent-start') == events.count('agent-end') == 3
    print(json.dumps(rows))
asyncio.run(main())
'''
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT/'src'), str(ROOT/'eval/TB-harness/Harness/src')]))
    result = subprocess.run([str(python), '-c', script, str(tmp_path)], capture_output=True, text=True, env=env, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    rows = json.loads(result.stdout.strip().splitlines()[-1])
    assert len(rows) == 3
