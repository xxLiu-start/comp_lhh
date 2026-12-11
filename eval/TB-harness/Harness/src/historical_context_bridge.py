"""Optional graph hooks around the unchanged TB role and completion contracts."""
from __future__ import annotations

from copy import copy
import json
from pathlib import Path
from types import SimpleNamespace

from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.types import ManagedRound
from lh_harness.historical_context.timing import graph_work
from role_prompts import (build_role_orchestrator_prompt, build_role_verifier_prompt,
                          format_verified_intermediate_context, _clip_preserve)
from verifier_agent import parse_verify_report


def normalized_rounds(rounds):
    return [ManagedRound(round_index=r.round_index, next_step=r.next_step, plan_text=r.plan_text,
        executor_output=r.task_output, auditor_report=r.verifier_report, harness_feedback=r.harness_feedback,
        task_state=r.task_state, task_contract=r.task_contract, related_report_refs=r.related_report_refs,
        executor_status=r.task_status, auditor_status=r.verifier_status) for r in rounds]


class EpisodeAdapter:
    """Adapt the existing Harbor backend protocol; preserve sampling and budgets."""
    def __init__(self, original):
        self.original = original

    @property
    def usage_totals(self):
        return self.original.usage_totals

    async def run_episode(self, prompt, env, budget, live_trajectory_path=None):
        result = await self.original.run_episode(prompt, env, budget)
        result = copy(result)
        result.metadata = dict(result.metadata)
        if "n_input_tokens" in result.metadata and "n_output_tokens" in result.metadata:
            result.metadata["usage"] = {"input_tokens": result.metadata["n_input_tokens"],
                                        "output_tokens": result.metadata["n_output_tokens"]}
        return result


def full_result(result):
    """The legacy result may cap actions_log; its stream artifact is complete."""
    value = copy(result)
    stream = result.metadata.get("claude_stream_path")
    if stream and Path(stream).is_file():
        value.actions_log = Path(stream).read_text(encoding="utf-8")
    return value



class UnavailableContextGraphV3:
    """Fail-closed bridge: preserve mandatory current context, never raw history."""
    def __init__(self, root, execution_clock):
        self.config = SimpleNamespace(version="v3")
        self.store = SimpleNamespace(root=Path(root))
        self.execution_clock = execution_clock

    def role_enabled(self, role):
        return role in {"manager", "auditor"}

    async def choose(self, *args, **kwargs):
        return ""

    def record_assembly(self, *args, **kwargs):
        return None

    def record_episode(self, *args, **kwargs):
        return None

    async def archive(self, *args, **kwargs):
        return None

    async def audit_utilities(self, *args, **kwargs):
        return None


class TBHistoricalContextBridge:
    def __init__(self, graph: HistoricalContextGraph, graph_agent):
        self.graph, self.graph_agent = graph, graph_agent
        self.exclude_graph_time = False

    @property
    def execution_clock(self):
        return self.graph.execution_clock

    @graph_work('retrieval')
    async def manager_prompt(self, *, original, task, rounds, round_index, task_state, task_contract, config, env, budget):
        if not self.graph.role_enabled("manager") and self.graph.config.version != "v3":
            return original
        arguments = dict(task=task, rounds=[] if self.graph.config.version == 'v3' else rounds, round_index=round_index, task_state=task_state,
            task_contract=task_contract, max_history_chars=config.role_history_chars, prompt_variant=config.role_prompt_variant)
        latest = next((r for r in reversed(rounds) if r.verifier_report.strip()), None)
        gate = ""
        if latest:
            audit = parse_verify_report(latest.verifier_report, latest.round_index)
            gate = "最新权威审计门控（必须保留；历史选择不得覆盖）:\n" + json.dumps({
                "round_id": audit.round_id, "status": audit.status, "integrity_status": audit.integrity_status,
                "contract_audit_status": audit.contract_audit_status, "evidence_level": audit.evidence_level,
                "blockers": audit.blockers, "missing": audit.missing, "integrity_findings": audit.integrity_findings,
                "artifact_actions": audit.artifact_actions}, ensure_ascii=False)
        mandatory = build_role_orchestrator_prompt(**arguments, historical_context="", latest_audit_gate=gate)
        original_history = format_verified_intermediate_context(rounds, max_chars=config.role_history_chars)
        query_context = json.dumps(dict(task=task, task_state=task_state, task_contract=task_contract), ensure_ascii=False) + gate
        renderer = lambda history: build_role_orchestrator_prompt(**arguments, historical_context=history, latest_audit_gate=gate)
        selected = await self.graph.choose("manager", mandatory, original_history, f"round_{round_index:03d}",
            normalized_rounds(rounds), self.graph_agent, env, budget, query_context=query_context, render_prompt=renderer)
        if selected is None:
            safe = renderer("") if self.graph.config.version == 'v3' else original
            self.graph.record_assembly('manager', f'round_{round_index:03d}', safe, original)
            return safe
        prompt = renderer(selected)
        self.graph.record_assembly('manager', f'round_{round_index:03d}', prompt, original)
        return prompt

    @graph_work('retrieval')
    async def auditor_prompt(self, *, task, rounds, round_index, plan_text, task_output, next_step, task_state,
                             task_contract, related_verifier_reports, config, env, budget):
        arguments = dict(task=task, rounds=rounds, plan_text=plan_text, task_output=task_output, next_step=next_step,
            task_state=task_state, task_contract=task_contract, prompt_variant=config.role_prompt_variant,
            max_task_output_chars=config.verifier_task_output_chars)
        original = build_role_verifier_prompt(**arguments, related_verifier_reports=related_verifier_reports)
        if not self.graph.role_enabled("auditor") and self.graph.config.version != "v3":
            return original
        mandatory = build_role_verifier_prompt(**arguments, related_verifier_reports="")
        query_context = json.dumps({**{k:arguments[k] for k in ('task','plan_text','task_state','task_contract')},
            'task_output':_clip_preserve(task_output.rstrip(),config.verifier_task_output_chars)},ensure_ascii=False)
        selected = await self.graph.choose("auditor", mandatory, related_verifier_reports, f"round_{round_index:03d}",
            normalized_rounds(rounds), self.graph_agent, env, budget, query_context=query_context,
            render_prompt=lambda history: mandatory + ('\n\n' + history if history else ''))
        chars = len(_clip_preserve(task_output.rstrip(), config.verifier_task_output_chars))
        if selected is None:
            safe = mandatory if self.graph.config.version == 'v3' else original
            self.graph.record_assembly('auditor', f'round_{round_index:03d}', safe, original, executor_report_chars=chars)
            return safe
        prompt = mandatory + ("\n\n" + selected if selected else "")
        self.graph.record_assembly('auditor', f'round_{round_index:03d}', prompt, original, executor_report_chars=chars)
        return prompt

    @graph_work('maintenance')
    async def record(self, role, round_index, prompt, output, result, env, budget, *, original_only=False):
        result = full_result(result)
        self.graph.record_episode(role, prompt, result)
        await self.graph.archive(role, f"round_{round_index:03d}", output, result, self.graph_agent, env, budget,
            archive_name="auditor_original_output.md" if original_only else None, extract=not original_only,
            prompt_text=prompt)

    @graph_work('maintenance')
    async def audit_report(self, round_index, report, result, env, budget):
        await self.graph.archive("auditor", f"round_{round_index:03d}", report, full_result(result), self.graph_agent, env, budget,
            extraction_raw_file=f"raw/round_{round_index:03d}/auditor_original_output.md")
        await self.graph.audit_utilities(self.graph_agent,env,budget)
