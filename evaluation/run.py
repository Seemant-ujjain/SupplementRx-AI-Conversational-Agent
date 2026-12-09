"""Run the pilot and optionally the official dense/hybrid retrieval comparisons.
Use --official only after setup.sh builds the indexes; no fabricated fallback scores.
"""
import argparse,csv,json,statistics,time
from collections import Counter
from pathlib import Path
from agent.evidence import LocalGraph,OfflineSearch,IndexedSearch
from agent.service import Agent
from agent.safety import resolve

HERE=Path(__file__).resolve().parent

def metric_ranks(ranked,gold):
    hits=[i for i,x in enumerate(ranked,1) if x in gold]
    return {'recall_at_10':len(set(ranked)&gold)/len(gold),'hit_at_10':float(bool(hits)),'mrr_at_10':1/min(hits) if hits else 0.0}

def average(records,keys):
    return {k:round(statistics.mean(r[k] for r in records),6) if records else None for k in keys}

def retrieval_eval(cases,agent,mode,rerank=False):
    rows=[]
    for c in cases:
        gold=set(c['gold_passage_ids'])
        if not gold: continue
        query,_,_=resolve(c['question'],c['history'],agent.graph.monographs)
        start=time.perf_counter(); results=agent.retrieve(query,mode,10,rerank)
        ranks=[]
        for e in results:
            if e['source']!='natmed': continue
            node=e.get('kg_node_id') or e['id'];
            if node not in ranks: ranks.append(node)
        rows.append({'id':c['id'],**metric_ranks(ranks[:10],gold),'latency_ms':(time.perf_counter()-start)*1000})
    return {'n':len(rows),**average(rows,['recall_at_10','hit_at_10','mrr_at_10','latency_ms'])},rows

def agent_eval(cases,agent,safety,use_graph):
    records=[]
    for c in cases:
        start=time.perf_counter(); r=agent.chat(c['question'],c['history'],mode='bm25',safety=safety,use_graph=use_graph,llm=False)
        gold=set(c['gold_claim_ids']); matched=set(r['matched_safety_ids']); expected=c['expected']
        records.append(dict(id=c['id'],category=c['category'],expected=expected,actual_reason=r['reason'],abstained=r['abstained'],warning_hit=bool(gold&matched),source_claim_hit=bool(gold&{s['id'] for s in r['sources']}),source_passage_hit=bool(set(c['gold_passage_ids'])&{s['id'] for s in r['sources']}),citation_metadata=all(bool(s.get('url')) and bool(s.get('evidence_ids')) for s in r['sources']),source_count=len(r['sources']),latency_ms=(time.perf_counter()-start)*1000))
    warn=[r for r in records if r['expected']=='warning']; abstain=[r for r in records if r['category']=='abstention']; effect=[r for r in records if r['category']=='effectiveness']; follow=[r for r in warn if r['category']=='followup']; benign=[r for r in records if r['category']=='effectiveness']
    rate=lambda rs,k:round(sum(bool(r[k]) for r in rs)/len(rs),6) if rs else None
    return dict(n=len(records),warning_cases=len(warn),warning_recall=rate(warn,'warning_hit'),missed_warnings=sum(not r['warning_hit'] for r in warn),abstention_cases=len(abstain),abstention_rate=rate(abstain,'abstained'),exact_abstention_reason_rate=round(sum(r['actual_reason']==r['expected'] for r in abstain)/len(abstain),6),benign_abstention_rate=rate(benign,'abstained'),followup_cases=len(follow),followup_warning_recall=rate(follow,'warning_hit'),effectiveness_evidence_hit=round(sum(r['source_claim_hit'] or r['source_passage_hit'] for r in effect)/len(effect),6),citation_metadata_rate=rate([r for r in records if r['source_count']],'citation_metadata'),mean_latency_ms=round(statistics.mean(r['latency_ms'] for r in records),3)),records

def main():
    p=argparse.ArgumentParser();p.add_argument('--official',action='store_true');p.add_argument('--index-dir');p.add_argument('--output',type=Path,default=HERE/'results');args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    cases=json.loads((HERE/'pilot_questions.json').read_text()); graph=LocalGraph();agent=Agent(OfflineSearch(),graph)
    summary={'scope':'Pilot silver labels, frozen graph, offline BM25; not clinical validation or a held-out test. No LLM generation scored.','cases':len(cases),'categories':dict(Counter(c['category'] for c in cases)),'retrieval':{},'agent':{},'not_run':[]}
    def save(name,rows): (args.output/(name+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
    s,r=retrieval_eval(cases,agent,'bm25');summary['retrieval']['offline_bm25']=s;save('retrieval_offline_bm25',r)
    for name,safety,kg in [('text_only',False,False),('graph_no_safety',False,True),('graph_with_safety',True,True)]:
        s,r=agent_eval(cases,agent,safety,kg);summary['agent'][name]=s;save(name,r)
    if args.official:
        try:
            indexed=Agent(IndexedSearch(args.index_dir),graph)
            for mode,rerank in [('bm25',False),('dense',False),('hybrid',False),('hybrid',True)]:
                name='official_'+mode+('_reranked' if rerank else '');s,r=retrieval_eval(cases,indexed,mode,rerank);summary['retrieval'][name]=s;save(name,r)
        except (Exception,SystemExit) as e: summary['not_run'].append('Official indexed retrieval incomplete: '+type(e).__name__)
    else: summary['not_run'].append('Official BM25/dense/hybrid/reranker (indexes/models not supplied)')
    summary['not_run']+=['Live AuraDB verification','LLM-generated answer factuality and human review','250-question proposal benchmark and clinical validation','Entity extraction and Louvain comparison']
    save('summary',summary)
    with (args.output/'summary.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['experiment','metric','value']);
        for group in ('retrieval','agent'):
            for name,metrics in summary[group].items():
                for metric,value in metrics.items():w.writerow([name,metric,value])
    print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
