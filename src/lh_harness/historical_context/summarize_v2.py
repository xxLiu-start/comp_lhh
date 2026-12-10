"""Read-only cost/realization audit for an original or graph Harbor job.

Read raw CLI aggregates with the SAME counter for A–F; never rewrite rewards,
timeout status or historical result files. Incomplete usage remains unknown.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..types import EpisodeResult
from .metrics import provider_usage
from .storage import atomic_json


def summarize(job):
    job=Path(job)
    calls=[]
    for path in sorted(job.rglob('claude_stream.jsonl')):
        if 'episodes' not in path.parts:
            continue
        position=path.parts.index('episodes')
        role=path.parts[position+1]
        result=EpisodeResult(status='done',actions_log=path.read_text(errors='replace'))
        calls.append({'file':str(path.relative_to(job)),'role':role,'provider_usage':provider_usage(result),
                      'graph':role=='historical_context'})
    def totals(items):
        known=[c['provider_usage']['total_tokens'] for c in items if c['provider_usage'] is not None]
        return {'calls':len(items),'provider_tokens_known':sum(known),'unknown_usage_calls':len(items)-len(known),
                'provider_total_tokens':sum(known) if len(items)==len(known) else None}
    times=[];realized=[]
    for path in sorted(job.rglob('graph_time.json')):
        timing=json.loads(path.read_text());times.append({'file':str(path.relative_to(job)),**timing})
        root=timing.get('graph_root')
        if root and (Path(root)/'metrics.json').is_file():
            metrics=json.loads((Path(root)/'metrics.json').read_text())
            manifest=json.loads((Path(root)/'graph/manifest.json').read_text())
            sessions=[r for r in metrics['records'] if r['kind']=='active_retrieval']
            legacy=[r for r in metrics['records'] if r['kind']=='history']
            injected=sorted({node for s in sessions for node in s.get('injected_node_ids',[])}|{n['node_id'] for s in legacy for n in s.get('selected_nodes',[])})
            directory=path.parent
            prompts=[]
            for name in ['manager_input.txt','orchestrator_input.txt','auditor_input.txt','verifier_input.txt']:
                prompts.extend(p.read_text(errors='replace') for p in directory.rglob(name))
            confirmed=[node for node in injected if any('<selected_historical_context>' in p and node in p for p in prompts)]
            uses=[r for r in metrics['records'] if r['kind']=='role_context_use' and r.get('injection_status')=='submitted_to_role_backend']
            submitted=sorted({node for use in uses for node in use.get('injected_node_ids',[]) if node in confirmed})
            completed=sorted({node for use in uses if use.get('provider_completion_observed') for node in use.get('injected_node_ids',[]) if node in submitted})
            incomplete=any(s.get('missing_rounds') or s.get('failed_sources') or s.get('partial_sources') for s in sessions)
            realized.append({'graph_root':root,'nodes':manifest['nodes'],'relations':manifest['edges'],'active_sessions':len(sessions),
                'graph_tool_calls':sum(s.get('graph_tool_calls',0) for s in sessions),'reported_injected_ids':injected,'prompt_confirmed_injected_ids':confirmed,
                'submitted_to_role_backend_ids':submitted,'provider_completion_observed_ids':completed,'incomplete_sources':incomplete,
                'fallback_count':sum(r['kind']=='retrieval_failure' for r in metrics['records']),
                'maintenance_failure_count':sum(r['kind']=='maintenance_failure' for r in metrics['records']),
                'graph_history_realized':bool(manifest['nodes'] and confirmed),
                'full_graph_retrieval_realized':bool(manifest['nodes'] and sessions and completed) and not incomplete and not any(r['kind'] in {'maintenance_failure','retrieval_failure'} for r in metrics['records'])})
    trials=[]
    for path in sorted(job.glob('*/result.json')):
        data=json.loads(path.read_text())
        if 'agent_execution' not in data:
            continue
        trials.append({'trial':path.parent.name,'exception_info':data.get('exception_info'),
            'original_verifier_rewards':(data.get('verifier_result') or {}).get('rewards'),
            'original_agent_execution':data.get('agent_execution')})
    return {'job':str(job.resolve()),'read_only':True,'reward_and_timeout_records_modified':False,
        'token_scope':'CLI modelUsage aggregate when present, otherwise native adapter/result usage; unknown calls stay unknown',
        'total':totals(calls),'graph':totals([c for c in calls if c['graph']]),'agent':totals([c for c in calls if not c['graph']]),
        'calls':calls,'graph_times':times,'graph_realization':realized,'trials':trials}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job',type=Path)
    parser.add_argument('--output',type=Path,required=True,help='Separate new summary file; original results are read-only')
    args=parser.parse_args()
    if args.output.exists():
        parser.error('summary output already exists; choose a new file')
    report=summarize(args.job);atomic_json(args.output,report)
    print(json.dumps({k:report[k] for k in ['total','graph','agent']},ensure_ascii=False))


if __name__=='__main__':main()
