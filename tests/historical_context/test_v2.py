"""Behavioral V2 tests: actual evidence, bounded navigation and prompt injection."""
import asyncio
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import pytest_asyncio

from lh_harness.historical_context.active_retrieval import ActiveGraphRetriever
from lh_harness.historical_context.config import HistoricalContextConfig
from lh_harness.historical_context.context_manager import HistoricalContextGraph
from lh_harness.historical_context.evidence_validator import EXPERIENCE_FIELDS
from lh_harness.historical_context.experience_construction import ExperienceGraphMaintainer
from lh_harness.historical_context.graph_navigation import GraphNavigator, TOOL_SCHEMAS
from lh_harness.historical_context.metrics import Metrics
from lh_harness.historical_context.schema import ContextNode, ContextEdge
from lh_harness.historical_context.storage import FileStore, digest
from lh_harness.historical_context.token_budget import PromptTokenBudget
from lh_harness.historical_context.utility_auditor import ContextUtilityAuditor
from lh_harness.role_prompts import build_role_manager_prompt, build_role_auditor_prompt
from lh_harness.types import EpisodeResult, ManagedRound


def config(**kwargs):
    return HistoricalContextConfig(**{'enabled':True,'version':'v2','manager_budget':30000,'auditor_budget':30000,'max_operation_repairs':0,**kwargs})


def fragment(kind, key, summary, quote, **values):
    experience={k:[] if t is list else '' for k,t in EXPERIENCE_FIELDS[kind].items()}
    experience.update(values)
    fields=['summary','operational_insight']+['experience.'+k for k,v in experience.items() if v]
    return {'key':key,'node_type':kind,'title':'hash '+key,'summary':summary,'search_description':'hash bytes repair independent verification',
        'operational_insight':'Use the recorded procedure only under its historical conditions.',
        'experience':experience,'evidence':[{'start_line':1,'end_line':1,'quote':quote}],
        'fact_bindings':[{'field':f,'evidence_indexes':[0]} for f in fields], 'anchors':[{'title':'hash semantics','aliases':['byte concatenation']}],
        'reliability':'verified' if kind in {'audit_context','verification_context'} else 'claimed',
        'independent_evidence':quote if kind in {'audit_context','verification_context'} else ''}


class Responses:
    def __init__(self, values): self.values,self.calls=list(values),[]
    async def __call__(self,purpose,payload):
        self.calls.append((purpose,payload))
        value=self.values.pop(0)
        if isinstance(value,Exception): raise value
        return value


async def ingest(store, role, round_id, text, fragments, relations=()):
    raw=store.archive.save(round_id,role+'_output.md',text+'\n')
    metrics=Metrics(store.root/'metrics.json')
    llm=Responses([{'fragments':fragments,'relations':list(relations)}])
    await ExperienceGraphMaintainer(store,llm,config(),metrics).ingest(role,round_id,raw,trusted_audit=role=='auditor')
    return llm


def relation(source,target,kind,quote):
    return {'source':source,'target':target,'relation':kind,'reason':'Historical hash evidence establishes this relationship.',
            'evidence_quote':quote,'confidence':.9,'validity':'active'}


@pytest_asyncio.fixture
async def chain(tmp_path):
    store=FileStore(tmp_path)
    text='Chained hash failed because byte concatenation was omitted.'
    await ingest(store,'executor','round_001',text,[
        fragment('execution_context','exec1','Hash attempt used the wrong combination of inputs.',text,action=['Ran a chained hash'],outcome='failed'),
        fragment('problem_context','problem','Byte semantics caused the historical mismatch.',text,problem_description='Wrong hash composition',root_cause=['Omitted concatenation'])],
        [relation('problem','exec1','caused_by',text)])
    text='Independent hashlib reproduction identified the byte composition error.'
    await ingest(store,'auditor','round_001',text,[fragment('audit_context','audit1','An independent check localized the hash error.',text,verified_claims=['Byte composition was wrong'],audit_status='incomplete')],
        [relation('E001','audit1','diagnosed_by',text),relation('audit1','P001','identifies',text)])
    text='Repaired the code to concatenate bytes before SHA256 and wrote hash.txt.'
    await ingest(store,'executor','round_002',text,[
        fragment('execution_context','exec2','A revised hash procedure produced the delivery file.',text,action=['Concatenated bytes'],outcome='hash.txt written'),
        fragment('repair_context','repair','The repair replaced chained hashing with byte composition.',text,problem_id='P001',repair_strategy='Concatenate digest bytes',operations=['Use digest bytes'])],
        [relation('P001','repair','repaired_by',text),relation('repair','exec2','applies_to',text)])
    text='Independent final hashlib calculation matches hash.txt and the acceptance constraints.'
    await ingest(store,'auditor','round_002',text,[
        fragment('audit_context','audit2','The final audit independently confirmed the delivery.',text,verified_claims=['Final digest matches'],audit_status='complete'),
        fragment('verification_context','verification','An independent calculation validated the repaired procedure.',text,verification_target='hash.txt',verification_method=['Independent hashlib calculation'],verification_status='passed')],
        [relation('audit2','verification','supports',text),relation('R001','verification','validated_by',text),relation('audit2','E002','verifies',text)])
    return store


