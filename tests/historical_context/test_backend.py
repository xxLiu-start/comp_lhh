"""Regression for real CLI envelopes, graph-only limits and cancellation."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from lh_harness.historical_context.backend import AdapterJSONBackend, parse_json_result
from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.historical_context.metrics import Metrics
from lh_harness.types import EpisodeBudget, EpisodeResult


def cli_response(final, *, earlier=None):
    earlier = final if earlier is None else earlier
    stream = '\n'.join(json.dumps(item) for item in [
        {'type': 'assistant', 'message': {'role': 'assistant', 'content': [{'type':'text','text':earlier}]}},
        {'type': 'result', 'subtype': 'success', 'result': final}])
    return EpisodeResult(status='done', actions_log=stream,
        metadata={'assistant_visible_output': earlier + '\n\n' + final})


@pytest.mark.parametrize('fenced', [False, True])
def test_cli_final_result_avoids_duplicate_json_metadata(fenced):
    value = {'fragments': [], 'relations': []}
    final = json.dumps(value)
    if fenced:
        final = '```json\n' + final + '\n```'
    result = cli_response(final)
    with pytest.raises(ValueError):
        json.loads(result.metadata['assistant_visible_output'])
    assert parse_json_result(result) == value


def test_rejects_invalid_final_instead_of_using_earlier_json():
    result = cli_response('API Error: timed out.', earlier='{"fragments":[],"relations":[]}')
    with pytest.raises(ValueError):
        parse_json_result(result)


def test_real_archived_cli_envelope_and_transformed_duplicate_json_control():
    from pathlib import Path
    fixture=Path(__file__).parent/'fixtures/real_executor_cli_stream.jsonl'
    raw=fixture.read_text()
    result=EpisodeResult(status='done',actions_log=raw)
    # The genuine historical Executor report is natural language. Never
    # fabricate a graph JSON response from it.
    with pytest.raises(ValueError): parse_json_result(result)
    from lh_harness.historical_context.metrics import provider_usage
    assert provider_usage(result) is not None
    # Use the actual stream envelope with synthetic JSON content for this
    # parser control; this is not claimed as a real model graph response.
    records=[json.loads(line) for line in raw.splitlines()]
    content='{"fragments":[],"relations":[]}'
    for record in records:
        if record['type']=='assistant':record['message']['content']=[{'type':'text','text':content}]
        if record['type']=='result':record['result']=content
    result.actions_log='\n'.join(json.dumps(record) for record in records)
    result.metadata={'assistant_visible_output':content+'\n'+content}
    assert parse_json_result(result)=={'fragments':[],'relations':[]}


@pytest.mark.asyncio
async def test_backend_keeps_transport_episode_counter_and_restores_sampling(tmp_path):
    class Transport:
        def __init__(self):self.episode_index=0;self.sampling_config={'temperature':.6,'max_tokens':65536};self.received=[]
        async def run_episode(self,*args,**kwargs):
            self.episode_index+=1;self.received.append(dict(self.sampling_config))
            return cli_response('{"ok":true}')
    class Wrapper:
        def __init__(self,original):self.original=original
        async def run_episode(self,*args,**kwargs):return await self.original.run_episode(*args,**kwargs)
    transport=Transport()
    backend=AdapterJSONBackend(Wrapper(transport),None,EpisodeBudget(20),Metrics(tmp_path/'metrics.json'),maintenance_max_output_tokens=512,retrieval_max_output_tokens=128)
    await backend('maintain_graph',{});await backend('retrieval_plan',{})
    assert transport.episode_index==2
    assert [v['max_tokens'] for v in transport.received]==[512,128]
    assert transport.sampling_config=={'temperature':.6,'max_tokens':65536}


@pytest.mark.asyncio
async def test_real_native_graph_proposals_are_dispatched_as_data_with_cli_tools_empty(tmp_path):
    from pathlib import Path
    from lh_harness.historical_context.backend import native_graph_navigation
    raw=(Path(__file__).parent/'fixtures/real_v2_native_graph_proposals.jsonl').read_text()
    result=EpisodeResult(status='error',actions_log=raw,metadata={'steps_capped':True})
    value=native_graph_navigation(result)
    assert [call['name'] for call in value['tool_calls']]==['inspect_node','read_node_details','inspect_neighbors']
    class Replay:
        async def run_episode(self,*args):return result
    backend=AdapterJSONBackend(Replay(),None,EpisodeBudget(20),Metrics(tmp_path/'metrics.json'))
    assert await backend('navigate_graph',{})==value
    assert backend.metrics.records[-1]['native_cli_tools_enabled'] is False
    records=[json.loads(line) for line in raw.splitlines()]
    records[0]['tools']=['Bash']
    assert native_graph_navigation(EpisodeResult(status='error',actions_log='\n'.join(map(json.dumps,records)))) is None
    records[0]['tools']=[]
    for record in records:
        if record.get('type')=='assistant':record['message']['content'][0]['name']='Bash'
    assert native_graph_navigation(EpisodeResult(status='error',actions_log='\n'.join(map(json.dumps,records)))) is None


@pytest.mark.asyncio
async def test_legacy_harbor_one_turn_heuristic_does_not_reject_completed_json(tmp_path):
    result=cli_response('{"ok":true}')
    result.metadata['steps_capped']=True
    class Reply:
        async def run_episode(self,*args):return result
    backend=AdapterJSONBackend(Reply(),None,EpisodeBudget(20),Metrics(tmp_path/'metrics.json'))
    assert await backend('maintain_graph',{})=={'ok':True}
    result.actions_log=result.actions_log.replace('"subtype": "success"','"subtype": "error_max_turns"')
    with pytest.raises(ValueError,match='single response'):
        await backend('maintain_graph',{})


class TimedAgent:
    def __init__(self):
        self.budgets = []

    async def run_episode(self, prompt, env, budget):
        self.budgets.append(budget)
        await asyncio.Event().wait()


@pytest.mark.asyncio
async def test_graph_deadline_logs_failure_without_changing_role_budget(tmp_path):
    original_budget = SimpleNamespace(max_duration_seconds=600, max_turns=200)
    metrics = Metrics(tmp_path / 'metrics.json')
    backend = AdapterJSONBackend(TimedAgent(), object(), original_budget, metrics, maintenance_timeout_seconds=.01)
    with pytest.raises(ValueError, match='exceeded'):
        await backend('maintain_graph', {})
    assert original_budget.max_duration_seconds == 600 and original_budget.max_turns == 200
    assert backend.agent.budgets[0].max_turns == 1
    assert backend.agent.budgets[0].max_duration_seconds == .01
    assert metrics.records[-1]['status'] == 'timeout'
    assert metrics.records[-1]['provider_usage'] is None


@pytest.mark.asyncio
async def test_deadline_preserves_raw_and_retrieval_uses_original_history(tmp_path):
    config = HistoricalContextConfig(enabled=True, root=str(tmp_path))
    graph = HistoricalContextGraph(config=config, benchmark='deadline', task_id='task', run_id='run')
    backend = AdapterJSONBackend(TimedAgent(), object(), EpisodeBudget(600), graph.metrics, maintenance_timeout_seconds=.01)
    graph.llm = backend
    report = EpisodeResult(status='done', actions_log='Actual hash command ran.')
    await graph.archive('executor','round_001','Actual hash command ran.',report,None,None,None)
    assert (graph.store.root/'raw/round_001/executor_output.md').read_text() == 'Actual hash command ran.'
    rounds = [SimpleNamespace(executor_output='Actual hash command ran.', round_index=1)]
    assert await graph.choose('auditor','mandatory','original history','round_002',rounds,None,None,None) is None
    assert graph.metrics.records[-1]['fallback'] == 'original_history'


@pytest.mark.parametrize('name', ['maintenance_timeout_seconds','retrieval_timeout_seconds','graph_max_output_tokens'])
def test_graph_call_config_requires_positive_integers(name):
    with pytest.raises(ValueError, match='positive integer'):
        HistoricalContextConfig(**{name:0})


@pytest.mark.asyncio
async def test_retrieval_deadline_is_independent_of_maintenance(tmp_path):
    backend = AdapterJSONBackend(TimedAgent(), object(), EpisodeBudget(600), Metrics(tmp_path/'metrics.json'),
                                 maintenance_timeout_seconds=60, retrieval_timeout_seconds=.01)
    with pytest.raises(ValueError, match='exceeded'):
        await backend('generate_query', {})
    assert backend.agent.budgets[0].max_duration_seconds == .01


def test_cached_claude_graph_flags_expose_no_tools_with_local_fake_api(tmp_path):
    """Real CLI, fake Messages API: no GPU/model request or benchmark execution."""
    import os
    from pathlib import Path
    import subprocess
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from lh_harness.historical_context.legacy_runtime import DEFAULT_BASELINE_ROOT
    binary = DEFAULT_BASELINE_ROOT / '.cache/claude-code/2.1.176/claude'
    if not binary.is_file():
        pytest.skip('pinned Claude CLI not cached')
    requests = []
    text = '{"fragments":[],"relations":[]}'
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            if self.path.endswith('/count_tokens'):
                data = json.dumps({'input_tokens':10}).encode()
                content_type = 'application/json'
            else:
                requests.append(body)
                message = dict(id='msg_test',type='message',role='assistant',model='fake-graph-model',content=[],
                               stop_reason=None,stop_sequence=None,usage={'input_tokens':10,'output_tokens':0})
                events = [dict(type='message_start',message=message),
                    dict(type='content_block_start',index=0,content_block={'type':'text','text':''}),
                    dict(type='content_block_delta',index=0,delta={'type':'text_delta','text':text}),
                    dict(type='content_block_stop',index=0),
                    dict(type='message_delta',delta={'stop_reason':'end_turn','stop_sequence':None},usage={'output_tokens':10}),
                    dict(type='message_stop')]
                data = ''.join('event: '+e['type']+'\ndata: '+json.dumps(e)+'\n\n' for e in events).encode()
                content_type = 'text/event-stream'
            self.send_response(200)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    env = dict(os.environ,ANTHROPIC_API_KEY='local',ANTHROPIC_BASE_URL=f'http://127.0.0.1:{server.server_port}',
        CLAUDE_CONFIG_DIR=str(tmp_path/'claude-config'),CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1',
        NO_PROXY='127.0.0.1,localhost',no_proxy='127.0.0.1,localhost')
    for name in ('ANTHROPIC_AUTH_TOKEN','CLAUDE_CODE_OAUTH_TOKEN'):
        env.pop(name,None)
    try:
        result = subprocess.run([str(binary),'--verbose','--output-format=stream-json','--permission-mode=bypassPermissions',
            '--model','fake-graph-model','--max-turns','1','--tools','','--disable-slash-commands','--bare','--print'],
            input='Return only {"fragments":[],"relations":[]}.',env=env,cwd=tmp_path,text=True,capture_output=True,timeout=30)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert result.returncode == 0, result.stderr[-1000:]
    records = [json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
    initialization = next(e for e in records if e.get('type')=='system' and e.get('subtype')=='init')
    assert initialization['tools'] == []
    assert requests and all(not r.get('tools') for r in requests)
    assert parse_json_result(EpisodeResult(status='done',actions_log=result.stdout)) == json.loads(text)


@pytest.mark.asyncio
async def test_failed_source_does_not_repeat_unusable_extraction(tmp_path):
    graph = HistoricalContextGraph(config=HistoricalContextConfig(enabled=True,root=str(tmp_path)), benchmark='breaker',task_id='task',run_id='run')
    agent = TimedAgent()
    backend = AdapterJSONBackend(agent,object(),EpisodeBudget(600),graph.metrics,maintenance_timeout_seconds=.01)
    graph.llm = backend
    report = EpisodeResult(status='done',actions_log='actual execution record')
    await graph.archive('executor','round_001','first report',report,None,None,None)
    await graph.archive('executor','round_002','second report',report,None,None,None)
    assert len(agent.budgets) == 1
    assert (graph.store.root/'raw/round_002/executor_output.md').read_text() == 'second report'
    assert graph.metrics.records[-1]['kind'] == 'maintenance_skipped'


@pytest.mark.asyncio
async def test_graph_deadline_is_independent_of_shorter_parent_role_budget(tmp_path):
    parent_budget = SimpleNamespace(max_duration_seconds=.001, max_turns=50)
    backend = AdapterJSONBackend(
        TimedAgent(), object(), parent_budget, Metrics(tmp_path / "metrics.json"),
        maintenance_timeout_seconds=.03,
    )
    with pytest.raises(ValueError, match="exceeded 0.03s"):
        await backend("summarize_context_batch", {})
    assert backend.agent.budgets[0].max_duration_seconds == .03
    assert parent_budget.max_duration_seconds == .001

