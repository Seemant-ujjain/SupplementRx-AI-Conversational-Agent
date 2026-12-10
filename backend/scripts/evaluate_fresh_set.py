"""Run the frozen 50-question challenge without changing application code.
Usage from repo root: backend/supplementsrx_env/bin/python backend/scripts/evaluate_fresh_set.py retrieval|answers
"""
import argparse,csv,hashlib,json,os,statistics,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'backend/data/evaluation/fresh-50-v1'

def check(manifest):
    for f,h in manifest['application_hashes'].items():
        assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h, f'Frozen app changed: {f}'
    for f,h in manifest['input_hashes'].items():
        assert hashlib.sha256((P/f).read_bytes()).hexdigest()==h, f'Frozen labels changed: {f}'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['answers','retrieval']);args=parser.parse_args()
    m=json.loads((P/'manifest.json').read_text());check(m)
    qs=list(map(json.loads,(P/'questions.jsonl').read_text().splitlines()))
    output=P/('responses.jsonl' if args.stage=='answers' else 'retrieval_results.jsonl')
    if output.exists():raise SystemExit('Refusing to overwrite results')
    if args.stage=='retrieval':
        os.environ.setdefault('HF_HOME',str(ROOT/'.cache/huggingface'));os.environ['HF_HUB_OFFLINE']='1';os.environ['KMP_DUPLICATE_LIB_OK']='TRUE';os.environ['TOKENIZERS_PARALLELISM']='false'
        import torch
        from transformers.models.bert.modeling_bert import BertModel,BertForSequenceClassification
        torch.backends.mps.is_available=lambda:False;torch.cuda.is_available=lambda:False;torch.set_num_threads(4)
        import retrieval as R
        from evaluate_retrieval import metric_at_10
        s=R.Searcher();qrels=list(map(json.loads,(P/'qrels.jsonl').read_text().splitlines()));metrics=[]
        cfg={'index_manifest_sha256':R.sha256_file(s.run/'manifest.json'),'models':R.MODELS,'candidate_depth':R.CANDIDATES,'rrf_k':R.RRF_K,'bm25_k1':R.BM25_K1,'bm25_b':R.BM25_B,'query_max_tokens':R.QUERY_MAX_TOKENS,'rerank':False,'sources':'Per-question source specified in frozen set; no cross-source global ranking','device':'CPU','indexed_counts':{k:len(v) for k,v in s.chunks.items()}}
        (P/'retrieval_config.json').write_text(json.dumps(cfg,indent=2)+'\n')
        for q in qs:
            for mode in ['bm25','hybrid']:
                t=time.perf_counter();r={'id':q['id'],'mode':mode,'source':q['retrieval_source']}
                try:
                    hits=s.search(q['question'],mode=mode,sources=(q['retrieval_source'],),k=10,rerank=False)[q['retrieval_source']]
                    r['hits']=[{'rank':i,'chunk_id':h['chunk']['chunk_id'],'context':h['chunk']['context'],'component_ranks':h['ranks'],'same_text':h['same_text']} for i,h in enumerate(hits,1)]
                except Exception as e:r['error']=type(e).__name__;r['hits']=[]
                r['latency_seconds']=time.perf_counter()-t
                with open(output,'a') as f:f.write(json.dumps(r)+'\n')
                row={'id':q['id'],'category':q['category'],'source':q['retrieval_source'],'mode':mode,'eligible':q['retrieval_evaluable'],'technical_failure':'error' in r}
                positives={v['chunk_id'] for v in qrels if v['question_id']==q['id']}
                if positives:row.update(metric_at_10([h['chunk_id'] for h in r['hits']],positives))
                else:row.update({k:None for k in ['recall_at_10','mrr_at_10','hit_at_10','positive_count','retrieved_positive_count']})
                metrics.append(row)
            print(q['id'],'retrieval complete',flush=True)
        with open(P/'retrieval_per_question.csv','w') as f:
            w=csv.DictWriter(f,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
        summary={}
        for group in ['all_eligible','natmed','dsld']:
            summary[group]={}
            for mode in ['bm25','hybrid']:
                rows=[r for r in metrics if r['eligible'] and r['mode']==mode and (group=='all_eligible' or r['source']==group)]
                summary[group][mode]={'denominator':len(rows),**{k:statistics.mean(r[k] for r in rows) for k in ['recall_at_10','mrr_at_10','hit_at_10']}}
        summary['queries_searched_per_arm']=50;summary['ineligible_per_arm']=sum(not q['retrieval_evaluable'] for q in qs);summary['technical_failures']=sum(r['technical_failure'] for r in metrics)
        (P/'retrieval_metrics.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
    else:
        for q in qs:
            t=time.perf_counter();r={'id':q['id'],'question':q['question']}
            req=urllib.request.Request('http://127.0.0.1:8000/v1/chat/completions',data=json.dumps({'model':'supplementrx','messages':[{'role':'user','content':q['question']}],'stream':False}).encode(),headers={'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(req,timeout=100) as res:r.update(http_status=res.status,response=json.load(res))
            except urllib.error.HTTPError as e:r.update(http_status=e.code,error_body=e.read().decode()[:1000])
            except Exception as e:r['technical_error']=type(e).__name__
            r['latency_seconds']=time.perf_counter()-t
            with open(output,'a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n')
            print(q['id'],r.get('http_status'),r.get('response',{}).get('supplementrx',{}).get('status'),flush=True)
    check(m)

if __name__=='__main__':main()