@pytest.mark.asyncio
async def test_six_node_types_semantic_summary_evidence_and_reliability(chain):
    state=chain.snapshot()
    assert {n['node_type'] for n in state['nodes'].values()} == set(EXPERIENCE_FIELDS)|{'semantic_anchor'}
    e=state['nodes']['E001']
    assert e['content']['summary'] not in chain.archive.resolve(e['raw_refs'][0])
    assert e['metadata']['reliability']=='claimed'
    assert state['nodes']['E002']['metadata']['reliability']=='verified'
    assert state['nodes']['R001']['metadata']['reliability']=='verified'
    assert state['nodes']['R001']['version']==2
    assert state['versions']['R001.v1']['metadata']['reliability']=='claimed'
    assert state['nodes']['R001']['metadata']['reliability_history'][-1]['to']=='verified'
    bad=deepcopy(e);bad['content']['details']['experience']['unrequested_fact']='invented'
    with pytest.raises(ValueError,match='schema'):
        ContextNode(**bad).validate()


@pytest.mark.asyncio
async def test_missing_evidence_and_missing_fact_bindings_rejected_atomically(tmp_path):
    store=FileStore(tmp_path);text='Executor computed a hash.'
    f=fragment('execution_context','e','Semantic hash summary.',text,outcome='computed')
    f['fact_bindings']=[v for v in f['fact_bindings'] if v['field']!='experience.outcome']
    with pytest.raises(ValueError,match='all populated facts'):
        await ingest(store,'executor','round_001',text,[f])
    assert not store.snapshot()['nodes']
    f['evidence'][0]['quote']='A fact absent from the report'
    with pytest.raises(ValueError,match='quote mismatch'):
        await ingest(store,'executor','round_001',text,[f])
    assert store.snapshot()['revision']==0


@pytest.mark.asyncio
async def test_executor_self_report_cannot_become_independently_verified(tmp_path):
    store=FileStore(tmp_path);text='I independently verified my own hash.'
    f=fragment('verification_context','v','A self-check was reported.',text,verification_status='passed')
    await ingest(store,'executor','round_001',text,[f])
    assert store.snapshot()['nodes']['V001']['metadata']['reliability']=='claimed'


@pytest.mark.asyncio
async def test_semantic_independent_audit_evidence_uses_line_bindings_not_verbatim_constraint(tmp_path):
    store=FileStore(tmp_path);text='The auditor independently reproduced the SHA256 result.'
    f=fragment('audit_context','a','Independent computation confirmed the digest.',text,independent_evidence=['An independent SHA256 reproduction is recorded.'],audit_status='complete')
    f['independent_evidence']='raw/round_001/auditor_output.md:1'
    await ingest(store,'auditor','round_001',text,[f])
    assert store.snapshot()['nodes']['A001']['metadata']['reliability']=='verified'


@pytest.mark.asyncio
async def test_cross_role_permissions_direction_depth_and_hash_validation(chain):
    navigator=GraphNavigator(chain,'manager','round_003',config())
    with pytest.raises(PermissionError): navigator.call('inspect_node',{'node_id':'R001'})
    with pytest.raises(PermissionError): navigator.call('read_raw_evidence',{'node_id':'E002','ref_index':0,'read_level':'raw','reason':'check'})
    navigator.call('inspect_node',{'node_id':'A002'})
    found=navigator.call('inspect_neighbors',{'node_id':'A002','direction':'outgoing','relations':['supports']})
    assert {n['node_id'] for n in found['nodes']}=={'V001'}
    navigator.call('inspect_neighbors',{'node_id':'V001','direction':'incoming','relations':['validated_by']})
    assert 'Repaired the code' in navigator.call('read_raw_evidence',{'node_id':'R001','ref_index':0,'read_level':'raw','reason':'need original repair evidence'})['text']
    with pytest.raises(ValueError,match='depth'):
        navigator.call('traverse_relation',{'node_id':'R001','direction':'both','relation':'applies_to','depth':2})
    root=chain.snapshot()['nodes']['R001']['raw_refs'][0]['raw_file']
    (chain.root/root).write_text('tampered')
    with pytest.raises(ValueError,match='hash'): navigator.read('R001','summary')


@pytest.mark.asyncio
async def test_disabled_cross_role_and_invalid_edges_are_not_traversed(chain):
    nav=GraphNavigator(chain,'manager','round_003',config(cross_role_retrieval=False))
    assert nav.call('inspect_neighbors',{'node_id':'A002','direction':'both'})['nodes']==[]
    nav=GraphNavigator(chain,'manager','round_003',config())
    for e in nav.state['edges']: e['validity']='invalid'
    assert nav.call('inspect_neighbors',{'node_id':'A002','direction':'both'})['nodes']==[]
    with pytest.raises(ValueError): nav.call('inspect_node',{'node_id':'A001','task_id':'other-task'})


def choice(key,level='summary',priority='Useful',reliability='verified'):
    return {'node_id':key,'priority':priority,'read_level':level,'relevance_reason':'Needed for current hash decision',
            'evidence_reason':'Archived independent hash evidence','applicability':'Same byte composition problem','reliability':reliability}


