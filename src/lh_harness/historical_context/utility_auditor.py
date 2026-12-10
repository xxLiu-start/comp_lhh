"""Optional, trajectory-grounded utility observations; never a reward override."""
from __future__ import annotations

from copy import deepcopy
import json

from .experience_construction import now
from .prompts_v2 import UTILITY
from .storage import digest, read_text


class ContextUtilityAuditor:
    def __init__(self, store, llm, metrics):
        self.store, self.llm, self.metrics = store, llm, metrics

    async def audit(self, *, session, prompt, role_outputs, tool_traces, audit_report, final_reward=None):
        injected = session.get('injected_node_ids', [])
        if not injected:
            return []
        state = self.store.snapshot()
        sources = {'role_prompt': prompt, 'subsequent_role_outputs': role_outputs,
                   'tool_trace': tool_traces, 'subsequent_audit': audit_report}
        for key in injected:
            node = state['nodes'][key]
            sources['node_evidence_' + key] = '\n'.join(self.store.archive.resolve(ref) for ref in node['raw_refs'])
        event_id = digest(json.dumps({'session': session, 'sources': sources, 'final_reward': final_reward}, sort_keys=True, ensure_ascii=False))
        ledger_path = self.store.root/'utility'/f'{event_id}.json'
        if ledger_path.exists():
            return json.loads(read_text(ledger_path))['assessments']
        response = await self.llm('audit_context_utility', {'instructions': UTILITY, 'selected_node_ids': session.get('selected_node_ids', injected),
            'injected_node_ids': injected, 'final_reward': final_reward,
            'sources': {name: [{'line':i,'text':line} for i,line in enumerate(text.splitlines(),1)] for name,text in sources.items()}})
        assessments = response.get('assessments')
        if not isinstance(assessments, list) or {a.get('node_id') for a in assessments} != set(injected) or len(assessments) != len(injected):
            raise ValueError('utility assessments must cover exactly the injected nodes')
        for item in assessments:
            if item.get('classification') not in {'Helpful','Harmful','Redundant','Unused'} or type(item.get('confidence')) not in (int,float) or not 0 <= item['confidence'] <= 1 or not item.get('reason'):
                raise ValueError('invalid utility assessment')
            citations = item.get('evidence')
            if not isinstance(citations, list) or (not citations and item['classification'] != 'Unused'):
                raise ValueError('utility attribution needs trajectory evidence')
            for ref in citations:
                if ref.get('source') not in sources:
                    raise ValueError('unknown utility evidence source')
                lines = sources[ref['source']].splitlines(keepends=True)
                a,b = ref.get('start_line'),ref.get('end_line')
                if type(a) is not int or type(b) is not int or not 1 <= a <= b <= len(lines) or not ref.get('quote') or ref['quote'] not in ''.join(lines[a-1:b]):
                    raise ValueError('utility evidence quote/lines mismatch')
                ref['content_hash'] = digest(''.join(lines[a-1:b]))
        records=[]
        usage_id=digest(json.dumps({'role':session.get('role'),'round_id':session.get('round_id'),'prompt_hash':digest(prompt),'injected':injected},sort_keys=True))
        for item in assessments:
            node=deepcopy(state['nodes'][item['node_id']])
            utility=node['metadata'].setdefault('utility', {'observations':[],'counts':{k:0 for k in ['Helpful','Harmful','Redundant','Unused']}})
            # The graph transaction is the canonical deduplication point.
            if any(e['event_id'] == event_id for e in utility['observations']):
                continue
            # Full attribution quotes and hidden reward stay in the private
            # utility ledger, never in retrievable node metadata. Prompt/state/
            # contract quotations must not become graph experience content.
            utility['observations'].append({'event_id':event_id, 'usage_id':usage_id, 'at':now(),
                'classification':item['classification'],'confidence':item['confidence']})
            # A provisional audit and its later reward-informed revision are
            # evidence updates for ONE use, not two independent successes.
            latest={entry.get('usage_id',entry['event_id']):entry for entry in utility['observations']}
            utility['counts']={label:sum(v['classification']==label for v in latest.values()) for label in ['Helpful','Harmful','Redundant','Unused']}
            counts=utility['counts']; total=sum(counts.values())
            utility['retrieval_prior']=(counts['Helpful']-counts['Harmful']-.2*counts['Redundant'])/total
            utility['risk_observed']=counts['Harmful']>0
            node['metadata']['updated_at']=now(); node['metadata']['modification_reason']='accumulated context utility observation; truth status unchanged'
            node['version'] += 1
            records.append(node)
        self.store.commit(records, [], expected_revision=state['revision'])
        from .storage import atomic_json
        atomic_json(ledger_path, {'event_id':event_id,'session':session,'assessments':assessments,'final_reward':final_reward,
                                 'source_hashes':{k:digest(v) for k,v in sources.items()}})
        self.metrics.add('utility', helpful_nodes=[a['node_id'] for a in assessments if a['classification']=='Helpful'],
            harmful_nodes=[a['node_id'] for a in assessments if a['classification']=='Harmful'],
            redundant_nodes=[a['node_id'] for a in assessments if a['classification']=='Redundant'],
            unused_nodes=[a['node_id'] for a in assessments if a['classification']=='Unused'],
            utility_confidence=sum(a['confidence'] for a in assessments)/len(assessments),
            useful_context_tokens=sum(session.get('injected_node_tokens',{}).get(a['node_id'],0) for a in assessments if a['classification']=='Helpful'),
            redundant_context_tokens=sum(session.get('injected_node_tokens',{}).get(a['node_id'],0) for a in assessments if a['classification']=='Redundant'),
            final_reward_available=final_reward is not None, event_id=event_id)
        return assessments
