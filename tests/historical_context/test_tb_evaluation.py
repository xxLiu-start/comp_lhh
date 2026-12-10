from copy import deepcopy
from dataclasses import asdict
import asyncio
import importlib
import json
from pathlib import Path
import sys

import pytest

from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.historical_context.evaluate import ROOT, configure_graph, read_tasks
from lh_harness.types import EpisodeResult


@pytest.fixture
def tb(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "eval/TB-harness/Harness/src"))
    return importlib.import_module("orchestrator"), importlib.import_module("role_prompts"), importlib.import_module("harness_types"), importlib.import_module("historical_context_bridge")


def test_exact_21_tasks_and_concurrency_config(tmp_path):
    tasks = read_tasks(ROOT / "evaluation/historical_context_21_tasks.txt")
    assert len(tasks) == 21 and "code-from-image" in tasks and "portfolio-optimization" in tasks
    for name in tasks:
        target = tmp_path / name
        target.mkdir()
        (target / "task.toml").write_text('version="1.0"')
    baseline = {"n_attempts": 1, "agents": [{"import_path": "harbor_agent:CuaHarnessClaudeCodeAgent", "model_name": "configured-model", "kwargs": {"temperature": .6}}], "verifier": {"env": {"original": "same"}}}
    original = deepcopy(baseline)
    result = configure_graph(baseline, tasks=tasks, dataset=tmp_path, concurrency=5, history=HistoricalContextConfig(enabled=True))
    assert result["n_concurrent_trials"] == 5
    assert result["datasets"][0]["task_names"] == tasks
    assert result["agents"][0]["kwargs"]["historical_context_options"]["enabled"]
    assert result["agents"][0]["model_name"] == original["agents"][0]["model_name"]
    assert result["verifier"] == original["verifier"] and result["n_attempts"] == 1
    with pytest.raises(ValueError, match="positive"):
        configure_graph(result, tasks=tasks, dataset=tmp_path, concurrency=0, history=HistoricalContextConfig(enabled=True))


def test_task_list_rejects_duplicates_and_missing_dataset(tmp_path):
    path = tmp_path / "tasks.txt"
    path.write_text("a\na\n")
    with pytest.raises(ValueError, match="duplicates"):
        read_tasks(path)
    with pytest.raises(ValueError, match="missing"):
        configure_graph({"agents": [{}]}, tasks=["missing"], dataset=tmp_path, concurrency=2, history=HistoricalContextConfig(enabled=True))


def test_graph_timeout_overrides_leave_original_role_budgets_untouched(tmp_path,monkeypatch,capsys):
    from types import SimpleNamespace
    from lh_harness.historical_context import evaluate
    (tmp_path/'hash').mkdir();(tmp_path/'hash/task.toml').write_text('version="1.0"')
    tasks=tmp_path/'tasks.txt';tasks.write_text('hash\n')
    original={'agents':[{'model_name':'configured-model','kwargs':{'max_total_seconds':900,'executor_timeout':120}}]}
    helpers=SimpleNamespace(resolved_config=lambda *args:deepcopy(original))
    monkeypatch.setattr(evaluate,'load_baseline',lambda *args:(tmp_path,helpers))
    arguments=['--dry-run','--tasks-dir',str(tmp_path),'--task-file',str(tasks),'--history-retrieval-timeout','900','--history-maintenance-timeout','180']
    assert evaluate.main(arguments)==0
    plan=json.loads(capsys.readouterr().out);kwargs=plan['config']['agents'][0]['kwargs']
    assert {k:kwargs[k] for k in original['agents'][0]['kwargs']}==original['agents'][0]['kwargs']
    assert kwargs['historical_context_options']['active_timeout_seconds']==900
    assert kwargs['historical_context_options']['retrieval_timeout_seconds']==900
    assert kwargs['historical_context_options']['maintenance_timeout_seconds']==180
    assert evaluate.main([*arguments,'--history-retrieval-timeout','0'])==2


