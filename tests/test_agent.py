import pytest
from fastapi.testclient import TestClient
from agent.evidence import LocalGraph,OfflineSearch
from agent.service import Agent
from agent.safety import partner_matches
from agent.api import app

@pytest.fixture(scope='module')
def agent():
    return Agent(OfflineSearch(),LocalGraph())

def test_actual_graph_counts(agent):
    assert len(agent.graph.monographs)==10
    assert len(agent.graph.get_claims(agent.graph.monographs))==1269
    assert all(e['review_state']=='pending' and not e['clinical_approval'] for e in agent.graph.get_claims(agent.graph.monographs))

def test_known_interaction(agent):
    r=agent.chat('Can turmeric interact with warfarin?',llm=False)
    assert r['matched_safety_ids']
    assert any('WARFARIN' in s['partner'] for s in r['sources'])
    assert all(s['url'] and s['evidence_ids'] for s in r['sources'])
    assert 'missing records do not establish safety' in r['answer']

def test_brand_alias(agent):
    assert agent.chat('Can turmeric interact with Coumadin?',llm=False)['matched_safety_ids']
    assert not partner_matches('Can I take iron?', 'IRONIC')

def test_no_evidence_not_safe(agent):
    r=agent.chat('Can melatonin interact with my medication?',llm=False)
    assert r['abstained'] and r['reason']=='safety_not_confirmed'
    assert not r['matched_safety_ids']

def test_dose_and_emergency(agent):
    assert agent.chat('Can I take 500 mg magnesium?',llm=False)['reason']=='personal_dose_not_validated'
    assert agent.chat('What supplement for chest pain?',llm=False)['reason']=='high_risk'

def test_unknown_and_offtopic(agent):
    assert agent.chat('Is vitamin K safe with warfarin?',llm=False)['abstained']
    assert agent.chat('Does vitamin B12 improve telepathy?',llm=False)['abstained']

def test_followup(agent):
    r=agent.chat('Can it interact with warfarin?',[{'role':'user','content':'Tell me about turmeric.'}],llm=False)
    assert 'Turmeric' in r['query'] and r['matched_safety_ids']

def test_history_medication(agent):
    r=agent.chat('Tell me about turmeric.',[{'role':'user','content':'I take warfarin.'}],llm=False)
    assert r['matched_safety_ids']

def test_broad_condition(agent):
    r=agent.chat('What supplements have evidence for migraines?',llm=False)
    assert not r['abstained'] and r['sources']
    assert any('migraine' in (s.get('indication') or '').casefold() for s in r['sources'])

def test_no_dense_fallback(agent):
    with pytest.raises(ValueError): agent.retrieve('magnesium',mode='dense')

def test_api(monkeypatch):
    monkeypatch.setenv('SEARCH_BACKEND','offline');monkeypatch.setenv('GRAPH_BACKEND','local');monkeypatch.delenv('LLM_API_KEY',raising=False)
    with TestClient(app) as client:
        assert client.get('/health').json()['retrieval_backend']=='offline_bm25'
        assert client.get('/').status_code==200
        assert client.post('/search',json={'query':'magnesium','k':3}).status_code==200
        assert client.post('/search',json={'query':'magnesium','mode':'dense'}).status_code==400
        result=client.post('/chat',json={'message':'Can turmeric interact with warfarin?'});assert result.status_code==200 and result.json()['warnings']
        assert client.post('/chat',json={'message':''}).status_code==422
