"""Three-round hash fixture through the production LHH management loop.

Roles are deterministic, but the executor really writes a hash file and the
Auditor independently recalculates it. Only optional graph LLM calls are mocked.
"""
from dataclasses import replace, asdict
import hashlib
import json
from pathlib import Path

import pytest

from lh_harness import manager
from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.backend import AdapterJSONBackend
from lh_harness.historical_context.context_manager import HistoricalContextGraph, from_harness
from lh_harness.historical_context.metrics import provider_usage
from lh_harness.historical_context.storage import estimate_tokens
from lh_harness.role_prompts import build_role_manager_prompt, build_role_auditor_prompt
from lh_harness.types import EpisodeResult, HarnessConfig

TASK = "Compute SHA256(SHA256(b'abc').digest() + b'def') and deliver hash.txt."
CONTRACT = "Use byte concatenation, independent calculation and a final hash.txt file."
PADDING = " Diagnostic record: inspected bytes, path and command arguments; no additional task changes." * 12
EXECUTIONS = [
    ["Read original hash pseudocode.", "Transcribed SHA256 byte-concatenation pseudocode.", "Recorded a failed chained-hash attempt."],
    ["Corrected SHA256 byte concatenation.", "Recomputed final SHA256 bytes.", "Wrote final hash.txt.", "Removed obsolete intermediate output within execution boundary."],
]
AUDITS = [
    ["Image completeness independently checked.", "Pseudocode transcription independently checked.", "SHA256 concatenation semantics independently checked.", "Intermediate artifact remains untrusted.", "Unresolved: final hash computation and delivery."],
    ["Independent final SHA256 calculation matches.", "Pseudocode transcription rechecked.", "Byte concatenation semantics rechecked.", "Final hash.txt independently verified.", "All acceptance constraints independently satisfied."],
]


def report(text):
    return EpisodeResult(status="done", actions_log=text, metadata={"output_text": text})


class Role:
    def __init__(self, name, workspace):
        self.name, self.workspace, self.prompts, self.outputs = name, workspace, [], []
        self.budgets=[]

    async def run_episode(self, prompt, env, budget, live_trajectory_path=None):
        self.prompts.append(prompt)
        self.budgets.append(asdict(budget))
        i = len(self.prompts)
        if self.name == "manager":
            if i <= 2:
                output = f"Next: cli\n\nTask contract:\n{CONTRACT}\n\nCurrent task state:\nVerified state {i}\n\nTask:\nCompute the hash\n\nAcceptance criteria:\nDeliver hash.txt\n\nRelated audit reports:\n" + ("round_001" if i == 2 else "none") + "\n\nBoundaries:\nOnly hash.txt"
            else:
                output = "Next: done\n\nCurrent task state:\nHash verified and delivered"
        elif self.name == "executor":
            self.workspace.mkdir(parents=True, exist_ok=True)
            if i == 2:
                value = hashlib.sha256(hashlib.sha256(b"abc").digest() + b"def").hexdigest()
                (self.workspace / "hash.txt").write_text(value + "\n")
            output = "\n".join(s + PADDING for s in EXECUTIONS[i - 1])
        elif self.name == "auditor":
            if i == 2:
                expected = hashlib.new("sha256", hashlib.new("sha256", b"abc").digest() + b"def").hexdigest()
                assert (self.workspace / "hash.txt").read_text().strip() == expected
            output = ("Status: " + ("incomplete" if i == 1 else "complete") + "\nIntegrity: clean\nContract audit: aligned\n\n" + "\n".join(s + PADDING for s in AUDITS[i - 1]))
        else:
            output = "Final hash delivered and independently checked."
        self.outputs.append(output)
        return report(output)