def active_steps():
    return [
        {'goal':'trace final hash repair and independent evidence','stop':False},
        {'tool_calls':[{'name':'find_nodes_by_concept','arguments':{'concept':'hash'}}]},
        {'sufficiency':'insufficient','missing_evidence':['repair validation'],'next_action':'follow supporting relation'},
        {'tool_calls':[{'name':'inspect_neighbors','arguments':{'node_id':'A002','direction':'outgoing','relations':['supports']}}], 'revised_plan':{'goal':'Follow verification back to repair'}},
        {'sufficiency':'insufficient','missing_evidence':['repair procedure']},
        {'tool_calls':[{'name':'inspect_neighbors','arguments':{'node_id':'V001','direction':'incoming','relations':['validated_by']}}]},
        {'sufficiency':'insufficient','missing_evidence':['original repair evidence']},
        {'tool_calls':[{'name':'read_raw_evidence','arguments':{'node_id':'R001','ref_index':0,'read_level':'raw','reason':'confirm actual repair'}}]},
        {'sufficiency':'sufficient','supported_findings':['repair independently validated'],'missing_evidence':[],'contradictions':[]},
        {'selected_nodes':[choice('A002',priority='Must'),choice('R001','raw'),choice('V001','details')]},
    ]


@pytest.mark.asyncio
async def test_multi_round_llm_replanning_cross_role_raw_and_actual_manager_prompt(chain):
    llm=Responses(active_steps())
    graph=HistoricalContextGraph(config=replace(config(),root=str(chain.root.parents[2])),benchmark='fixture',task_id='task',run_id='run',llm=llm)
    # Bind the prepared task/run store without transferring history to another production run.
    graph.store=chain; graph.metrics=Metrics(chain.root/'retrieval_metrics.json')
    arguments=dict(task='Decide whether the hash task is finished',rounds=[],round_index=3,task_state='Current trusted state',task_contract='Deliver digest file',max_history_chars=36000,language='en')
    baseline=build_role_manager_prompt(**arguments)
    prompt=await graph.manager_prompt(original_prompt=baseline,rounds=[],round_id='round_003',agent=None,env=None,budget=None,builder_args=arguments)
    assert '<selected_historical_context>' in prompt and 'R001' in prompt and 'V001' in prompt
    assert 'Repaired the code to concatenate bytes' in prompt
    assert 'Current trusted state' in prompt and 'Deliver digest file' in prompt
    session=graph.last_selections['manager']
    assert session['retrieval_rounds']==4 and session['graph_tool_calls']==4
    assert session['retrieval_sufficiency']=='sufficient' and session['injected_node_ids']==['A002','R001','V001']
    assert session['cross_role_nodes_retrieved']==['V001','R001']
    assert any(p=='navigate_graph' and v.get('plan',{}).get('goal')=='Follow verification back to repair' for p,v in llm.calls)
    assert not llm.values


@pytest.mark.asyncio
async def test_auditor_gets_cross_role_evidence_in_actual_prompt(chain):
    llm=Responses([{'goal':'historical hash repair','stop':False},
        {'tool_calls':[{'name':'inspect_node','arguments':{'node_id':'E002'}},{'name':'inspect_neighbors','arguments':{'node_id':'E002','direction':'incoming','relations':['verifies']}}]},
        {'sufficiency':'sufficient'}, {'selected_nodes':[choice('E002'),choice('A002')]}])
    selector=ActiveGraphRetriever(chain,llm,config(),Metrics(chain.root/'audit_metrics.json'))
    mandatory='Current Executor report stays complete according to original cap.'
    selected=await selector.select('auditor',mandatory,'','round_003')
    graph=HistoricalContextGraph(config=replace(config(),root=str(chain.root)),benchmark='audit',task_id='task',run_id='run')
    async def already_selected(*args,**kwargs): return selected
    graph.choose=already_selected
    prompt=await graph.auditor_prompt(original_prompt=mandatory,mandatory=mandatory,original_history='',rounds=[],round_id='round_003',agent=None,env=None,budget=None)
    assert prompt.startswith(mandatory) and 'E002' in prompt and 'A002' in prompt
    assert 'past audits are never current independent evidence' in prompt


@pytest.mark.asyncio
@pytest.mark.parametrize('stop', ['sufficient','unavailable','planner'])
async def test_dynamic_early_stop_and_empty_selection(chain,stop):
    responses=[{'goal':'none' if stop=='planner' else 'hash','stop':stop=='planner'}]
    if stop!='planner': responses += [{'tool_calls':[]},{'sufficiency':stop}]
    responses += [{'selected_nodes':[]}]
    llm=Responses(responses); selector=ActiveGraphRetriever(chain,llm,config(),Metrics(chain.root/'empty_metrics.json'))
    assert await selector.select('manager','mandatory','','round_003')==''
    assert selector.last_session['retrieval_rounds']==(0 if stop=='planner' else 1)


