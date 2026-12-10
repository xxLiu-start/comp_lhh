"""Explicit real-model smoke on archived reports, isolated from benchmark runs.

Uses the existing Claude adapter, native Messages proxy, model and sampling
configuration. It neither executes task tools nor computes benchmark rewards.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import shlex
import sys
import threading
import uuid
from urllib.request import build_opener, ProxyHandler

from ..adapters.claude_code import ClaudeCodeAdapter
from ..environment.local import LocalEnvironment
from ..types import EpisodeBudget, EpisodeResult
from .backend import AdapterJSONBackend
from .config import HistoricalContextConfig
from .context_manager import HistoricalContextGraph
from .legacy_runtime import ROOT, load_baseline
from .storage import atomic_json, digest
from .storage import FileStore
from .metrics import Metrics


async def run(args):
    baseline,helpers=load_baseline()
    source=baseline/'evaluation/original_harness_a_evolve_tb20_qwen27b.local.yaml'
    dataset=baseline/'eval/TB-harness/datasets/a-evolve-tb20-harbor'
    original=helpers.resolved_config(source,dataset)['agents'][0]
    model=original['model_name']; sampling=original['kwargs']
    request=build_opener(ProxyHandler({})).open(args.base_url.rstrip('/')+'/v1/models',timeout=10)
    models=json.load(request)['data']
    info=next(m for m in models if m['id']==model)
    window=args.context_window or info.get('max_model_len') or info.get('context_length')
    if type(window) is not int:
        raise ValueError('endpoint does not advertise a context window; specify its actual --context-window')
    output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    workspace=output/'workspace';workspace.mkdir()
    # Reuse the existing request-rewrite and incremental native SSE transport.
    path=baseline/'eval/TB-harness/Harness/src/assets/claudecode_request_proxy.py'
    spec=importlib.util.spec_from_file_location('lhh_v2_smoke_existing_proxy',path)
    proxy=importlib.util.module_from_spec(spec);sys.modules[spec.name]=proxy;spec.loader.exec_module(proxy)
    from lh_harness.native_messages_proxy import configure_proxy
    proxy=configure_proxy(proxy)
    overrides={k:sampling[k] for k in ['temperature','top_p','top_k']}
    overrides.update(sampling.get('llm_call_kwargs',{}).get('extra_body',{}));overrides['max_tokens']=args.max_output_tokens
    proxy.RequestProxyHandler.config=proxy.ProxyConfig(upstream=args.base_url.rstrip('/'),overrides=overrides,dashscope_wait_timeout=None,
        log_file=output/'proxy.log',requests_log_file=output/'proxy_requests.jsonl',model_io_file=output/'model_io.jsonl')
    server=proxy.ThreadingHTTPServer(('127.0.0.1',0),proxy.RequestProxyHandler)
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        options=HistoricalContextConfig(enabled=True,version='v2',root=str(output/'history'),
            maintenance_timeout_seconds=args.timeout,active_timeout_seconds=args.timeout,retrieval_timeout_seconds=args.timeout,
            graph_max_output_tokens=args.max_output_tokens,active_max_output_tokens=args.max_output_tokens,
            manager_budget=12000,auditor_budget=12000,tokenizer_path=str(Path(model)/'tokenizer.json'),context_window=window,require_exact_tokens=True)
        graph=HistoricalContextGraph(config=options,benchmark='v2-real-model-smoke',task_id=args.task_id,run_id=uuid.uuid4().hex)
        if args.resume_graph:
            resumed=args.resume_graph.resolve()
            if resumed.parent.name!=args.task_id or resumed.parent.parent.name!='v2-real-model-smoke':
                raise ValueError('resume graph must match this explicit smoke task scope')
            graph.store=FileStore(resumed);graph.metrics=Metrics(resumed/'metrics.json')
        record_start=len(graph.metrics.records)
        key=os.environ.get(args.api_key_env) if args.api_key_env else 'local'
        agent=ClaudeCodeAdapter(model=model,api_key=key,base_url=f'http://127.0.0.1:{server.server_port}',
            workspace_path=str(workspace),prompt_dir=str(output/'prompts'),role='cli_auditor')
        binary=baseline/'.cache/claude-code/2.1.176/claude'
        agent.command_template=agent.command_template.replace('claude --print',shlex.quote(str(binary))+' --bare --max-turns 1 --print',1)
        agent.command_template='CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='+shlex.quote(str(original.get('env',{}).get('CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC','1')))+' '+agent.command_template
        if key:
            agent.command_template=agent.command_template.replace('ANTHROPIC_AUTH_TOKEN='+shlex.quote(key)+' ','')
        sys.path.insert(0,str(ROOT/'eval/TB-harness/Harness/src'))
        from harbor_backends import HarborClaudeCodeEpisodeAdapter
        transport=HarborClaudeCodeEpisodeAdapter(harbor_environment=None,environment_adapter=None,output_dir=output/'env-template',
            role='historical_context',model=model,api_key=key,base_url=f'http://127.0.0.1:{server.server_port}',effort=None,
            workspace_path=str(workspace),disallowed_tools='',installed_request_proxy=False)
        environment=transport._command_env(str(output/'cli-environment'))
        environment.update(NO_PROXY='127.0.0.1,localhost',no_proxy='127.0.0.1,localhost')
        agent.command_template='env -u ANTHROPIC_AUTH_TOKEN -u CLAUDE_CODE_OAUTH_TOKEN '+ ' '.join(k+'='+shlex.quote(v) for k,v in environment.items())+' '+agent.command_template
        env=LocalEnvironment(tmp_dir=str(output/'tmp'))
        backend=AdapterJSONBackend(agent,env,EpisodeBudget(args.timeout),graph.metrics,
            maintenance_timeout_seconds=args.timeout,retrieval_timeout_seconds=args.timeout,
            maintenance_max_output_tokens=args.max_output_tokens,retrieval_max_output_tokens=args.max_output_tokens,json_repair_attempts=1)
        class Capture:
            def __init__(self,original): self.original,self.counter=original,[0]
            async def run_episode(self,*args,**kwargs):
                self.counter[0]+=1
                result=await self.original.run_episode(*args,**kwargs,live_trajectory_path=str(output/f'graph_call_{self.counter[0]:03d}.jsonl'))
                (output/f'graph_call_{self.counter[0]:03d}.jsonl').write_text(result.actions_log)
                return result
        backend.agent=Capture(backend.agent)
        graph.llm=backend
        report=args.raw_report.read_text()
        if not args.resume_graph:
            await graph.archive('executor','round_001',report,EpisodeResult(status='done',actions_log=''),None,None,None,visible_report_lines=args.report_lines)
        if args.audit_report and not args.resume_graph:
            audit=args.audit_report.read_text()
            await graph.archive('auditor','round_001',audit,EpisodeResult(status='done',actions_log=''),None,None,None,visible_report_lines=args.audit_lines)
        mandatory='Audit a new SHA256 byte-concatenation result. Current Executor claims a repaired implementation. Check historical execution boundaries and failures, then independently verify the current file. Current task state and contract remain authoritative.'
        original_prompt=mandatory+'\nOriginal optional history is empty.'
        if args.role in {'both','auditor'}:
            prompt=await graph.auditor_prompt(original_prompt=original_prompt,mandatory=mandatory,original_history='',rounds=[],round_id='round_002',agent=None,env=None,budget=None,query_context=mandatory)
            (output/'auditor_prompt.txt').write_text(prompt)
        if args.role in {'both','manager'} and (args.audit_report or args.resume_graph):
            from ..role_prompts import build_role_manager_prompt
            arguments=dict(task='Finish the SHA256 task with independently verified byte semantics.',rounds=[],round_index=2,task_state='Current verification is pending.',task_contract='Verify bytes and final file.',max_history_chars=36000,language='en')
            baseline_prompt=build_role_manager_prompt(**arguments)
            manager_prompt=await graph.manager_prompt(original_prompt=baseline_prompt,rounds=[],round_id='round_002',agent=None,env=None,budget=None,builder_args=arguments)
            (output/'manager_prompt.txt').write_text(manager_prompt)
        state=graph.store.snapshot()
        new_calls=[r for r in graph.metrics.records[record_start:] if 'estimated_input_tokens' in r]
        session_tokens=sum(r['provider_usage']['total_tokens'] for r in new_calls) if all(r.get('provider_usage') is not None for r in new_calls) else None
        report={'real_model':True,'benchmark_executed':False,'benchmark_reward':None,'model':model,'sampling':overrides,
            'task_role_llm_called':False,
            'source_report':str(args.raw_report),'source_report_sha256':digest(report),'task_id':args.task_id,
            'report_lines':args.report_lines,'audit_lines':args.audit_lines,
            'resumed_graph':str(args.resume_graph) if args.resume_graph else None,'session_provider_tokens':session_tokens,
            'nodes':len(state['nodes']),'relations':len(state['edges']),'graph_root':str(graph.store.root),
            'injected_nodes':{role:v.get('injected_node_ids',[]) for role,v in graph.last_selections.items()},
            'actual_provider_costs':graph.metrics.report()['costs'],
            'session_failure_records':[r for r in graph.metrics.records[record_start:] if 'failure' in r['kind']],
            'cumulative_failure_records':[r for r in graph.metrics.records if 'failure' in r['kind']]}
        atomic_json(output/'smoke_result.json',report)
        print(json.dumps(report,ensure_ascii=False,indent=2))
    finally:
        server.shutdown();server.server_close();worker.join(timeout=5)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-report',type=Path,required=True)
    parser.add_argument('--audit-report',type=Path)
    parser.add_argument('--resume-graph',type=Path,help='Explicitly resume an existing same-task isolated smoke graph; skip extraction, never merge task/run graphs')
    parser.add_argument('--role',choices=['both','manager','auditor'],default='both')
    def lines(value):
        start,end=map(int,value.split(':'))
        return start,end
    parser.add_argument('--report-lines',type=lines,help='Explicit smoke-only START:END view; full report is still archived and original line numbers/hash retained')
    parser.add_argument('--audit-lines',type=lines)
    parser.add_argument('--task-id',required=True)
    parser.add_argument('--output',type=Path,required=True,help='New isolated directory, must not already exist')
    parser.add_argument('--base-url',required=True,help='Existing service root, without /v1')
    parser.add_argument('--api-key-env')
    parser.add_argument('--context-window',type=int)
    parser.add_argument('--timeout',type=int,default=180)
    parser.add_argument('--max-output-tokens',type=int,default=4096)
    args=parser.parse_args()
    asyncio.run(run(args))


if __name__=='__main__': main()