class GraphLLM:
    def __init__(self, fail=None):
        self.calls, self.fail = [], fail

    async def __call__(self, purpose, payload):
        self.calls.append((purpose, payload))
        if self.fail in {"all", purpose}:
            raise RuntimeError("injected model failure")
        if purpose == "maintain_graph":
            fs = []
            for item in payload["report_lines"]:
                if "Diagnostic record:" not in item["text"]:
                    continue
                summary = item["text"].split(" Diagnostic record:")[0]
                fs.append(dict(key=f"f{item['line']}", title=summary, summary=summary, search_description="SHA256 hash computation file delivery semantics acceptance",
                    start_line=item["line"], end_line=item["line"], anchors=["SHA256", "file delivery"], task_tags=["hash"], reliability="claimed" if payload["role"] == "executor" else "verified",
                    **({"independent_evidence": summary} if payload["role"] == "auditor" and "independent" in summary.lower() else {})))
            relations = []
            if payload["role"] == "auditor":
                def relate(source, target, kind, reason):
                    relations.append(dict(source=source["key"], target=target, relation=kind, reason=reason, evidence_quote=source["summary"]))
                if payload["round_id"] == "round_001":
                    relate(fs[2], "E002", "verifies", "Independent audit of transcription semantics")
                else:
                    relate(fs[0], "E005", "verifies", "Independent recomputation matches executed hash")
                    relate(fs[3], "E006", "verifies", "Independent file read verifies delivery")
                    relate(fs[0], "A005", "supersedes", "Independent final computation resolves previous gap")
                    relate(fs[0], fs[4]["key"], "supports", "Independent hash evidence supports acceptance conclusion")
            return {"fragments": fs, "relations": relations}
        if purpose == "generate_query":
            return {"queries": ["SHA256 hash file delivery"], "max_hops": 1}
        if purpose == "compact_selection":
            return {"selected_nodes": [], "raw_requests": []}
        if purpose == "select_nodes":
            available = {n["node_id"] for n in payload["candidates"]}
            keys = ["E002", "E003"] if payload["role"] == "auditor" else (["A006", "A009", "A010"] if "A010" in available else ["A003", "A005"])
            return {"selected_nodes": [{"node_id": key, "read_level": "summary", "reason": "Needed historical method or completion evidence"} for key in keys if key in available], "raw_requests": []}
        raise AssertionError(purpose)


@pytest.fixture
def no_remote(monkeypatch):
    async def noop(*args, **kwargs):
        pass
    for name in ("_ensure_remote_layout", "_write_remote_round_text", "_write_remote_text"):
        monkeypatch.setattr(manager, name, noop)


async def scenario(tmp_path, monkeypatch, *, enabled=True, fail=None, roles=None, resume=False, graph=None, graph_llm=None, auditor_chars=24000):
    workspace = tmp_path / "workspace"
    options = HistoricalContextConfig(**dict(enabled=enabled, root=str(tmp_path / "history"), manager_budget="auto", auditor_budget="auto", **(roles or {})))
    config = HarnessConfig(max_total_episodes=3, workspace_path=str(workspace), harness_dir=str(tmp_path / "harness"), log_dir=str(tmp_path / "logs"), historical_context=options, benchmark_name="hash_fixture", benchmark_task_id="sha256-concat", run_id="run-001",auditor_output_chars=auditor_chars)
    llm = graph_llm or GraphLLM(fail)
    graph = graph or (HistoricalContextGraph(config=options, benchmark="hash_fixture", task_id="sha256-concat", run_id="run-001", llm=llm) if enabled else None)
    if graph is not None:
        class GraphAgent:
            async def run_episode(self, prompt, env, budget, live_trajectory_path=None):
                _, operation, payload = prompt.split("\n", 2)
                return report(json.dumps(await llm(operation.removeprefix("Operation: "), json.loads(payload))))
        graph.llm = AdapterJSONBackend(GraphAgent(), object(), config.manager_budget, graph.metrics)
    monkeypatch.setattr(manager, "historical_context_from_harness", lambda c, t: graph)
    agents = {role: Role(role, workspace) for role in ("manager", "executor", "auditor", "final_response")}
    result = await manager.run(task=TASK, config=config, env=object(), manager_agent=agents["manager"], cli_executor_agent=agents["executor"], gui_executor_agent=agents["executor"], cli_auditor_agent=agents["auditor"], gui_auditor_agent=agents["auditor"], final_response_agent=agents["final_response"], resume=resume)
    return result, agents, graph, llm