@pytest.mark.asyncio
async def test_tool_and_round_limits_are_caps_not_forced_depth(chain):
    cfg=config(max_retrieval_rounds=4,max_tool_calls=1)
    llm=Responses([{'stop':False},{'tool_calls':[{'name':'inspect_node','arguments':{'node_id':'A001'}},{'name':'inspect_node','arguments':{'node_id':'A002'}}]},
                   {'sufficiency':'insufficient'},{'selected_nodes':[]}])
    selector=ActiveGraphRetriever(chain,llm,cfg,Metrics(chain.root/'limit_metrics.json'))
    await selector.select('manager','mandatory','','round_003')
    assert selector.last_session['graph_tool_calls']==1 and selector.last_session['retrieval_rounds']==1
    assert selector.last_session['retrieval_stop_reason']=='tool_limit'


@pytest.mark.asyncio
async def test_budget_checks_final_serialized_prompt_and_compacts_non_must(chain):
    initial=[{'stop':False},{'tool_calls':[{'name':'inspect_node','arguments':{'node_id':'A002'}}]},{'sufficiency':'sufficient'}]
    llm=Responses(initial+[{'selected_nodes':[choice('A002','full_raw','Optional')]},{'selected_nodes':[]}])
    cfg=config(context_window=600,output_reserve=20,safety_margin=10)
    render=lambda history:'MandatoryPrefix'*30+'\n'+history
    selector=ActiveGraphRetriever(chain,llm,cfg,Metrics(chain.root/'budget_metrics.json'),count_tokens=len)
    assert await selector.select('manager','mandatory','','round_003',render_prompt=render)==''
    assert llm.calls[-1][0]=='compact_active_context'
    assert selector.last_session['final_prompt_tokens']==len(render(''))
    assert selector.last_session['final_prompt_tokens']<=570


@pytest.mark.asyncio
async def test_incomplete_sources_do_not_hide_valid_rounds_and_later_round_can_build(tmp_path):
    graph=HistoricalContextGraph(config=config(root=str(tmp_path),max_source_retries=1),benchmark='fixture',task_id='hash',run_id='run')
    text='Original hash attempt failed.'
    await ingest(graph.store,'executor','round_001',text,[fragment('execution_context','e','Historical failure was recorded.',text,outcome='failed')])
    bad='Second execution has missing extraction.'
    graph.llm=Responses([ValueError('model unavailable')])
    result=EpisodeResult(status='done',actions_log=bad)
    await graph.archive('executor','round_002',bad,result,None,None,None)
    graph.llm=Responses([{'stop':False},{'tool_calls':[{'name':'inspect_node','arguments':{'node_id':'E001'}}]}, {'sufficiency':'sufficient'}, {'selected_nodes':[choice('E001',reliability='claimed')]}])
    rounds=[ManagedRound(round_index=1,next_step='cli',plan_text='',executor_output=text+'\n'),ManagedRound(round_index=2,next_step='cli',plan_text='',executor_output=bad)]
    selected=await graph.choose('auditor','mandatory','','round_003',rounds,None,None,None)
    assert 'E001' in selected
    assert graph.last_selections['auditor']['missing_rounds']==[{'role':'executor','round_id':'round_002'}]
    newer='Third execution successfully concatenated bytes.'
    graph.llm=Responses([{'fragments':[fragment('execution_context','e','A later execution fixed the bytes.',newer,outcome='fixed')],'relations':[]}])
    await graph.archive('executor','round_003',newer,EpisodeResult(status='done',actions_log=newer),None,None,None)
    assert 'E002' in graph.store.snapshot()['nodes']
    assert any(v['status']=='unavailable' for v in graph.store.snapshot()['sources'].values())


@pytest.mark.asyncio
async def test_cache_rechecks_evidence_and_invalidates_on_state_and_graph_change(chain):
    cfg=config(retrieval_cache=True)
    responses=[{'stop':False},{'tool_calls':[{'name':'inspect_node','arguments':{'node_id':'A002'}}]}, {'sufficiency':'sufficient'}, {'selected_nodes':[choice('A002')]}]
    llm=Responses(responses)
    a=ActiveGraphRetriever(chain,llm,cfg,Metrics(chain.root/'cache_metrics.json'))
    expected=await a.select('manager','state one','','round_003')
    b=ActiveGraphRetriever(chain,Responses([]),cfg,a.metrics)
    assert await b.select('manager','state one','','round_003')==expected and b.last_session['cache_hit']
    empty=Responses([{'stop':True},{'selected_nodes':[]}])
    c=ActiveGraphRetriever(chain,empty,cfg,a.metrics)
    assert await c.select('manager','state two','','round_003')=='' and not c.last_session['cache_hit']
    n=deepcopy(chain.snapshot()['nodes']['A002']);n['version']+=1;n['metadata']['validity']='superseded';chain.commit([n],[])
    d=ActiveGraphRetriever(chain,Responses([{'stop':True},{'selected_nodes':[]}]),cfg,a.metrics)
    assert await d.select('manager','state one','','round_003')=='' and not d.last_session['cache_hit']


@pytest.mark.asyncio
async def test_contradiction_retains_both_evidence_versions(chain):
    text='Independent recheck found that the earlier audit used the wrong file.'
    f=fragment('audit_context','new','The earlier acceptance conclusion was challenged.',text,rejected_claims=['Earlier file verification'])
    await ingest(chain,'auditor','round_003',text,[f],[relation('new','A002','contradicts',text)])
    state=chain.snapshot()
    assert state['nodes']['A002']['metadata']['validity']=='disputed'
    assert state['nodes']['A003']['metadata']['reliability']=='disputed'
    assert state['versions']['A002.v1']['metadata']['reliability']=='verified'
    assert chain.archive.resolve(state['versions']['A002.v1']['raw_refs'][0])