@pytest.mark.parametrize('docker_error', [
    'permission denied while trying to connect to the Docker daemon socket',
    'Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?',
    'Error response from daemon: No such image: alexgshaw/hash:20251031',
])
def test_preflight_failure_exposes_docker_cause_and_does_not_start_trials(tmp_path, monkeypatch, capsys, docker_error):
    import subprocess
    from types import SimpleNamespace
    from lh_harness.historical_context import evaluate
    task = tmp_path / 'hash'
    task.mkdir()
    (task / 'task.toml').write_text('version="1.0"')
    tasks = tmp_path / 'tasks.txt'
    tasks.write_text('hash\n')
    def fail_preflight(*args):
        raise subprocess.CalledProcessError(1, ['docker', 'image', 'inspect', 'alexgshaw/hash:20251031'], output='[]', stderr=docker_error)
    helpers = SimpleNamespace(
        resolved_config=lambda *args: {'agents':[{'kwargs': {}}]},
        configure_auth=lambda *args: (None, 'fixture'),
        configure_installation=lambda *args: {},
        verifier_runtime=SimpleNamespace(DEFAULT_ROOT=tmp_path, configure=fail_preflight))
    monkeypatch.setattr(evaluate, 'load_baseline', lambda *args: (tmp_path, helpers))
    def unexpected_launch(*args, **kwargs):
        pytest.fail('preflight failure must not launch Harbor or a model request')
    monkeypatch.setattr(subprocess, 'run', unexpected_launch)
    assert evaluate.main(['--tasks-dir', str(tmp_path), '--task-file', str(tasks)]) == 2
    error = capsys.readouterr().err
    assert docker_error in error
    assert 'no benchmark trials started' in error


class MockGraphLLM:
    def __init__(self, delay=0):
        self.delay = delay

    async def __call__(self, purpose, payload):
        if self.delay:
            await asyncio.sleep(self.delay)
        if purpose == "maintain_graph":
            fs = []
            for line in payload["report_lines"]:
                if line["text"].startswith("HIST_"):
                    fs.append(dict(key=f"f{line['line']}", title=line["text"], summary=line["text"], search_description="hash history",
                        start_line=line["line"], end_line=line["line"], anchors=["hash"], reliability="claimed"))
            return {"fragments": fs, "relations": []}
        if purpose == "generate_query":
            return {"queries": ["hash"]}
        if purpose == "select_nodes":
            key = "A002" if payload["role"] == "manager" and any(c["node_id"] == "A002" for c in payload["candidates"]) else "A001" if payload["role"] == "manager" else "E001"
            return {"selected_nodes": [{"node_id": key, "read_level": "summary", "reason": "relevant hash evidence"}], "raw_requests": []}
        raise AssertionError(purpose)


class Role:
    def __init__(self, outputs):
        self.outputs, self.prompts = list(outputs), []
        self.budgets=[]

    async def run_episode(self, prompt, env, budget):
        self.prompts.append(prompt)
        self.budgets.append(asdict(budget))
        return EpisodeResult(status="done", actions_log=self.outputs.pop(0))