def mandatory_manager(prompt):
    start = prompt.index("Historical auditor reports by round")
    end = prompt.index("Harness management feedback")
    return prompt[:start], prompt[end:]


def mandatory_auditor(prompt):
    start = prompt.index("Related auditor reports (background")
    end = prompt.index("Acceptance-constraint", start)
    # Optional graph injection comes after the complete original prompt.
    return prompt[:start], prompt[end:].split("\n\n<selected_historical_context>")[0]


class ActiveHashLLM:
    """Deterministic JSON model for the real three-role hash loop."""
    def __init__(self): self.calls=[]
    async def __call__(self,purpose,payload):
        self.calls.append((purpose,payload))
        if purpose=='maintain_graph':
            from lh_harness.historical_context.evidence_validator import EXPERIENCE_FIELDS
            kind='audit_context' if payload['role']=='auditor' else 'execution_context'
            fragments=[]
            for line in payload['report_lines']:
                text=line['text']
                if not text or text.startswith(('Status:','Integrity:','Contract audit:')): continue
                experience={k:[] if t is list else '' for k,t in EXPERIENCE_FIELDS[kind].items()}
                field='verified_claims' if kind=='audit_context' else 'action'
                experience[field]=[text]
                fragments.append(dict(key='line'+str(line['line']),node_type=kind,title=text.split('.')[0],summary='Historical experience: '+text.split('.')[0]+'.',
                    search_description='SHA256 hash bytes verification',operational_insight='',experience=experience,
                    evidence=[dict(start_line=line['line'],end_line=line['line'],quote=text)],
                    fact_bindings=[dict(field='summary',evidence_indexes=[0]),dict(field='experience.'+field,evidence_indexes=[0])],anchors=['SHA256'],
                    reliability='verified' if kind=='audit_context' else 'claimed',independent_evidence=text if kind=='audit_context' else ''))
            relations=[]
            if payload['role']=='auditor' and payload['round_id']=='round_002':
                relations=[dict(source=fragments[0]['key'],target='E005',relation='verifies',reason='Independent recomputation matches',evidence_quote=fragments[0]['independent_evidence'],confidence=.95,validity='active')]
            return {'fragments':fragments,'relations':relations}
        if purpose=='retrieval_plan':
            return {'goal':'SHA256 history','role':payload['role'],'stop':payload['round_id']=='round_001'}
        if purpose=='navigate_graph': return {'tool_calls':[{'name':'find_nodes_by_concept','arguments':{'concept':'SHA256'}}]}
        if purpose=='assess_evidence': return {'sufficiency':'sufficient','supported_findings':['Relevant hash evidence']}
        if purpose=='select_active_context':
            candidates=payload['candidates']
            if not candidates: return {'selected_nodes':[]}
            node=next((n for n in reversed(candidates) if n['node_id']=='E003'),candidates[-1])
            return {'selected_nodes':[dict(node_id=node['node_id'],priority='Useful',read_level='summary',relevance_reason='Related hash action',evidence_reason='Archived source',applicability='Same hash composition',reliability=node['metadata']['reliability'])]}
        if purpose=='compact_active_context': return {'selected_nodes':[]}
        raise AssertionError(purpose)


@pytest.mark.asyncio
async def test_v2_actual_three_role_loop_injects_nodes_and_keeps_executor_bytes(tmp_path,monkeypatch,no_remote):
    off,baseline,_,_=await scenario(tmp_path/'off',monkeypatch,enabled=False)
    on,agents,graph,llm=await scenario(tmp_path/'v2',monkeypatch,roles={'version':'v2'},graph_llm=ActiveHashLLM())
    assert off['completion_satisfied'] and on['completion_satisfied']
    assert graph.store.snapshot()['nodes']
    assert any(e['relation']=='verifies' for e in graph.store.snapshot()['edges'])
    assert '<selected_historical_context>' in agents['manager'].prompts[2]
    assert '<selected_historical_context>' in agents['auditor'].prompts[1]
    assert 'E003' in agents['auditor'].prompts[1]
    for before,after in zip(baseline['executor'].prompts,agents['executor'].prompts):
        assert before.replace(str(tmp_path/'off'),'ROOT')==after.replace(str(tmp_path/'v2'),'ROOT')
    for before,after in zip(baseline['manager'].prompts,agents['manager'].prompts):
        assert mandatory_manager(before)==mandatory_manager(after)
    assert any(p=='navigate_graph' for p,_ in llm.calls)
    assert not any(r['kind']=='retrieval_failure' for r in graph.metrics.records)
    for role in ('manager','executor','auditor'):
        assert baseline[role].budgets==agents[role].budgets