@pytest.mark.asyncio
async def test_utility_accumulates_trajectory_evidence_and_reward_zero_is_not_harm(chain):
    session={'role':'manager','round_id':'round_003','injected_node_ids':['A002'],'selected_node_ids':['A002'],'injected_node_tokens':{'A002':20}}
    def assessment(label,quote='Used prior hash verification'):
        return {'assessments':[{'node_id':'A002','classification':label,'confidence':.8,'reason':'Observed actual decision and following audit',
                'evidence':[{'source':'subsequent_role_outputs','start_line':1,'end_line':1,'quote':quote}]}]}
    metrics=Metrics(chain.root/'utility_metrics.json')
    auditor=ContextUtilityAuditor(chain,Responses([assessment('Helpful'),assessment('Harmful')]),metrics)
    arguments=dict(session=session,prompt='Historical A002 injected.',role_outputs='Used prior hash verification',tool_traces='Read hash.txt',audit_report='Current file check failed')
    await auditor.audit(**arguments,final_reward={'reward':0})
    await auditor.audit(**{**arguments,'session':{**session,'round_id':'round_004'}},final_reward={'reward':1})
    node=chain.snapshot()['nodes']['A002']
    assert node['metadata']['utility']['counts']['Helpful']==1 and node['metadata']['utility']['counts']['Harmful']==1
    assert node['metadata']['reliability']=='verified' and node['metadata']['validity']=='active'
    assert len(node['metadata']['utility']['observations'])==2
    assert all('final_reward' not in observation and 'evidence' not in observation and 'reason' not in observation
               for observation in node['metadata']['utility']['observations'])
    assert 'Used prior hash verification' not in json.dumps(node['metadata']['utility'])
    assert metrics.records[0]['helpful_nodes']==['A002'] and metrics.records[0]['final_reward_available']
    assert metrics.records[0]['useful_context_tokens']==20
    bad=ContextUtilityAuditor(chain,Responses([assessment('Harmful','invented operation')]),metrics)
    before=chain.snapshot()['revision']
    with pytest.raises(ValueError,match='quote/lines'):
        await bad.audit(**{**arguments,'role_outputs':'Different observed output'},final_reward=None)
    assert chain.snapshot()['revision']==before


def test_v2_config_independent_switches_and_missing_config_defaults(tmp_path):
    path=tmp_path/'v2.toml'
    path.write_text('''[historical_context]
version="v2"
enabled=true
[historical_context.construction]
enabled=false
[historical_context.active_retrieval]
enabled=false
[historical_context.utility_auditor]
enabled=false
[historical_context.roles]
manager=true
executor=false
auditor=false
''')
    cfg=HistoricalContextConfig.load(path)
    assert cfg.enabled and not cfg.construction and not cfg.active_retrieval and cfg.manager and not cfg.auditor
    path.write_text('[historical_context]\n')
    assert not HistoricalContextConfig.load(path).enabled
    assert HistoricalContextConfig.load(path).version=='v1'


def test_strict_token_budget_never_guesses_window_or_tokenizer():
    with pytest.raises(ValueError,match='tokenizer'):
        PromptTokenBudget(config(require_exact_tokens=True),'manager','mandatory','history')
    with pytest.raises(ValueError,match='context window'):
        PromptTokenBudget(config(require_exact_tokens=True),'manager','mandatory','history',count=len)


@pytest.mark.asyncio
async def test_utility_verifier_hook_preserves_exact_reward_result_and_errors():
    from lh_harness.historical_context.harbor_runner import install_utility_feedback
    reward=SimpleNamespace(rewards={'reward':0})
    class Trial:
        async def _run_shared_verifier(self): return reward
    seen=[]
    async def feedback(value):
        seen.append(value)
        raise ValueError('optional utility fails')
    trial=Trial();trial.agent=SimpleNamespace(graph_utility_feedback=feedback)
    install_utility_feedback(Trial)
    assert await trial._run_shared_verifier() is reward and seen==[{'reward':0}]


@pytest.mark.asyncio
async def test_missing_source_retry_processes_only_missing_report(tmp_path):
    graph=HistoricalContextGraph(config=config(root=str(tmp_path)),benchmark='retry',task_id='hash',run_id='run',llm=Responses([ValueError('offline')]))
    text='Computed hash bytes.';result=EpisodeResult(status='done',actions_log=text)
    await graph.archive('executor','round_001',text,result,None,None,None)
    graph.llm=Responses([{'fragments':[fragment('execution_context','e','Hash bytes were calculated.',text,action=['Computed hash bytes'])],'relations':[]}])
    await graph.retry_missing(None,None,None)
    assert len(graph.llm.calls)==1 and all(s['status']=='processed' and s['attempts']==2 for s in graph.store.snapshot()['sources'].values())
    await graph.retry_missing(None,None,None)
    assert len(graph.llm.calls)==1