@pytest.mark.asyncio
@pytest.mark.parametrize('exclude_graph_time', [False, True])
async def test_legacy_tb_graph_on_off_preserves_prompts_and_scoring_gate(tmp_path, monkeypatch, tb, exclude_graph_time):
    orchestrator, prompts, types, bridge = tb
    async def noop(*args, **kwargs):
        pass
    for name in ("_ensure_remote_layout", "_write_remote_round_text", "_write_remote_text"):
        monkeypatch.setattr(orchestrator, name, noop)
    audit = "状态: complete\n完整性: clean\n契约审计: aligned\n\nHIST_AUDIT_HASH independently checked."
    plan = "当前任务状态:\nVerified state\n\n任务契约:\nUse hash bytes\n\n下一步: CLI任务\n任务:\nCompute hash\n相关验证报告:\nround_001\n边界:\nOnly hash"
    async def execute(enabled):
        manager = Role([plan, plan, "当前任务状态:\nComplete\n下一步: 完成"])
        executor = Role(["HIST_EXEC_HASH attempt one.", "HIST_EXEC_HASH attempt two."])
        auditor = Role([audit, audit.replace("checked.", "checked again.")])
        config = types.HarnessConfig(max_total_episodes=3, log_dir=str(tmp_path / ("on" if enabled else "off")))
        graph = None
        if enabled:
            graph = HistoricalContextGraph(config=HistoricalContextConfig(enabled=True, root=str(tmp_path / "history"), manager_budget=2000, auditor_budget=2000), benchmark="tb-fixture", task_id="real-task", run_id="real-trial", llm=MockGraphLLM(delay=.07 if exclude_graph_time else 0))
            config.historical_context_graph_bridge = bridge.TBHistoricalContextBridge(graph, None)
            config.historical_context_graph_bridge.exclude_graph_time = exclude_graph_time
        operation = orchestrator.run(task="Compute hash", env=object(), agent=executor, orchestrator_agent=manager, cli_task_agent=executor, cli_verifier_agent=auditor, config=config)
        result = await graph.execution_clock.run(operation, .2) if enabled and exclude_graph_time else await operation
        if enabled and exclude_graph_time:
            assert result['elapsed_seconds'] < .2
            assert result['wall_elapsed_seconds'] > .28
            assert result['graph_overhead_seconds'] > .28
            assert result['time_accounting'] == 'exclude_graph'
            assert graph.execution_clock.report()['graph_overhead_by_kind']['retrieval'] > 0
        return result, manager, executor, auditor, graph
    off, off_manager, off_executor, off_auditor, _ = await execute(False)
    on, on_manager, on_executor, on_auditor, graph = await execute(True)
    assert off["completion_satisfied"] and on["completion_satisfied"]
    assert off_executor.prompts == on_executor.prompts
    assert off_manager.budgets==on_manager.budgets and off_executor.budgets==on_executor.budgets and off_auditor.budgets==on_auditor.budgets
    assert "A002" in on_manager.prompts[2] and "A001" not in on_manager.prompts[2]
    assert "--- Round 1 verifier report ---" in off_manager.prompts[2]
    assert "--- Round 1 verifier report ---" not in on_manager.prompts[2]
    assert "E001" in on_auditor.prompts[1] and "HIST_EXEC_HASH attempt two." in on_auditor.prompts[1]
    for before, after in zip(off_manager.prompts, on_manager.prompts):
        assert before.split("历史 verifier 报告原文")[0] == after.split("历史 verifier 报告原文")[0]
    assert (graph.store.root / "raw/round_002/auditor_original_output.md").is_file()


def test_legacy_full_trace_and_protocol_adaptation(tmp_path, tb):
    _, _, _, bridge = tb
    stream = tmp_path / "claude_stream.jsonl"
    stream.write_text("complete trace\n")
    result = EpisodeResult(status="done", actions_log="truncated", metadata={"claude_stream_path": str(stream)})
    assert bridge.full_result(result).actions_log == "complete trace\n"
    assert result.actions_log == "truncated"


@pytest.mark.asyncio
@pytest.mark.parametrize('version',['v1','v2'])
@pytest.mark.parametrize('retrieval_enabled',[False,True])
async def test_tb_prompt_equivalence_on_failure_and_same_long_executor_cap(tmp_path,tb,version,retrieval_enabled):
    _, prompts, types, bridge=tb
    async def failure(*args,**kwargs): raise ValueError('retrieval unavailable')
    graph=HistoricalContextGraph(config=HistoricalContextConfig(enabled=True,version=version,root=str(tmp_path),retrieval=retrieval_enabled),benchmark='prompt',task_id='task',run_id='run',llm=failure)
    from lh_harness.historical_context.schema import ContextNode
    for source,key,kind,applicable in [('executor','E001','execution_context','auditor'),('auditor','A001','audit_context','manager')]:
        raw=graph.store.archive.save('round_001',source+'_output.md','Historical hash evidence.\n')
        ref=graph.store.archive.reference(raw,key,1,1)
        graph.store.commit([ContextNode(key,kind,{'role':source,'round_id':'round_001','report_id':raw},
            {'title':'hash','summary':'Historical hash evidence.','search_description':'hash'},
            {'reliability':'claimed','validity':'active','applicable_roles':[applicable]},raw_refs=[ref]).to_dict()],[])
    hook=bridge.TBHistoricalContextBridge(graph,None)
    cfg=types.HarnessConfig(verifier_task_output_chars=100)
    output='Executor report begin.'+'x'*5000+'Executor report end.'
    args=dict(task='original task',rounds=[],round_index=2,plan_text='current plan',task_output=output,next_step='cli',task_state='state',task_contract='contract',related_verifier_reports='prior report',config=cfg,env=None,budget=None)
    original=prompts.build_role_verifier_prompt(**{k:args[k] for k in ['task','rounds','plan_text','task_output','next_step','task_state','task_contract','related_verifier_reports']},max_task_output_chars=100,prompt_variant=cfg.role_prompt_variant)
    actual=await hook.auditor_prompt(**args)
    assert actual==original and output not in actual
    assert prompts._clip_preserve(output,100) in actual
    manager_args=dict(task='original task',rounds=[],round_index=2,task_state='state',task_contract='contract',max_history_chars=cfg.role_history_chars,prompt_variant=cfg.role_prompt_variant)
    baseline=prompts.build_role_orchestrator_prompt(**manager_args)
    actual=await hook.manager_prompt(original=baseline,**{k:manager_args[k] for k in ['task','rounds','round_index','task_state','task_contract']},config=cfg,env=None,budget=None)
    assert actual==baseline
    if retrieval_enabled:
        prompt_records=[r for r in graph.metrics.records if r['kind']=='prompt_equivalence']
        assert all(r['prompt_hash']==r['original_prompt_hash'] for r in prompt_records)
        assert next(r for r in prompt_records if r['role']=='auditor')['auditor_executor_report_chars']==len(prompts._clip_preserve(output,100))


