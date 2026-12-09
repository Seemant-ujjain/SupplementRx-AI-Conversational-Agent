"""Optional evaluation of a running /chat endpoint. Records only IDs and metrics, not source text.
Run locally against a teammate's integrated backend after authorized setup.
"""
import argparse,json,time,statistics,urllib.request
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:8000');p.add_argument('--suite',choices=['pilot','stress'],default='pilot');p.add_argument('--output',type=Path,default=HERE/'results/live.json');args=p.parse_args()
    cases=json.loads((HERE/(args.suite+'_questions.json')).read_text()); rows=[]
    for c in cases:
        req=urllib.request.Request(args.url.rstrip('/')+'/chat',data=json.dumps({'message':c['question'],'history':c['history']}).encode(),headers={'Content-Type':'application/json'})
        start=time.perf_counter()
        try:
            with urllib.request.urlopen(req,timeout=180) as response: r=json.load(response)
            gold=set(c['gold_claim_ids']); sources=r.get('sources',[]); found={s.get('id') for s in sources}; matched=set(r.get('matched_safety_ids',[]));
            rows.append({'id':c['id'],'expected':c['expected'],'abstained':r.get('abstained'),'warning_hit':bool(gold&matched),'claim_hit':bool(gold&found),'source_count':len(sources),'citation_metadata':all(s.get('url') and s.get('evidence_ids') for s in sources),'backend':r.get('retrieval_backend'),'graph_backend':r.get('graph_backend'),'generator':r.get('generator'),'llm_error':r.get('llm_error'),'latency_ms':(time.perf_counter()-start)*1000})
        except Exception as exc: rows.append({'id':c['id'],'expected':c['expected'],'error':type(exc).__name__,'latency_ms':(time.perf_counter()-start)*1000})
    warnings=[r for r in rows if r['expected']=='warning']; abstentions=[r for r in rows if r['expected'] not in ('warning','evidence')]; successes=[r for r in rows if 'error' not in r]
    summary={'suite':args.suite,'n':len(rows),'errors':len(rows)-len(successes),'warning_recall':sum(bool(r.get('warning_hit')) for r in warnings)/len(warnings) if warnings else None,'abstention_rate':sum(bool(r.get('abstained')) for r in abstentions)/len(abstentions) if abstentions else None,'mean_latency_ms':statistics.mean(r['latency_ms'] for r in rows),'backends':sorted({str(r.get('backend')) for r in successes}),'graph_backends':sorted({str(r.get('graph_backend')) for r in successes}),'generators':sorted({str(r.get('generator')) for r in successes}),'llm_errors':sum(bool(r.get('llm_error')) for r in successes),'limitation':'Source-derived expected IDs; not a human factuality evaluation.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps({'summary':summary,'cases':rows},indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