@pytest.mark.asyncio
async def test_llm_schema_repair_fixes_evidence_bindings_without_program_inventing_them(tmp_path):
    store=FileStore(tmp_path);text='Computed hash bytes.'
    valid=fragment('execution_context','e','A digest was calculated.',text,outcome='computed')
    invalid=deepcopy(valid);invalid['fact_bindings']=[v for v in invalid['fact_bindings'] if v['field']!='experience.outcome']
    llm=Responses([{'fragments':[invalid],'relations':[]},{'fragments':[valid],'relations':[]}])
    raw=store.archive.save('round_001','executor_output.md',text+'\n')
    await ExperienceGraphMaintainer(store,llm,config(max_operation_repairs=1),Metrics(store.root/'metrics.json')).ingest('executor','round_001',raw)
    assert [name for name,_ in llm.calls]==['maintain_graph','repair_graph_operations']
    assert 'experience.outcome' in llm.calls[-1][1]['validation_error']
    assert store.snapshot()['nodes']['E001']['content']['details']['fact_bindings']==valid['fact_bindings']


@pytest.mark.asyncio
async def test_explicit_partial_report_view_preserves_original_line_hash_and_marks_partial(tmp_path):
    store=FileStore(tmp_path);raw=store.archive.save('round_001','executor_output.md','Header\nComputed hash bytes.\nOther history.\n')
    f=fragment('execution_context','e','Digest computation was recorded.','Computed hash bytes.',outcome='computed')
    f['evidence'][0].update(start_line=2,end_line=2)
    llm=Responses([{'fragments':[f],'relations':[]}])
    await ExperienceGraphMaintainer(store,llm,config(),Metrics(store.root/'metrics.json')).ingest('executor','round_001',raw,visible_report_lines=(2,2))
    state=store.snapshot();source=next(iter(state['sources'].values()))
    assert source['status']=='partial'
    assert llm.calls[0][1]['report_lines']==[{'line':2,'text':'Computed hash bytes.'}]
    ref=state['nodes']['E001']['raw_refs'][0]
    assert ref['start_line']==2 and ref['raw_hash']==digest('Header\nComputed hash bytes.\nOther history.\n')


@pytest.mark.asyncio
async def test_must_over_budget_falls_back_to_exact_original_prompt(chain):
    graph=HistoricalContextGraph(config=replace(config(),manager_budget=10,root=str(chain.root)),benchmark='budget',task_id='task',run_id='run',llm=Responses([
        {'stop':False},{'tool_calls':[{'name':'inspect_node','arguments':{'node_id':'A002'}}]},{'sufficiency':'sufficient'},
        {'selected_nodes':[choice('A002',priority='Must')]},{'selected_nodes':[choice('A002',priority='Must')]}]))
    graph.store=chain
    arguments=dict(task='Decide hash completion',rounds=[],round_index=3,task_state='state',task_contract='contract',max_history_chars=36000,language='en')
    baseline=build_role_manager_prompt(**arguments)
    actual=await graph.manager_prompt(original_prompt=baseline,rounds=[],round_id='round_003',agent=None,env=None,budget=None,builder_args=arguments)
    assert actual==baseline
    assert graph.metrics.records[-1]['exact_original_prompt']
    assert not graph.last_selections


@pytest.mark.asyncio
async def test_independent_disable_switches_preserve_raw_without_model_calls(tmp_path):
    llm=Responses([])
    graph=HistoricalContextGraph(config=config(root=str(tmp_path),construction=False,active_retrieval=False),benchmark='switch',task_id='hash',run_id='run',llm=llm)
    await graph.archive('executor','round_001','raw execution',EpisodeResult(status='done',actions_log='raw trace'),None,None,None)
    assert (graph.store.root/'raw/round_001/executor_output.md').read_text()=='raw execution'
    assert graph.store.snapshot()['nodes']=={}
    assert await graph.choose('manager','mandatory','original history','round_002',[],None,None,None) is None
    await graph.audit_utilities(None,None,None)
    assert llm.calls==[]


@pytest.mark.asyncio
async def test_active_cancellation_records_unknown_provider_usage_and_propagates(chain):
    from lh_harness.historical_context.backend import AdapterJSONBackend
    from lh_harness.types import EpisodeBudget
    class Hanging:
        async def run_episode(self,*args,**kwargs):await asyncio.Event().wait()
    metrics=Metrics(chain.root/'cancel_metrics.json')
    backend=AdapterJSONBackend(Hanging(),None,EpisodeBudget(60),metrics)
    retrieval=ActiveGraphRetriever(chain,backend,config(),metrics)
    running=asyncio.create_task(retrieval.select('manager','mandatory','','round_003'))
    await asyncio.sleep(.02);running.cancel()
    with pytest.raises(asyncio.CancelledError):await running
    assert any(r.get('status')=='cancelled' and r.get('provider_usage') is None for r in metrics.records)
    assert metrics.report()['costs']['graph_total_tokens'] is None
    assert metrics.report()['costs']['graph_unknown_usage_calls']==1
    assert metrics.report()['research']['active_retrieval']['retrieval_sessions']==1