@pytest.mark.asyncio
async def test_main_loop_long_report_cap_and_exact_fallback_prompt(tmp_path,monkeypatch,no_remote):
    off,baseline,_,_=await scenario(tmp_path/'off',monkeypatch,enabled=False,auditor_chars=100)
    on,agents,graph,_=await scenario(tmp_path/'on',monkeypatch,fail='generate_query',auditor_chars=100)
    assert off['completion_satisfied'] and on['completion_satisfied']
    for before,after in zip(baseline['auditor'].prompts,agents['auditor'].prompts):
        assert before.replace(str(tmp_path/'off'),'ROOT')==after.replace(str(tmp_path/'on'),'ROOT')
        assert '[truncated' in after
    assert any(r['kind']=='prompt_equivalence' and r['role']=='auditor' and r['exact_original_prompt'] for r in graph.metrics.records)


@pytest.mark.asyncio
async def test_hash_three_rounds_and_mandatory_regression(tmp_path, monkeypatch, no_remote):
    original, baseline, _, _ = await scenario(tmp_path / "off", monkeypatch, enabled=False)
    enabled, agents, graph, llm = await scenario(tmp_path / "on", monkeypatch)
    assert original["completion_satisfied"] and enabled["completion_satisfied"], enabled
    state = graph.store.snapshot()
    assert [key for key in state["nodes"] if key.startswith("E")] == [f"E{i:03d}" for i in range(1, 8)]
    assert [key for key in state["nodes"] if key.startswith("A")] == [f"A{i:03d}" for i in range(1, 11)]
    assert state["nodes"]["E005"]["metadata"]["reliability"] == "verified"
    assert state["nodes"]["A005"]["metadata"]["validity"] == "superseded"
    assert any(e["source"] == "A006" and e["target"] == "E005" and e["relation"] == "verifies" for e in state["edges"])
    prompt = agents["manager"].prompts[2]
    assert all(key in prompt for key in ("A006", "A009", "A010"))
    assert "A001" not in prompt and "A007" not in prompt and "--- Round 1 auditor report ---" not in prompt
    assert "Latest authoritative audit gate" in prompt
    prompt = agents["auditor"].prompts[1]
    assert all(key in prompt for key in ("E002", "E003")) and "A001" not in prompt
    assert agents["executor"].outputs[1] in prompt
    # Normalize only the independently chosen filesystem roots. Every remaining
    # byte of the Executor's original prompt/package must match.
    for before, after in zip(baseline["executor"].prompts, agents["executor"].prompts):
        assert before.replace(str(tmp_path / "off"), "ROOT") == after.replace(str(tmp_path / "on"), "ROOT")
    for before, after in zip(baseline["manager"].prompts, agents["manager"].prompts):
        assert mandatory_manager(before) == mandatory_manager(after)
    for before, after in zip(baseline["auditor"].prompts, agents["auditor"].prompts):
        b = [s.replace(str(tmp_path / "off"), "ROOT") for s in mandatory_auditor(before)]
        a = [s.replace(str(tmp_path / "on"), "ROOT") for s in mandatory_auditor(after)]
        assert b == a
    assert not any(n["source"]["role"] == "manager" for n in state["nodes"].values())
    assert enabled["historical_context"]["provider_total_tokens"] is None
    original_inputs = sum(estimate_tokens(p) for role in baseline.values() for p in role.prompts)
    original_outputs = sum(estimate_tokens(p) for role in baseline.values() for p in role.outputs)
    history = [r for r in graph.metrics.records if r["kind"] == "history"]
    summary = {role: {"original_history_tokens": sum(r["original_history_tokens"] for r in history if r["role"] == role), "injected_history_tokens": sum(r["injected_history_tokens"] for r in history if r["role"] == role)} for role in ("manager", "auditor")}
    summary.update(original_total_input_tokens=original_inputs, original_total_tokens=original_inputs + original_outputs,
        graph_total_input_tokens=graph.metrics.report()["estimated_total_input_tokens"], graph_total_tokens=graph.metrics.report()["estimated_total_tokens"],
        extra={kind: sum(r["estimated_input_tokens"] + r.get("estimated_output_tokens", 0) for r in graph.metrics.records if r["kind"] == kind) for kind in ("graph_maintenance", "retrieval")})
    print("HASH_METRICS=" + json.dumps(summary, ensure_ascii=False))


