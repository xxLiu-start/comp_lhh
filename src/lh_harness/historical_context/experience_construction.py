"""LLM-proposed V2 graph transactions with line/hash-validated fact bindings."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone

from .evidence_validator import EXPERIENCE_FIELDS
from .maintenance import GraphMaintainer, relevance, terms
from .prompts_v2 import CONSTRUCTION
from .schema import ContextNode, ContextEdge, NODE_TYPES, RELATIONS
from .storage import digest, estimate_tokens, read_text, scoped_path


def now():
    return datetime.now(timezone.utc).isoformat()


class ExperienceGraphMaintainer:
    def __init__(self, store, llm, config, metrics):
        self.store, self.llm, self.config, self.metrics = store, llm, config, metrics

    async def ingest(self, role, round_id, raw_file, *, completion_key='', trusted_audit=False, trace_file=None, visible_report_lines=None):
        raw = read_text(scoped_path(self.store.root, raw_file))
        state = self.store.snapshot()
        key = completion_key or f'{role}:{round_id}:{digest(raw)}'
        processed_key=key if visible_report_lines is None else key+':view:'+':'.join(map(str,visible_report_lines))
        if processed_key in state['processed']:
            return
        ranked = sorted(state['nodes'].values(), key=lambda n: (-relevance(terms(raw), n), n['node_id']))
        related = [n for n in ranked if n['node_type'] != 'semantic_anchor' and relevance(terms(raw), n)][:self.config.max_candidates]
        anchors = [n for n in ranked if n['node_type'] == 'semantic_anchor'][:self.config.max_anchors]
        related_ids={n['node_id'] for n in related}
        sources = {raw_file: raw}
        if trace_file:
            sources[trace_file] = read_text(scoped_path(self.store.root, trace_file))
        report_lines=[{'line':i,'text':line} for i,line in enumerate(raw.splitlines(),1)]
        if visible_report_lines is not None:
            start,end=visible_report_lines
            if not 1 <= start <= end <= len(report_lines):
                raise ValueError('invalid explicit report view')
            report_lines=report_lines[start-1:end]
        payload = {'instructions': CONSTRUCTION,
            'role': role, 'round_id': round_id, 'node_schemas': {k: {f: t.__name__ for f, t in v.items()} for k, v in EXPERIENCE_FIELDS.items()},
            'output_token_limit': self.config.graph_max_output_tokens,
            'reliability_values':['claimed','verified','disputed','invalid','unknown'],
            'relation_types': sorted(RELATIONS - {'about'}),
            'report_lines': report_lines,
            'raw_file': raw_file,
            'tool_evidence': [{'raw_file': p, 'line': i, 'text': line} for p, text in sources.items() if p != raw_file for i, line in list(enumerate(text.splitlines(), 1))[-512:]],
            'related_nodes': related, 'existing_anchors': anchors,
            'related_relations':[e for e in state['edges'] if e['source'] in related_ids or e['target'] in related_ids][:self.config.max_candidates*2]}
        response = await self.llm('maintain_graph',payload)
        for attempt in range(self.config.max_operation_repairs+1):
            try:
                self.apply(state, response, role, round_id, raw_file, key, trusted_audit, sources,processed_key=processed_key,visible_report_lines=visible_report_lines)
                return
            except (ValueError,KeyError,TypeError) as exc:
                if processed_key in self.store.snapshot()['processed']:
                    raise
                fragments=response.get('fragments',[]) if isinstance(response,dict) else []
                self.metrics.add('construction_rejected', nodes_rejected=len(fragments) if isinstance(fragments,list) else 0,
                    nodes_rejected_unknown=not isinstance(fragments,list), relations_rejected=len(response.get('relations',[])) if isinstance(response,dict) and isinstance(response.get('relations',[]),list) else 0)
                if attempt>=self.config.max_operation_repairs:
                    raise
                response=await self.llm('repair_graph_operations',{**payload,'previous_operations':response,
                    'validation_error':str(exc),'repair_instructions':'Fix only schema/evidence problems. Every populated factual field (including task_description, objective, successful_procedure, applicability and limitations) needs an explicit fact_binding. Remove unsupported content rather than inventing evidence. Return a complete corrected operation object, not a patch.'})

    def apply(self, state, operations, role, round_id, raw_file, key, trusted_audit, sources, *, processed_key=None,visible_report_lines=None):
        if set(operations) - {'fragments', 'relations'} or not isinstance(operations.get('fragments'), list) or not isinstance(operations.get('relations', []), list):
            raise ValueError('invalid experience operations')
        known, records, edges, aliases = deepcopy(state['nodes']), [], [], {}
        counters = {p: max([int(k[1:]) for k in known if k.startswith(p)] or [0]) for p in NODE_TYPES.values()}
        def allocate(prefix):
            counters[prefix] += 1
            return f'{prefix}{counters[prefix]:03d}'
        def update(node_id, reason, **metadata):
            changed = deepcopy(known[node_id])
            before = changed['metadata']['reliability']
            changed['metadata'].update(metadata)
            if changed['metadata'].get('schema_version') == 2:
                changed['metadata'].update(updated_at=now(), modification_reason=reason)
                changed['metadata']['reliability_history'].append({'from': before, 'to': changed['metadata']['reliability'], 'reason': reason, 'at': now()})
            GraphMaintainer._update(records, state, known, changed)
        for fragment in operations['fragments']:
            local = fragment['key']
            if not isinstance(local, str) or not local or local in aliases or local in known:
                raise ValueError('duplicate experience key')
            kind = fragment['node_type']
            if kind not in EXPERIENCE_FIELDS:
                raise ValueError('unsupported experience type')
            node_id = allocate(NODE_TYPES[kind])
            refs = []
            for evidence in fragment.get('evidence', []):
                file = evidence.get('raw_file', raw_file)
                if file not in sources:
                    raise ValueError('evidence outside supplied report/trace')
                ref = self.store.archive.reference(file, node_id, evidence['start_line'], evidence['end_line'])
                actual = self.store.archive.resolve(ref)
                if evidence.get('quote') and evidence['quote'] not in actual:
                    raise ValueError('evidence quote mismatch')
                if evidence.get('content_hash') and evidence['content_hash'] != ref['content_hash']:
                    raise ValueError('evidence hash mismatch')
                refs.append(ref)
            if not refs:
                raise ValueError('experience has no evidence')
            # Exact duplicate evidence AND content is reusable; no semantic merge
            # decision is made by code. Different interpretations remain nodes.
            dup = next((n for n in known.values() if n['node_type'] == kind and n['content']['summary'] == fragment['summary'] and {(r['raw_file'],r['content_hash']) for r in n['raw_refs']} == {(r['raw_file'],r['content_hash']) for r in refs}), None)
            if dup:
                aliases[local] = dup['node_id']
                continue
            reliability = fragment.get('reliability', 'unknown')
            proof = fragment.get('independent_evidence') or fragment.get('experience',{}).get('independent_evidence', '')
            if role != 'auditor' or not trusted_audit:
                if reliability == 'verified':
                    reliability = 'claimed' if role == 'executor' else 'unknown'
                proof = ''
            stamp = now()
            details = {'experience': fragment['experience'], 'operational_insight': fragment.get('operational_insight', ''),
                       'fact_bindings': fragment.get('fact_bindings', []), 'independent_evidence': proof}
            node = ContextNode(node_id, kind, {'role': role, 'round_id': round_id, 'report_id': raw_file},
                {'title': fragment['title'], 'summary': fragment['summary'], 'search_description': fragment['search_description'], 'details': details},
                {'schema_version': 2, 'applicable_roles': ['manager', 'auditor'], 'task_tags': fragment.get('task_tags', []),
                 'reliability': reliability, 'validity': 'active', 'created_at': stamp, 'updated_at': stamp,
                 'modification_reason': 'LLM proposed evidenced experience', 'reliability_history': [{'from': None, 'to': reliability, 'reason': 'initial extraction', 'at': stamp}]},
                raw_refs=refs, token_estimate={'summary': estimate_tokens(fragment['summary']), 'details': estimate_tokens(str(details)), 'raw': sum(estimate_tokens(self.store.archive.resolve(r)) for r in refs)}).to_dict()
            for topic_value in fragment.get('anchors', []):
                topic = topic_value.get('title') if isinstance(topic_value, dict) else topic_value
                topic_aliases = topic_value.get('aliases', []) if isinstance(topic_value, dict) else []
                if not isinstance(topic, str) or not topic.strip() or not isinstance(topic_aliases, list) or not all(isinstance(v, str) for v in topic_aliases):
                    raise ValueError('invalid semantic anchor')
                anchor = next((n for n in known.values() if n['node_type'] == 'semantic_anchor' and topic.casefold() in [n['node_id'].casefold(), n['content']['title'].casefold(), *[a.casefold() for a in n['content'].get('aliases', [])]]), None)
                if anchor is None:
                    aid = allocate('T')
                    anchor = ContextNode(aid, 'semantic_anchor', {'role': role, 'round_id': round_id, 'report_id': raw_file},
                        {'title': topic, 'topic':topic, 'summary': topic, 'search_description': topic, 'aliases': topic_aliases, 'task_categories': fragment.get('task_tags', []), 'applicable_conditions': []},
                        {'schema_version':2, 'reliability': 'unknown', 'validity': 'active', 'applicable_roles': ['manager', 'auditor'],
                         'created_at':stamp,'updated_at':stamp,'modification_reason':'LLM assigned topic',
                         'reliability_history':[{'from':None,'to':'unknown','reason':'semantic index, not a verified fact','at':stamp}]},raw_refs=refs).to_dict()
                    known[aid] = anchor
                    records.append(anchor)
                node['anchors'].append(anchor['node_id'])
                edges.append(ContextEdge(node_id, anchor['node_id'], 'about', 'LLM assigned semantic anchor', refs).to_dict())
            records.append(node)
            known[node_id] = node
            aliases[local] = node_id
        for relation in operations.get('relations', []):
            source, target = (aliases.get(relation[k], relation[k]) for k in ('source', 'target'))
            quote = relation.get('evidence_quote', '')
            ref = next((r for n in records for r in n['raw_refs'] if quote and quote in self.store.archive.resolve(r)), None)
            if ref is None:
                raise ValueError('relation needs new archived evidence')
            edge = ContextEdge(source, target, relation['relation'], relation['reason'], [ref], relation.get('confidence', 0.5), relation.get('validity', 'active'))
            edge.validate(known)
            edges.append(edge.to_dict())
            if edge.validity != 'active':
                continue
            if edge.relation in {'verifies', 'revalidates', 'validated_by'}:
                proof_id, claim_id = (target, source) if edge.relation == 'validated_by' else (source, target)
                audit = known[proof_id]
                if role != 'auditor' or not trusted_audit or audit['source']['role'] != 'auditor' or audit['metadata']['reliability'] != 'verified' or not audit['content'].get('details', {}).get('independent_evidence'):
                    raise ValueError('independent verified audit required for reliability upgrade')
                update(claim_id, edge.reason, reliability='verified')
            elif edge.relation == 'supersedes':
                if known[target]['metadata']['reliability']=='verified' and (role!='auditor' or not trusted_audit):
                    raise ValueError('independent audited evidence required to supersede verified history')
                update(target, edge.reason, validity='superseded')
            elif edge.relation == 'contradicts':
                for node_id in (source, target):
                    update(node_id, edge.reason, reliability='disputed', validity='disputed')
        previous = state['sources'].get(key, {})
        source_state = {**previous, 'role': role, 'round_id': round_id, 'raw_file': raw_file, 'trusted_audit': trusted_audit,
                        'status': 'processed' if visible_report_lines is None else 'partial', 'visible_report_lines':visible_report_lines,
                        'attempts': previous.get('attempts', 0) + 1, 'error': None}
        self.store.commit(records, edges, processed=processed_key or key, expected_revision=state['revision'], source_updates={key: source_state},strict_edges=True)
        context = [n for n in records if n['node_type'] != 'semantic_anchor']
        old_edges={(e['source'],e['target'],e['relation']) for e in state['edges']}
        new_edges={(e['source'],e['target'],e['relation']) for e in edges}-old_edges
        self.metrics.add('construction', nodes_created=sum(n['node_id'] not in state['nodes'] for n in context), nodes_validated=len(context), nodes_rejected=0,
            relations_created=len(new_edges), relations_validated=len(edges), evidence_coverage=1.0 if context else None,
            node_reliability_distribution={k: sum(n['metadata']['reliability'] == k for n in context) for k in ['claimed', 'verified', 'disputed', 'unknown', 'invalid']})