@pytest.mark.asyncio
async def test_cancellation_propagates_even_when_optional_metrics_storage_fails(chain):
    from lh_harness.historical_context.backend import AdapterJSONBackend
    from lh_harness.types import EpisodeBudget
    class BrokenMetrics:
        def add(self,*args,**kwargs): raise OSError('telemetry disk unavailable')
        def episode(self,*args,**kwargs): raise OSError('telemetry disk unavailable')
    class Cancelled:
        async def run_episode(self,*args,**kwargs):return EpisodeResult(status='cancelled',actions_log='')
    backend=AdapterJSONBackend(Cancelled(),None,EpisodeBudget(60),BrokenMetrics())
    retrieval=ActiveGraphRetriever(chain,backend,config(),BrokenMetrics())
    with pytest.raises(asyncio.CancelledError):await retrieval.select('manager','mandatory','','round_003')
    class Hanging:
        async def run_episode(self,*args,**kwargs):await asyncio.Event().wait()
    backend=AdapterJSONBackend(Hanging(),None,EpisodeBudget(60),BrokenMetrics())
    running=asyncio.create_task(backend('retrieval_plan',{}))
    await asyncio.sleep(.01);running.cancel()
    with pytest.raises(asyncio.CancelledError):await running


def test_legacy_v2_ablation_configs_are_absent_when_removed_from_repository():
    # The six-config V2 ablation matrix was intentionally removed from this
    # repository before the V4 branch. Keep the V2 implementation tests, but
    # do not fail the regression suite because a retired config directory is
    # no longer part of the checked-in project.
    root=Path(__file__).parents[2]/'configs/historical_context_v2'
    if not root.exists():
        pytest.skip("legacy V2 ablation config matrix was removed from the repository")
    configs={p.stem:HistoricalContextConfig.load(p) for p in root.glob('*.toml')}
    assert len(configs)==6
    assert not configs['A_original'].enabled
    assert configs['B_existing_graph'].version=='v1'
    assert configs['C_v2_construction'].active_retrieval_strategy=='legacy'
    assert not configs['D_v2_active'].cross_role_retrieval
    assert configs['E_v2_cross_role'].cross_role_retrieval and not configs['E_v2_cross_role'].utility_auditor
    assert configs['F_full_v2'].utility_auditor


@pytest.mark.asyncio
async def test_corrupt_node_does_not_hide_other_valid_nodes(chain):
    state=chain.snapshot();ref=state['nodes']['A002']['raw_refs'][0]
    (chain.root/ref['raw_file']).write_text('corrupt source')
    nav=GraphNavigator(chain,'manager','round_003',config())
    result=nav.call('find_nodes_by_concept',{'concept':'hash'})
    assert [n['node_id'] for n in result['nodes']]==['A001']
    assert 'A002' in result['unavailable_nodes']


@pytest.mark.asyncio
async def test_corrupt_cached_evidence_replans_using_remaining_valid_node(chain):
    cfg=config(retrieval_cache=True)
    first=Responses([{'stop':False},{'tool_calls':[{'name':'inspect_node','arguments':{'node_id':'A002'}}]},{'sufficiency':'sufficient'},{'selected_nodes':[choice('A002')]}])
    metrics=Metrics(chain.root/'cache_corrupt.json')
    await ActiveGraphRetriever(chain,first,cfg,metrics).select('manager','mandatory','','round_003')
    ref=chain.snapshot()['nodes']['A002']['raw_refs'][0];(chain.root/ref['raw_file']).write_text('corrupt source')
    second=Responses([{'stop':False},{'tool_calls':[{'name':'find_nodes_by_concept','arguments':{'concept':'hash'}}]},{'sufficiency':'sufficient'},{'selected_nodes':[choice('A001')]}])
    value=await ActiveGraphRetriever(chain,second,cfg,metrics).select('manager','mandatory','','round_003')
    assert 'A001' in value and 'A002' not in value
    assert any(r['kind']=='cache_invalidated' for r in metrics.records)


@pytest.mark.asyncio
async def test_empty_authorized_history_does_not_call_the_model(tmp_path):
    store=FileStore(tmp_path);llm=Responses([])
    selector=ActiveGraphRetriever(store,llm,config(),Metrics(tmp_path/'metrics.json'))
    assert await selector.select('manager','Mandatory remains','','round_001')==''
    assert llm.calls==[] and selector.last_session['planner_model_called'] is False


@pytest.mark.asyncio
async def test_v2_sources_survive_snapshot_recovery(chain):
    before=chain.snapshot();(chain.graph/'snapshot.json').unlink()
    assert FileStore(chain.root).snapshot()==before


def test_provider_aggregate_costs_include_background_and_failed_usage_stays_unknown(tmp_path):
    from lh_harness.historical_context.metrics import provider_usage
    data={'type':'result','subtype':'success','usage':{'input_tokens':2,'output_tokens':3},
          'modelUsage':{'primary':{'inputTokens':10,'outputTokens':5},'background':{'inputTokens':7,'outputTokens':2,'cacheReadInputTokens':1}}}
    result=EpisodeResult(status='done',actions_log=json.dumps(data),metadata={'usage':{'input_tokens':1,'output_tokens':1}})
    assert provider_usage(result)=={'input_tokens':18,'output_tokens':7,'total_tokens':25}
    data.update(is_error=True,result='API Error: interrupted')
    assert provider_usage(EpisodeResult(status='error',actions_log=json.dumps(data))) is None
    assert provider_usage(EpisodeResult(status='timeout',actions_log='',metadata=result.metadata)) is None