@pytest.mark.asyncio
@pytest.mark.parametrize("fail", ["maintain_graph", "generate_query", "select_nodes"])
async def test_model_failure_preserves_original_history_and_success(tmp_path, monkeypatch, no_remote, fail):
    result, agents, graph, _ = await scenario(tmp_path, monkeypatch, fail=fail)
    assert result["completion_satisfied"], result
    assert "--- Round 1 auditor report ---" in agents["manager"].prompts[2]
    assert (graph.store.root / "raw/round_001/executor_output.md").exists()
    assert (graph.store.root / "raw/round_002/auditor_report.md").exists()
    assert any(r["kind"] == "retrieval_failure" for r in graph.metrics.records)


@pytest.mark.asyncio
async def test_role_switches_and_full_current_execution(tmp_path, monkeypatch, no_remote):
    result, agents, _, llm = await scenario(tmp_path, monkeypatch, roles={"manager": False, "auditor": False})
    assert result["completion_satisfied"]
    assert "--- Round 1 auditor report ---" in agents["manager"].prompts[2]
    assert all(purpose == "maintain_graph" for purpose, _ in llm.calls)


@pytest.mark.parametrize("role", ["manager", "auditor"])
def test_config_whitelist_and_disabled_default(tmp_path, role):
    assert not HistoricalContextConfig.load("configs/historical_context.toml").enabled
    target = tmp_path / "bad.toml"
    target.write_text(f'[historical_context]\nenabled=true\n[historical_context.{role}]\nallowed_node_types=["audit_context", "execution_context"]\n')
    with pytest.raises(ValueError, match="whitelist"):
        HistoricalContextConfig.load(target)


def test_task_run_isolation_and_real_task_id(tmp_path):
    options = HistoricalContextConfig(enabled=True, root=str(tmp_path))
    config = HarnessConfig(historical_context=options, benchmark_name="benchmark", benchmark_task_id="actual-task", run_id="actual-run")
    first = from_harness(config, TASK)
    second = from_harness(replace(config, run_id="another-run"), TASK)
    third = from_harness(replace(config, benchmark_task_id="another-task"), TASK)
    assert len({first.store.root, second.store.root, third.store.root}) == 3
    with pytest.raises(ValueError, match="real benchmark_task_id"):
        from_harness(replace(config, benchmark_task_id=None), TASK)
    assert from_harness(replace(config, historical_context=HistoricalContextConfig()), TASK) is None


def test_usage_distinguishes_actual_from_estimate():
    result = EpisodeResult(status="done", actions_log='{"type":"turn.completed","usage":{"input_tokens":30,"output_tokens":5}}\n')
    assert provider_usage(result)["total_tokens"] == 35
    assert provider_usage(report("plain text")) is None


