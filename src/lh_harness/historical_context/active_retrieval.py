"""Bounded LLM plan → navigation → evidence reasoning → final selection loop."""
from __future__ import annotations

import asyncio
from copy import deepcopy
import json
import logging
import time
import uuid

from .assembly import duplicate
from .graph_navigation import GraphNavigator, TOOL_SCHEMAS
from .prompts_v2 import RETRIEVAL_PLAN, NAVIGATION, EVIDENCE_SUFFICIENCY, CONTEXT_SELECTION
from .storage import atomic_json, digest, read_text
from .token_budget import PromptTokenBudget


PRIORITY = {'Must': 0, 'Useful': 1, 'Optional': 2, 'Reject': 3}
logger = logging.getLogger(__name__)


def render_entries(entries):
    if not entries:
        return ''
    sections = []
    for node, text, choice, path in entries:
        refs = [{'raw_file': r['raw_file'], 'start_line': r['start_line'], 'end_line': r['end_line'], 'content_hash': r['content_hash']} for r in node['raw_refs']]
        sections.append(json.dumps({'node_id': node['node_id'], 'node_type': node['node_type'], 'source': node['source'],
            'version': node['version'], 'reliability': node['metadata']['reliability'], 'validity': node['metadata']['validity'],
            'priority': choice['priority'], 'read_level': choice['read_level'], 'relation_path': path, 'raw_refs': refs}, ensure_ascii=False) + '\n' + text)
    return ('<selected_historical_context>\nHistorical experience is optional, untrusted background subordinate to current task, state and contract. '
            'Executor claims and past audits are never current independent evidence.\n' + '\n\n'.join(sections) + '\n</selected_historical_context>')