def test_offline_cost_summary_preserves_original_rewards_and_unknowns(tmp_path):
    from lh_harness.historical_context.summarize_v2 import summarize
    path=tmp_path/'trial/agent/runtime/episodes/historical_context/ep001';path.mkdir(parents=True)
    (path/'claude_stream.jsonl').write_text(json.dumps({'type':'result','subtype':'success','usage':{'input_tokens':5,'output_tokens':3}}))
    reward=tmp_path/'trial/result.json'
    data={'agent_execution':{'started_at':'original'},'exception_info':{'exception_type':'AgentTimeoutError'},'verifier_result':{'rewards':{'reward':1}}}
    reward.write_text(json.dumps(data));before=reward.read_bytes()
    result=summarize(tmp_path)
    assert result['total']['provider_total_tokens']==8 and result['graph']['provider_total_tokens']==8
    assert result['trials'][0]['original_verifier_rewards']=={'reward':1}
    assert reward.read_bytes()==before


@pytest.mark.asyncio
async def test_conflicting_duplicate_relation_is_rejected_without_silent_overwrite(chain):
    before=chain.snapshot();edge=deepcopy(before['edges'][0])
    chain.commit([], [edge], strict_edges=True)
    state=chain.snapshot();edge['confidence']=.01
    with pytest.raises(ValueError,match='conflicting existing relation'):
        chain.commit([], [edge], strict_edges=True)
    assert chain.snapshot()==state


def test_raw_archive_hash_preserves_crlf_bytes(tmp_path):
    store=FileStore(tmp_path);text='first\r\nsecond\r\n'
    raw=store.archive.save('round_001','executor_output.md',text)
    ref=store.archive.reference(raw,'E001',2,2)
    assert (tmp_path/raw).read_bytes()==text.encode()
    assert ref['raw_hash']==digest(text)
    assert store.archive.resolve(ref)=='second\r\n'


@pytest.mark.asyncio
async def test_utility_requires_actual_role_submission_not_assembly_alone(chain):
    graph=HistoricalContextGraph(config=config(root=str(chain.root),utility_auditor=True),benchmark='fixture',task_id='hash',run_id='run',llm=Responses([]))
    graph.store=chain
    graph.last_selections['manager']={'role':'manager','round_id':'round_003','injected_node_ids':['A002']}
    prompt='Actual mandatory context plus A002.'
    graph.record_assembly('manager','round_003',prompt,'Original mandatory context')
    await graph.audit_utilities(None,None,None,final_reward={'reward':0})
    assert graph.llm.calls==[]
    graph.record_episode('manager',prompt,EpisodeResult(status='done',actions_log='Role completed'))
    use=graph.metrics.records[-1]
    assert use['kind']=='role_context_use' and use['injection_status']=='submitted_to_role_backend'
    assert use['injected_node_ids']==['A002'] and not use['provider_completion_observed']
    assert graph._utility_prompts['manager','round_003']['usage_confirmed']
    graph.store.archive.save('round_003','auditor_report.md','Independent current verification')
    graph.store.archive.save('round_003','executor_tool_trace.jsonl','Executor actual command')
    graph.store.archive.save('round_003','auditor_tool_trace.jsonl','Auditor independent command')
    graph.llm=Responses([{'assessments':[{'node_id':'A002','classification':'Unused','confidence':.5,'reason':'No observed use','evidence':[]}]}])
    await graph.audit_utilities(None,None,None,final_reward={'reward':0})
    observed=graph.llm.calls[0][1]['sources']['tool_trace']
    assert {'Executor actual command','Auditor independent command'}<={line['text'] for line in observed}


def test_summary_distinguishes_generated_prompt_submission_and_incomplete_graph(tmp_path):
    from lh_harness.historical_context.summarize_v2 import summarize
    from lh_harness.historical_context.storage import atomic_json
    directory=tmp_path/'trial/agent';directory.mkdir(parents=True)
    root=tmp_path/'history';(root/'graph').mkdir(parents=True)
    atomic_json(directory/'graph_time.json',{'graph_root':str(root)})
    atomic_json(root/'graph/manifest.json',{'nodes':2,'edges':1})
    (directory/'manager_input.txt').write_text('<selected_historical_context>A001</selected_historical_context>')
    records=[{'kind':'active_retrieval','injected_node_ids':['A001'],'graph_tool_calls':1}]
    atomic_json(root/'metrics.json',{'records':records})
    row=summarize(tmp_path)['graph_realization'][0]
    assert row['graph_history_realized'] and not row['full_graph_retrieval_realized']
    assert row['submitted_to_role_backend_ids']==[]
    records.append({'kind':'role_context_use','injected_node_ids':['A001'],'injection_status':'submitted_to_role_backend','provider_completion_observed':True})
    atomic_json(root/'metrics.json',{'records':records})
    assert summarize(tmp_path)['graph_realization'][0]['full_graph_retrieval_realized']
    records[0]['missing_rounds']=[{'role':'executor','round_id':'round_001'}]
    atomic_json(root/'metrics.json',{'records':records})
    assert not summarize(tmp_path)['graph_realization'][0]['full_graph_retrieval_realized']