@pytest.mark.asyncio
async def test_explicit_mandatory_only_fallback_and_operator_instructions(tmp_path, monkeypatch, no_remote):
    options = HistoricalContextConfig(enabled=True, root=str(tmp_path / "history"), retrieval_failure="mandatory_only")
    graph = HistoricalContextGraph(config=options, benchmark="hash_fixture", task_id="sha256-concat", run_id="run-001", llm=GraphLLM("maintain_graph"))
    result, agents, graph, _ = await scenario(tmp_path, monkeypatch, fail="maintain_graph", graph=graph)
    assert result["completion_satisfied"]
    assert "--- Round 1 auditor report ---" not in agents["manager"].prompts[2]
    assert "Latest authoritative audit gate" in agents["manager"].prompts[2]
    arguments = dict(task=TASK, rounds=[], round_index=1, task_state="exact state", task_contract=CONTRACT, round_budget=3, language="en", max_history_chars=10000)
    prompt = await graph.manager_prompt(original_prompt=build_role_manager_prompt(**arguments) + "OPERATOR_NOTE", rounds=[], round_id="round_001", agent=None, env=None, budget=None, builder_args=arguments, operator_suffix="OPERATOR_NOTE")
    assert prompt.endswith("OPERATOR_NOTE") and CONTRACT in prompt and "exact state" in prompt


@pytest.mark.asyncio
async def test_auditor_keeps_long_current_executor_report(tmp_path, monkeypatch, no_remote):
    options = HistoricalContextConfig(enabled=True, root=str(tmp_path / "history"))
    graph = HistoricalContextGraph(config=options, benchmark="hash_fixture", task_id="sha256-concat", run_id="run-001", llm=GraphLLM())
    output = "BEGIN_CURRENT_EXECUTION\n" + "actual execution detail\n" * 2000 + "END_CURRENT_EXECUTION"
    args = dict(task=TASK, plan_text="current subtask", executor_output=output, next_step="cli", task_contract=CONTRACT, task_state="exact state", max_executor_output_chars=len(output))
    mandatory = build_role_auditor_prompt(**args)
    actual = await graph.auditor_prompt(original_prompt=mandatory, mandatory=mandatory, original_history="", rounds=[], round_id="round_001", agent=None, env=None, budget=None)
    assert output in actual and len(output) > 24000
    assert actual == mandatory


def test_graph_backend_restricts_copy_preserving_role_adapter(tmp_path):
    from lh_harness.adapters.codex import CodexAdapter
    from lh_harness.adapters.claude_code import ClaudeCodeAdapter
    from lh_harness.historical_context.metrics import Metrics
    metrics = Metrics(tmp_path / "metrics.json")
    original = CodexAdapter(model="configured-model", hidden_paths=("/existing-path",))
    backend = AdapterJSONBackend(original, object(), HarnessConfig().manager_budget, metrics)
    assert "--dangerously-bypass-approvals-and-sandbox" in original.command_template
    assert "--sandbox read-only" in backend.agent.command_template
    assert "configured-model" in backend.agent.command_template
    assert original.hidden_paths == ("/existing-path",)
    claude = ClaudeCodeAdapter(model="configured-claude", role="cli_auditor")
    backend = AdapterJSONBackend(claude, object(), HarnessConfig().manager_budget, metrics)
    assert "--disallowedTools Bash 'mcp__*'" in backend.agent.command_template
    assert "--disallowedTools Bash 'mcp__*'" not in claude.command_template


@pytest.mark.asyncio
async def test_graph_cancellation_preserves_raw_and_run_cancellation(tmp_path):
    import asyncio
    options = HistoricalContextConfig(enabled=True, root=str(tmp_path))
    graph = HistoricalContextGraph(config=options, benchmark="hash_fixture", task_id="sha256-concat", run_id="cancelled", llm=GraphLLM("all"))
    cancelled = EpisodeResult(status="cancelled", actions_log="partial executor trace")
    await graph.archive("executor", "round_001", "partial execution report", cancelled, None, None, None)
    assert not graph.llm.calls
    assert (graph.store.root / "raw/round_001/executor_output.md").read_text() == "partial execution report"
    class CancelledAgent:
        async def run_episode(self, prompt, env, budget):
            return cancelled
    backend = AdapterJSONBackend(CancelledAgent(), object(), HarnessConfig().manager_budget, graph.metrics)
    with pytest.raises(asyncio.CancelledError):
        await backend("generate_query", {"role": "manager"})