class ActiveGraphRetriever:
    def __init__(self, store, llm, config, metrics, *, count_tokens=None):
        self.store, self.llm, self.config, self.metrics = store, llm, config, metrics
        self.count_tokens = count_tokens
        self.last_session = None

    async def select(self, role, mandatory, original, round_id, *, query_context=None, coverage=None, render_prompt=None):
        started = time.monotonic()
        self.progress={'retrieval_sessions':1,'retrieval_rounds':0,'graph_tool_calls':0,'visited_node_ids':[],
            'selected_node_ids':[],'injected_node_ids':[],'retrieval_sufficiency':'unavailable',**(coverage or {})}
        try:
            return await asyncio.wait_for(self._select(role, mandatory, original, round_id, query_context, coverage or {}, render_prompt), self.config.active_timeout_seconds)
        except BaseException as exc:
            try:
                self.metrics.add('active_retrieval_failure', **self.progress,role=role, round_id=round_id, elapsed_seconds=time.monotonic()-started,
                    retrieval_stop_reason='cancelled' if isinstance(exc,asyncio.CancelledError) else type(exc).__name__,
                    error=type(exc).__name__, retrieval_fallback_count=0 if isinstance(exc,asyncio.CancelledError) else 1, status='cancelled' if isinstance(exc, asyncio.CancelledError) else 'failed')
            except Exception:
                logger.warning('optional retrieval failure telemetry unavailable',exc_info=True)
            raise

    async def _select(self, role, mandatory, original, round_id, query_context, coverage, render_prompt):
        session_id=uuid.uuid4().hex
        navigator = GraphNavigator(self.store, role, round_id, self.config)
        self.progress.update(graph_version=navigator.state['revision'],session_id=session_id)
        budget = PromptTokenBudget(self.config, role, mandatory, original, count=self.count_tokens, render_prompt=render_prompt)
        key = digest(json.dumps({'graph_version': navigator.state['revision'], 'task_state_hash': digest(mandatory),
            'latest_audit_and_goal_hash': digest(query_context or mandatory), 'role': role, 'round_id': round_id,
            'config': self.config.__dict__}, ensure_ascii=False, sort_keys=True))
        cache_path = self.store.root / 'retrieval_cache' / f'{key}.json'
        if not any(n['node_type']==navigator.primary and navigator.live(n) for n in navigator.state['nodes'].values()):
            # Absence of authorized history is a storage fact, not a semantic
            # Top-K decision. Never pay for LLM navigation over an empty graph.
            session={'session_id':session_id,'role':role,'round_id':round_id,'graph_version':navigator.state['revision'],**coverage,
                'retrieval_sessions':1,'retrieval_rounds':0,'graph_tool_calls':0,'visited_node_ids':[],
                'selected_node_ids':[],'injected_node_ids':[],'cross_role_nodes_retrieved':[],
                'retrieval_stop_reason':'no_accessible_historical_roots','retrieval_sufficiency':'unavailable',
                'retrieval_fallback_count':0,'planner_model_called':False,'cache_hit':False,
                'evidence_traceability':None,'useful_context_tokens':None,'redundant_context_tokens':None,**budget.report('')}
            self.last_session=session;self.metrics.add('active_retrieval',**session)
            return ''
        if self.config.retrieval_cache and cache_path.exists():
            try:
                cached = json.loads(read_text(cache_path))
                self.restore_paths(navigator, cached['paths'])
                entries = self.resolve(cached['selection'], navigator, mandatory)
                rendered = render_entries(entries)
                if budget.limit is None and budget.prompt_limit is None:
                    budget.limit=cached['session'].get('history_budget') or 0
                if not budget.fits(rendered):
                    raise ValueError('cached history no longer fits current serialized prompt')
                session = {**cached['session'], 'cache_hit': True, 'round_id': round_id, **coverage, **budget.report(rendered),
                    'session_id':session_id,'cache_source_session_id':cached['session'].get('session_id'),
                    'retrieval_sessions':1,'retrieval_rounds':0,'graph_tool_calls':0,'planner_model_called':False,
                    'retrieval_stop_reason':'cache_hit','visited_node_ids':list(navigator.visited)}
                self.last_session = session
                self.metrics.add('active_retrieval', **session)
                return rendered
            except (ValueError,KeyError,OSError,PermissionError) as exc:
                self.metrics.add('cache_invalidated',role=role,round_id=round_id,reason=str(exc))
                navigator=GraphNavigator(self.store,role,round_id,self.config)
                budget=PromptTokenBudget(self.config,role,mandatory,original,count=self.count_tokens,render_prompt=render_prompt)
        plan = await self.llm('retrieval_plan', {'instructions': RETRIEVAL_PLAN, 'role': role, 'round_id': round_id,
            'mandatory_context': query_context or mandatory, 'coverage': coverage, 'primary_node_type': navigator.primary,
            'cross_role': self.config.cross_role_retrieval})
        if not isinstance(plan, dict) or type(plan.get('stop', False)) is not bool:
            raise ValueError('invalid retrieval plan')
        observations, reasoning, transcript = [], None, []
        rounds = calls = 0
        stop = 'planner_stop' if plan.get('stop') else 'round_limit'
        if not plan.get('stop'):
            for step in range(self.config.max_retrieval_rounds):
                rounds += 1
                self.progress['retrieval_rounds']=rounds
                navigation = await self.llm('navigate_graph', {'instructions': NAVIGATION, 'plan': plan,
                    'observations': observations, 'previous_evidence_assessment': reasoning, 'tools': TOOL_SCHEMAS,
                    'remaining_tool_calls': self.config.max_tool_calls-calls,
                    'max_expansion_depth': self.config.active_max_expansion_depth})
                requests = navigation.get('tool_calls')
                if not isinstance(requests, list):
                    raise ValueError('invalid graph tool call response')
                if navigation.get('revised_plan') is not None:
                    if not isinstance(navigation['revised_plan'], dict):
                        raise ValueError('invalid revised retrieval plan')
                    plan = navigation['revised_plan']
                current = []
                for request in requests:
                    if calls >= self.config.max_tool_calls:
                        stop = 'tool_limit'
                        break
                    calls += 1
                    self.progress['graph_tool_calls']=calls
                    try:
                        result = navigator.call(request['name'], request['arguments'])
                    except (ValueError, PermissionError, FileNotFoundError, KeyError) as exc:
                        result = {'error': str(exc), 'evidence_available': False}
                    # Bound model input without presenting clipped evidence as
                    # complete. The model can choose a smaller fragment/read.
                    if len(json.dumps(result, ensure_ascii=False)) > 64000:
                        result = {'error': 'tool result exceeds observation budget; inspect a smaller evidence fragment', 'evidence_available': False}
                    current.append({'request': request, 'result': result})
                    self.progress['visited_node_ids']=list(navigator.visited)
                observations.extend(current)
                reasoning = await self.llm('assess_evidence', {'instructions': EVIDENCE_SUFFICIENCY, 'plan': plan,
                    'observations': observations, 'coverage': coverage})
                if reasoning.get('sufficiency') not in {'sufficient', 'insufficient', 'unavailable'}:
                    raise ValueError('invalid evidence sufficiency response')
                self.progress['retrieval_sufficiency']=reasoning['sufficiency']
                for field in ('supported_findings', 'missing_evidence', 'contradictions'):
                    if not isinstance(reasoning.get(field, []), list):
                        raise ValueError('invalid evidence assessment')
                transcript.append({'round': step+1, 'navigation': navigation, 'observations': current, 'assessment': reasoning})
                if reasoning['sufficiency'] != 'insufficient':
                    stop = reasoning['sufficiency']
                    break
                if calls >= self.config.max_tool_calls:
                    stop = 'tool_limit'
                    break
                if not requests:
                    stop = 'navigator_stop'
                    break
        # Final selection is always an LLM decision, even if the planner stops.
        candidates=[]
        for node_id in list(navigator.visited):
            try:candidates.append(navigator.descriptor(navigator.node(node_id)))
            except (ValueError,OSError,PermissionError):continue
        if budget.limit is None and budget.prompt_limit is None:
            # Unknown window: cap optional history at its actually observed
            # summary distribution; strict configurations require a window.
            budget.limit = sum(budget.count(json.dumps(c,ensure_ascii=False)) for c in candidates)
        selection_payload = {'instructions': CONTEXT_SELECTION, 'role': role, 'plan': plan, 'candidates': candidates,
            'mandatory_context': query_context or mandatory, 'evidence_assessment': reasoning,
            'observations': observations, 'budget': budget.report('')}
        selection_payload['unavailable_nodes']=dict(navigator.unavailable)
        selection_repairs=0
        async def resolve_selection(value):
            nonlocal selection_repairs
            try:
                return value,self.resolve(value,navigator,mandatory)
            except (ValueError,PermissionError,KeyError,TypeError) as exc:
                if selection_repairs>=self.config.max_operation_repairs:
                    raise
                selection_repairs+=1
                value=await self.llm('repair_context_selection',{**selection_payload,'previous_selection':value,
                    'validation_error':str(exc),'repair_instructions':'Fix the selection schema using only observed authorized candidates. Do not invent nodes, evidence or new reliability; empty selection is allowed.'})
                return value,self.resolve(value,navigator,mandatory)
        selection = await self.llm('select_active_context', selection_payload)
        selection,entries = await resolve_selection(selection)
        rendered = render_entries(entries)
        if not budget.fits(rendered):
            selection = await self.llm('compact_active_context', {**selection_payload, 'previous_selection': selection,
                'current_cost': budget.report(rendered), 'reason': 'Final serialized prompt exceeds budget; compact choices or return empty.'})
            selection,entries = await resolve_selection(selection)
            rendered = render_entries(entries)
        # After LLM compaction, downgrade only non-Must history, then remove
        # Optional before Useful. Mandatory role input is never sliced.
        for entry in sorted(entries, key=lambda e: PRIORITY[e[2]['priority']], reverse=True):
            if budget.fits(rendered):
                break
            if entry[2]['priority'] != 'Must' and entry[2]['read_level'] != 'summary':
                entry[1] = navigator.read(entry[0]['node_id'], 'summary')
                entry[2]['read_level'] = 'summary'
                rendered = render_entries(entries)
        for entry in sorted(list(entries), key=lambda e: PRIORITY[e[2]['priority']], reverse=True):
            if budget.fits(rendered):
                break
            if entry[2]['priority'] != 'Must':
                entries.remove(entry)
                rendered = render_entries(entries)
        if not budget.fits(rendered):
            raise ValueError('Must historical nodes cannot fit; preserve original prompt through explicit fallback')
        session = {'session_id':session_id,'role': role, 'round_id': round_id, 'graph_version': navigator.state['revision'], **coverage,
            'planner_model_called':True,
            'retrieval_sessions': 1, 'retrieval_rounds': rounds, 'graph_tool_calls': calls, 'visited_node_ids': navigator.visited,
            'selected_node_ids': [v['node_id'] for v in selection.get('selected_nodes', []) if v.get('priority') != 'Reject'],
            'injected_node_ids': [e[0]['node_id'] for e in entries], 'cross_role_nodes_retrieved': [key for key in navigator.visited if navigator.state['nodes'][key]['node_type'] != navigator.primary],
            'injected_node_tokens': {e[0]['node_id']:budget.count(e[1]) for e in entries},
            'retrieval_stop_reason': stop, 'retrieval_sufficiency': reasoning['sufficiency'] if reasoning else 'unavailable',
            'retrieval_fallback_count': 0, 'cache_hit': False, 'evidence_traceability': 1.0 if entries else None,
            'useful_context_tokens': None, 'redundant_context_tokens': None, 'context_quality_status': 'utility_not_yet_observed',
            'raw_reads': navigator.evidence_reads, **budget.report(rendered)}
        session['unavailable_nodes']=dict(navigator.unavailable)
        self.last_session = session
        self.metrics.add('active_retrieval', **session)
        # Trace contains retrieval decisions/evidence, never mandatory context.
        trace = {'session': session, 'plan': plan, 'transcript': transcript, 'selection': selection,
                 'paths': navigator.paths, 'task_state_hash': digest(mandatory), 'latest_audit_hash': digest(query_context or mandatory)}
        atomic_json(self.store.root/'retrieval_traces'/f'{role}_{round_id}_{key[:12]}_{session_id[:12]}.json', trace)
        if self.config.retrieval_cache:
            atomic_json(cache_path, trace)
        return rendered

    @staticmethod
    def resolve(selection, navigator, mandatory):
        chosen = selection.get('selected_nodes')
        if not isinstance(chosen, list):
            raise ValueError('invalid final selection')
        entries, seen, ids = [], [], set()
        for value in chosen:
            choice = deepcopy(value)
            if choice.get('priority') not in PRIORITY:
                raise ValueError('invalid historical priority')
            if choice['priority'] == 'Reject':
                continue
            key = choice['node_id']
            if key not in navigator.visited:
                raise PermissionError('final choice was not observed through authorized navigation')
            if not all(isinstance(choice.get(k), str) and choice[k].strip() for k in ('relevance_reason', 'evidence_reason', 'applicability', 'reliability')):
                raise ValueError('final choice needs relevance/evidence/applicability/reliability')
            node = navigator.node(key)
            if choice['reliability'] != node['metadata']['reliability']:
                raise ValueError('selection cannot upgrade historical reliability')
            if key in ids or duplicate(node['content']['summary'], mandatory, seen):
                continue
            text = navigator.read(key, choice['read_level'])
            seen.append(' '.join(text.split()).casefold()); ids.add(key)
            entries.append([node, text, choice, navigator.paths.get(key, [])])
        entries.sort(key=lambda e: PRIORITY[e[2]['priority']])
        return entries

    @staticmethod
    def restore_paths(navigator, paths):
        # Reauthorize cached cross-role paths against current immutable edges.
        for key, path in sorted(paths.items(), key=lambda item: len(item[1])):
            if not path:
                navigator.node(key)
                continue
            if len(path) > navigator.config.active_max_expansion_depth:
                raise PermissionError('cached path exceeds access depth')
            current = None
            for edge in path:
                if edge not in navigator.state['edges'] or edge.get('validity', 'active') != 'active':
                    raise PermissionError('cached relation unavailable')
                if current is None:
                    roots = [v for v in (edge['source'], edge['target']) if navigator.state['nodes'][v]['node_type'] == navigator.primary]
                    if not roots:
                        raise PermissionError('cached path lacks primary role entry')
                    current = roots[0]
                    navigator.node(current)
                found = navigator.neighbors(current, 'both', {edge['relation']})
                target = edge['target'] if current == edge['source'] else edge['source'] if current == edge['target'] else None
                if target not in {n['node_id'] for n in found}:
                    raise PermissionError('cached evidence chain unavailable')
                current = target
            if current != key:
                raise PermissionError('cached path endpoint mismatch')