def test_disabled_config_keeps_original_roles_without_graph_storage(tmp_path):
    (tmp_path / 'task').mkdir()
    (tmp_path / 'task/task.toml').write_text('version="1.0"')
    config = {'agents': [{'model_name': 'same-model', 'kwargs': {'max_rounds': 25}}]}
    options = HistoricalContextConfig(enabled=False, root=str(tmp_path / 'unused-history'))
    result = configure_graph(config, tasks=['task'], dataset=tmp_path, concurrency=5, history=options)
    assert result['agents'][0]['kwargs']['historical_context_options']['enabled'] is False
    assert result['agents'][0]['model_name'] == 'same-model'
    assert result['agents'][0]['kwargs']['max_rounds'] == 25
    assert not (tmp_path / 'unused-history').exists()


@pytest.mark.parametrize('fail_original', [False, True])
def test_comparison_script_runs_off_then_on_and_stops_on_failure(tmp_path, fail_original):
    import os
    import subprocess
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    capture = tmp_path / 'calls.jsonl'
    executable = bin_dir / 'conda'
    executable.write_text('#!' + sys.executable + '\n' + '''import json, os, sys
with open(os.environ['CAPTURE_CALLS'], 'a') as stream:
    stream.write(json.dumps(sys.argv[1:]) + '\\n')
mode = sys.argv[sys.argv.index('--historical-context') + 1]
sys.exit(13 if mode == 'off' and os.environ.get('FAIL_ORIGINAL') == '1' else 0)
''')
    executable.chmod(0o700)
    env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ.get('PATH', ''),
               CAPTURE_CALLS=str(capture), FAIL_ORIGINAL='1' if fail_original else '0',
               LHH_COMPARISON_OUTPUT=str(tmp_path / 'results'), LHH_COMPARISON_RUN_ID='paired-test')
    completed = subprocess.run(['bash', str(ROOT / 'evaluation/run_historical_context_comparison_21.sh'),
        '--task-concurrency', '5', '--base-url', 'http://172.17.0.1:8010/v1'], env=env, capture_output=True, text=True)
    calls = [json.loads(line) for line in capture.read_text().splitlines()]
    modes = [args[args.index('--historical-context') + 1] for args in calls]
    assert modes == (['off'] if fail_original else ['off', 'on'])
    assert completed.returncode == (13 if fail_original else 0)
    for args in calls:
        assert args[args.index('--task-concurrency') + 1] == '5'
        assert args[args.index('--base-url') + 1] == 'http://172.17.0.1:8010/v1'
    if not fail_original:
        assert calls[0][calls[0].index('--jobs-dir') + 1].endswith('/original')
        assert calls[1][calls[1].index('--jobs-dir') + 1].endswith('/graph')
