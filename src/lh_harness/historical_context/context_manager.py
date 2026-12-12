from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
import re
from dataclasses import replace

from ..role_prompts import build_role_manager_prompt, format_verified_intermediate_context
from ..auditor_agent import parse_audit_report
from .assembly import ContextAssembler
from .backend import AdapterJSONBackend
from .config import HistoricalContextConfig
from .maintenance import GraphMaintainer
from .metrics import Metrics
from .retrieval import RoleAwareContextSelector
from .storage import FileStore, digest, estimate_tokens
from .timing import GraphExecutionClock, graph_work, graph_bookkeeping
from .experience_construction import ExperienceGraphMaintainer
from .active_retrieval import ActiveGraphRetriever
from .context_graph_v3 import (
    ContextGraphV3Store, ContextGraphV3Maintainer, ContextGraphV3Retriever,
    GraphConstructionError, GraphRetrievalError, ROLE_SOURCE_MAP,
)

logger = logging.getLogger(__name__)


def path_component(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,160}", value) or value in {".", ".."}:
        raise ValueError("invalid benchmark/task/run identity")
    return value


class HistoricalContextGraph:
    def __init__(self, *, config: HistoricalContextConfig, benchmark: str, task_id: str, run_id: str, llm=None):
        self.config = config
        self.graph_root = Path(config.root).expanduser().absolute() / path_component(benchmark) / path_component(task_id) / path_component(run_id)
        self.store = FileStore(self.graph_root)
        self.v3_store = ContextGraphV3Store(self.graph_root) if config.version in {'v3','v4'} else None
        self.metrics = Metrics(self.store.root / "metrics.json")
        self.llm = llm
        self._failed_sources: set[str] = set()
        self.execution_clock = GraphExecutionClock()
        self.last_selections = {}
        self._utility_runtime = None
        self._utility_prompts = {}
        self._assembled_prompts={}

    def bind(self, agent, env, budget):
        if self.config.version in {'v2','v3','v4'} and self.config.tokenizer_path is None:
            leaf, seen = agent, set()
            while hasattr(leaf,'original') and id(leaf) not in seen:
                seen.add(id(leaf)); leaf=leaf.original
            model = getattr(leaf,'model',None) or getattr(leaf,'model_name',None)
            if isinstance(model,str) and (Path(model)/'tokenizer.json').is_file():
                self.config = replace(self.config,tokenizer_path=str(Path(model)/'tokenizer.json'))
        return self.llm or AdapterJSONBackend(agent, env, budget, self.metrics,
            maintenance_timeout_seconds=self.config.maintenance_timeout_seconds,
            retrieval_timeout_seconds=self.config.retrieval_timeout_seconds,
            maintenance_max_output_tokens=self.config.graph_max_output_tokens,
            retrieval_max_output_tokens=self.config.active_max_output_tokens if self.config.version in {'v2','v3','v4'} else self.config.graph_max_output_tokens,
            json_repair_attempts=1 if self.config.version in {'v2','v3','v4'} else 0)

    @graph_bookkeeping
    def record_episode(self, role, prompt, result):
        try:
            self.metrics.episode(role, prompt, result, result.duration_ms / 1000)
            self.metrics.add('role_prompt', role=role, prompt_hash=digest(prompt), prompt_chars=len(prompt))
            assembled=self._assembled_prompts.get(role,{})
            ids=assembled.get('ids',[]) if assembled.get('prompt_hash')==digest(prompt) else []
            if role in {'manager','auditor'}:
                from .metrics import provider_usage
                self.metrics.add('role_context_use',role=role,prompt_hash=digest(prompt),injected_node_ids=ids,
                    injection_status='submitted_to_role_backend',role_status=result.status,provider_completion_observed=provider_usage(result) is not None)
                for (pending_role,_),record in self._utility_prompts.items():
                    if pending_role==role and record['prompt']==prompt and result.status=='done':
                        record['usage_confirmed']=True
        except Exception:
            logger.warning("historical context metric write failed", exc_info=True)

    @graph_work("maintenance")
    async def archive(self, role, round_id, text, result, agent, env, budget, *, archive_name=None, extract=True, extraction_raw_file=None, visible_report_lines=None, prompt_text=None):
        self._utility_runtime = (agent,env,budget)
        try:
            # Save full output and trajectory before any LLM call. Manager
            # output is archived for provenance but never extracted into nodes.
            name = archive_name or {"manager": "manager_output.md", "executor": "executor_output.md", "auditor": "auditor_report.md"}[role]
            raw = self.store.archive.save(round_id, name, text)
            trace_raw = self.store.archive.save(round_id, f"{role}_tool_trace.jsonl", result.actions_log or "")
            prompt_raw = None
            if isinstance(prompt_text, str) and prompt_text.strip():
                prompt_raw = self.store.archive.save(round_id, f"{role}_input_prompt.md", prompt_text)
            if self.config.version in {"v3","v4"} and self.config.maintenance and self.config.construction and result.status != "cancelled":
                # Only index evidence that is consumed by a later role:
                # Executor evidence feeds the Auditor; Auditor evidence feeds
                # the next Manager. Manager outputs and role input prompts are
                # archived for provenance but are not reusable experience.
                raw_files = []
                if extract and role in {"executor", "auditor"}:
                    raw_files.extend([extraction_raw_file or raw, raw, trace_raw])
                if raw_files:
                    await ContextGraphV3Maintainer(self.v3_store, self.bind(agent, env, budget), self.config, self.metrics).ingest(
                        role, round_id, list(dict.fromkeys(raw_files)))
            elif role != "manager" and self.config.maintenance and self.config.construction and extract and result.status != "cancelled":
                if self.config.version == 'v1' and role in self._failed_sources:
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
                if self.config.version == 'v2':
                    key = f'{role}:{round_id}:{digest(text)}'
                    await ExperienceGraphMaintainer(self.store, self.bind(agent, env, budget), self.config, self.metrics).ingest(
                        role, round_id, extraction_raw_file or raw, completion_key=key, trusted_audit=trusted,
                        trace_file=f'raw/{round_id}/{role}_tool_trace.jsonl',visible_report_lines=visible_report_lines)
                elif self.config.version == 'v1':
                    await GraphMaintainer(self.store, self.bind(agent, env, budget), self.config.max_candidates, self.config.max_anchors).ingest(
                        role, round_id, extraction_raw_file or raw,
                        completion_key=f"{role}:{round_id}:{digest(text)}", trusted_audit=trusted)
        except Exception as exc:
            if role != "manager" or self.config.version in {"v3","v4"}:
                self._failed_sources.add(role)
                if self.config.version in {"v3","v4"} and extract and role in {"executor", "auditor"}:
                    self.metrics.add(
                        "context_graph_construction_error", role=role,
                        round_id=round_id, error_type=type(exc).__name__, error=str(exc),
                    )
                    if isinstance(exc, GraphConstructionError):
                        raise
                    raise GraphConstructionError(
                        f"failed to archive/build {role} historical graph source for {round_id}: {exc}"
                    ) from exc
                if self.config.version == 'v2' and self.config.construction and extract:
                    try:
                        key = f'{role}:{round_id}:{digest(text)}'
                        snapshot=self.store.snapshot()
                        canonical=key in snapshot['processed'] or snapshot['sources'].get(key,{}).get('status') in {'partial','processed'}
                        if not canonical:
                            previous = snapshot['sources'].get(key, {})
                            self.store.commit([], [], source_updates={key: {'role': role, 'round_id': round_id,
                                'raw_file': extraction_raw_file or raw, 'status': 'unavailable', 'trusted_audit': locals().get('trusted', False),
                                'visible_report_lines':visible_report_lines,
                                'attempts': previous.get('attempts', 0)+1, 'error': str(exc)}})
                        self.metrics.add('construction_failure', role=role, round_id=round_id, error=str(exc), canonical_commit_succeeded=canonical)
                    except Exception:
                        logger.warning('could not record unavailable graph source', exc_info=True)
            logger.warning("historical context archive/maintenance failed; original run continues: %s", exc)
            try:
                self.metrics.add("maintenance_failure", role=role, round_id=round_id, error=str(exc))
            except Exception:
                logger.warning("could not persist historical context failure metric", exc_info=True)

    @graph_work("maintenance")
    async def reconcile_v3_sources(self, *, before_round, roles, agent, env, budget):
        maintainer = ContextGraphV3Maintainer(
            self.v3_store, self.bind(agent, env, budget), self.config, self.metrics
        )
        await maintainer.repair_unready_sources(
            before_round=before_round, roles=roles
        )

    def complete(self, role, rounds) -> bool:
        source = "auditor" if role == "manager" else "executor"
        field = "auditor_report" if source == "auditor" else "executor_output"
        processed = self.store.snapshot()["processed"]
        return all(f'{source}:round_{r.round_index:03d}:{digest(getattr(r, field))}' in processed for r in rounds if getattr(r, field))

    @graph_work("retrieval")
    async def choose(self, role, mandatory, original, round_id, rounds, agent, env, budget, *, query_context=None, render_prompt=None):
        self.last_selections.pop(role,None)
        history_expected = False
        try:
            if not self.role_enabled(role):
                return None
            if self.config.version in {"v3","v4"}:
                current_round = int(round_id.split("_", 1)[1])
                source_roles = ROLE_SOURCE_MAP.get(role, ())
                # Manager runs before the current round's Executor/Auditor;
                # Auditor runs after the current Executor has been archived.
                # Thus Manager sees prior Auditor rounds (< current), while
                # Auditor may see the current Executor round (<= current).
                history_cutoff = current_round + (1 if role == "auditor" else 0)
                history_expected = bool(original.strip()) or self.v3_store.has_prior_sources(
                    before_round=history_cutoff, roles=source_roles
                )
                if not history_expected:
                    self.last_selections[role] = {
                        "role": role, "round_id": round_id,
                        "candidate_node_ids": [], "selected_node_ids": [],
                        "expanded_node_ids": [], "injected_node_ids": [],
                        "stop_reason": "first_round_no_historical_experience",
                        "expected_source_roles": list(source_roles),
                    }
                    self.metrics.add("context_graph_retrieval", **self.last_selections[role])
                    return ""
                await self.reconcile_v3_sources(
                    before_round=history_cutoff, roles=source_roles,
                    agent=agent, env=env, budget=budget,
                )
                self.v3_store.assert_sources_ready(
                    before_round=history_cutoff,
                    roles=source_roles,
                    embedding_model=self.config.context_embedding_model
                    if self.config.context_semantic_search else None,
                )
            if self.config.version == 'v1' and not self.complete(role, rounds):
                raise ValueError("history graph is incomplete; preserving original history")
            if self.config.version in {"v3","v4"}:
                selector = ContextGraphV3Retriever(
                    self.v3_store, self.bind(agent, env, budget), self.config, self.metrics
                )
                selected = await selector.select(
                    role, mandatory, original, round_id,
                    query_context=query_context, render_prompt=render_prompt,
                )
                self.last_selections[role] = dict(selector.last_session)
                return selected
            if self.config.version == 'v2':
                await self.retry_missing(agent, env, budget)
                coverage = self.coverage(rounds,current_round_id=round_id)
                state = self.store.snapshot()
                primary = 'audit_context' if role == 'manager' else 'execution_context'
                if coverage['missing_rounds'] and not any(n['node_type'] == primary and n['metadata']['validity'] not in {'superseded','invalid'} and n['metadata']['reliability']!='invalid' and int(n['source']['round_id'].split('_')[1])<int(round_id.split('_')[1]) for n in state['nodes'].values()):
                    raise ValueError('no available primary historical source; use exact original prompt')
                if self.config.active_retrieval_strategy == 'active':
                    selector = ActiveGraphRetriever(self.store, self.bind(agent, env, budget), self.config, self.metrics)
                    selected = await selector.select(role, mandatory, original, round_id, query_context=query_context,
                        coverage=coverage, render_prompt=render_prompt)
                    self.last_selections[role] = selector.last_session
                    return selected
            selected=await RoleAwareContextSelector(self.store, self.bind(agent, env, budget), self.config, self.metrics).select(role, mandatory, original, round_id, query_context=query_context)
            record=next((r for r in reversed(self.metrics.records) if r['kind']=='history' and r['role']==role),{})
            ids=[v['node_id'] for v in record.get('selected_nodes',[])]
            self.last_selections[role]={'role':role,'round_id':round_id,'selected_node_ids':ids,'injected_node_ids':ids,
                **self.coverage(rounds)}
            return selected
        except Exception as exc:
            if self.config.version in {"v3","v4"} and history_expected:
                if isinstance(exc, GraphConstructionError):
                    self.metrics.add(
                        "context_graph_construction_error", role=role, round_id=round_id,
                        error_type=type(exc).__name__, error=str(exc),
                    )
                    raise
                if isinstance(exc, GraphRetrievalError):
                    raise
                self.metrics.add(
                    "context_graph_retrieval_error", role=role, round_id=round_id,
                    error_type=type(exc).__name__, error=str(exc),
                    stop_reason="graph_construction_or_retrieval_failure",
                )
                raise GraphRetrievalError(
                    f"{role} graph retrieval failed for {round_id}; execution stopped because "
                    "historical trajectories exist but graph context could not be retrieved"
                ) from exc
            logger.warning("historical context retrieval failed: %s", exc)
            fallback = self.config.retrieval_failure
            try:
                self.metrics.add("retrieval_failure", role=role, round_id=round_id, error=str(exc),
                    fallback=fallback, original_history_tokens=estimate_tokens(original),
                    injected_history_tokens=0 if fallback == "mandatory_only" else estimate_tokens(original))
            except Exception:
                logger.warning("could not persist retrieval failure metric", exc_info=True)
            # None tells the role prompt builder to retain its exact baseline
            # prompt, including its original history. Empty history is opt-in.
            return None if fallback == "original_history" else ""

    def role_enabled(self, role):
        return self.config.enabled and getattr(self.config, role, False) and (self.config.version in {'v3','v4'} or self.config.retrieval and (self.config.version == 'v1' or self.config.active_retrieval))

    def coverage(self, rounds, *, current_round_id=None):
        state = self.store.snapshot()
        processed, missing = [], []
        for record in rounds:
            for role, field in [('executor', 'executor_output'), ('auditor', 'auditor_report')]:
                text = getattr(record, field, '')
                if not text:
                    continue
                round_id = f'round_{record.round_index:03d}'
                key = f'{role}:{round_id}:{digest(text)}'
                (processed if key in state['processed'] else missing).append({'role':role, 'round_id':round_id})
        for source in state['sources'].values():
            if current_round_id and int(source['round_id'].split('_')[1]) >= int(current_round_id.split('_')[1]):
                continue
            item={'role':source['role'],'round_id':source['round_id']}
            if item not in processed and item not in missing:
                (processed if source['status']=='processed' else missing).append(item)
        return {'graph_version':state['revision'], 'source_rounds': sorted({n['source']['round_id'] for n in state['nodes'].values() if n['node_type'] != 'semantic_anchor'}),
                'processed_rounds':processed, 'missing_rounds':missing,
                'failed_sources': {k:v for k,v in state['sources'].items() if v['status'] == 'unavailable'},
                'partial_sources':{k:v for k,v in state['sources'].items() if v['status']=='partial'}}

    @graph_work('maintenance')
    async def retry_missing(self, agent, env, budget):
        if self.config.version != 'v2' or not self.config.construction or not self.config.maintenance:
            return
        for key, source in self.store.snapshot()['sources'].items():
            if source['status'] != 'unavailable' or source['attempts'] >= self.config.max_source_retries:
                continue
            try:
                await ExperienceGraphMaintainer(self.store, self.bind(agent, env, budget), self.config, self.metrics).ingest(
                    source['role'], source['round_id'], source['raw_file'], completion_key=key, trusted_audit=source['trusted_audit'],
                    trace_file=f"raw/{source['round_id']}/{source['role']}_tool_trace.jsonl",visible_report_lines=source.get('visible_report_lines'))
            except Exception as exc:
                self.store.commit([], [], source_updates={key:{**source,'attempts':source['attempts']+1,'error':str(exc)}})

    @graph_bookkeeping
    def record_assembly(self, role, round_id, prompt, original, *, executor_report_chars=None):
        try:
            self.metrics.add('prompt_equivalence', role=role, round_id=round_id, prompt_hash=digest(prompt),
                original_prompt_hash=digest(original), exact_original_prompt=prompt == original,
                auditor_executor_report_chars=executor_report_chars)
        except Exception:
            logger.warning('optional prompt telemetry failed; assembled role prompt retained',exc_info=True)
        session=self.last_selections.get(role,{})
        self._assembled_prompts[role]={'prompt_hash':digest(prompt),'ids':session.get('injected_node_ids',[]) if session.get('round_id')==round_id else []}
        if self.config.utility_auditor and self.last_selections.get(role,{}).get('round_id')==round_id and self.last_selections[role].get('injected_node_ids'):
            self._utility_prompts[(role, round_id)] = {'prompt':prompt, 'session':dict(self.last_selections[role])}

    @graph_work('utility')
    async def audit_utilities(self, agent, env, budget, *, final_reward=None):
        if not self.config.enabled or not self.config.utility_auditor:
            return
        from .utility_auditor import ContextUtilityAuditor
        for (role, round_id), record in self._utility_prompts.items():
            if not record.get('usage_confirmed'):
                continue
            try:
                raw_dir = self.store.root/'raw'/round_id
                def load(name):
                    path=raw_dir/name
                    from .storage import read_text
                    return read_text(path) if path.exists() else ''
                audit=load('auditor_report.md')
                if not audit and final_reward is None:
                    continue
                await ContextUtilityAuditor(self.store, self.bind(agent,env,budget), self.metrics).audit(
                    session=record['session'], prompt=record['prompt'],
                    role_outputs=load('manager_output.md')+'\n'+load('executor_output.md'),
                    tool_traces='[Executor tool trace]\n'+load('executor_tool_trace.jsonl')+'\n[Auditor tool trace]\n'+load('auditor_tool_trace.jsonl'),
                    audit_report=audit, final_reward=final_reward)
            except Exception as exc:
                logger.warning('context utility audit failed; role flow and reward unchanged: %s',exc)
                self.metrics.add('utility_failure', role=role, round_id=round_id, error=str(exc))

    @graph_work('retrieval')
    async def manager_prompt(self, *, original_prompt, rounds, round_id, agent, env, budget, builder_args, operator_suffix=""):
        if not self.role_enabled("manager"):
            return original_prompt
        gate = ContextAssembler.latest_gate(rounds, builder_args["language"])
        mandatory = build_role_manager_prompt(**builder_args, historical_context="", latest_audit_gate=gate) + operator_suffix
        original_history = format_verified_intermediate_context(rounds, max_chars=builder_args["max_history_chars"], language=builder_args["language"])
        query_context = json.dumps({key: builder_args[key] for key in ("task", "task_state", "task_contract")}, ensure_ascii=False) + "\n" + gate + operator_suffix
        renderer = lambda history: build_role_manager_prompt(**builder_args, historical_context=history, latest_audit_gate=gate) + operator_suffix
        selected = await self.choose("manager", mandatory, original_history, round_id, rounds, agent, env, budget, query_context=query_context, render_prompt=renderer)
        if selected is None:
            self.record_assembly('manager', round_id, original_prompt, original_prompt)
            return original_prompt
        prompt = renderer(selected)
        self.record_assembly('manager', round_id, prompt, original_prompt)
        return prompt

    @graph_work('retrieval')
    async def auditor_prompt(self, *, original_prompt, mandatory, original_history, rounds, round_id, agent, env, budget, query_context=None, executor_report_chars=None):
        if not self.role_enabled("auditor"):
            return original_prompt
        renderer = lambda history: mandatory + ('\n\n' + history if history else '')
        selected = await self.choose("auditor", mandatory, original_history, round_id, rounds, agent, env, budget, query_context=query_context, render_prompt=renderer)
        if selected is None:
            self.record_assembly('auditor', round_id, original_prompt, original_prompt, executor_report_chars=executor_report_chars)
            return original_prompt
        prompt = renderer(selected)
        self.record_assembly('auditor', round_id, prompt, original_prompt, executor_report_chars=executor_report_chars)
        return prompt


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
