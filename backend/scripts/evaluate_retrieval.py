"""Compare frozen BM25 and hybrid retrieval without reranking or answer generation.

Run from the repository root using the search environment:
  backend/supplementsrx_env/bin/python backend/scripts/evaluate_retrieval.py
Labels must be reviewed and frozen before running. Existing outputs are never overwritten.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault('HF_HOME', str(ROOT / '.cache/huggingface'))
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('KMP_DUPLICATE_LIB_OK', 'TRUE')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')


def metric_at_10(ids, positives):
    if not positives:
        raise ValueError('Every evaluated question needs at least one reviewed positive')
    hits = [rank for rank, cid in enumerate(ids[:10], 1) if cid in positives]
    return {'recall_at_10': len(set(ids[:10]) & positives) / len(positives),
            'mrr_at_10': 1 / hits[0] if hits else 0.0,
            'hit_at_10': int(bool(hits)), 'positive_count': len(positives),
            'retrieved_positive_count': len(set(ids[:10]) & positives)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evaluation', type=Path, default=ROOT / 'backend/data/evaluation/retrieval-comparison-v1')
    args = parser.parse_args(); dest = args.evaluation
    if (dest / 'results.jsonl').exists():
        raise SystemExit('Results already exist; use a new evaluation directory to rerun.')
    protocol = json.loads((dest / 'protocol.json').read_text())
    for filename, digest in protocol['input_hashes'].items():
        assert hashlib.sha256((dest / filename).read_bytes()).hexdigest() == digest
    questions = [json.loads(l) for l in open(dest / 'questions.jsonl')]
    qrels = [json.loads(l) for l in open(dest / 'qrels.jsonl')]
    # Explicit CPU compatibility for this Mac; production configuration is not changed.
    import torch
    from transformers.models.bert.modeling_bert import BertModel, BertForSequenceClassification
    torch.backends.mps.is_available = lambda: False
    torch.cuda.is_available = lambda: False
    torch.set_num_threads(4)
    import retrieval as R
    searcher = R.Searcher()
    indexed_ids = {c['chunk_id'] for c in searcher.chunks['natmed']}
    assert all(r['chunk_id'] in indexed_ids for r in qrels)
    # Ensure saved positives never become unreachable through identical-text collapse.
    groups = collections.defaultdict(list)
    import re
    for c in searcher.chunks['natmed']:
        groups[re.sub(r'\W+', ' ', c['index_text']).casefold().strip()].append(c['chunk_id'])
    duplicates = [g for g in groups.values() if len(g) > 1]
    positive_ids = {r['chunk_id'] for r in qrels if r['grade'] > 0}
    assert not any(positive_ids.intersection(g) for g in duplicates), 'Positive aliases need a group-level evaluation protocol'
    config = {'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'retrieval_code_sha256': R.sha256_file(Path(R.__file__)),
              'index_manifest_sha256': R.sha256_file(searcher.run / 'manifest.json'),
              'index': str(searcher.run.relative_to(R.ROOT)), 'models': R.MODELS,
              'bm25_k1': R.BM25_K1, 'bm25_b': R.BM25_B, 'rrf_k': R.RRF_K,
              'candidates_per_component': R.CANDIDATES, 'query_max_tokens': R.QUERY_MAX_TOKENS,
              'device': 'cpu', 'rerank': False, 'corpus_chunks': len(indexed_ids),
              'duplicate_text_groups': len(duplicates), 'positive_duplicate_groups': 0,
              'input_hashes': protocol['input_hashes'], 'label_review': 'AI only; frozen before rankings'}
    (dest / 'run_manifest.json').write_text(json.dumps(config, indent=2)+'\n')
    metrics=[]
    for q in questions:
        for mode in ('bm25', 'hybrid'):
            start=time.perf_counter()
            try:
                hits=searcher.search(q['question'], mode=mode, sources=('natmed',), k=10, rerank=False)['natmed']
                result={'question_id':q['id'], 'mode':mode, 'latency_seconds':time.perf_counter()-start,
                        'hits':[{'rank':i,'chunk_id':h['chunk']['chunk_id'],'context':h['chunk']['context'],
                                 'component_ranks':h['ranks'],'same_text':h['same_text']} for i,h in enumerate(hits,1)]}
            except Exception as exc:
                result={'question_id':q['id'],'mode':mode,'error':type(exc).__name__,'hits':[]}
            with open(dest/'results.jsonl','a') as f:f.write(json.dumps(result)+'\n')
            ids=[h['chunk_id'] for h in result['hits']]
            for threshold in (1,2):
                positives={r['chunk_id'] for r in qrels if r['question_id']==q['id'] and r['grade']>=threshold}
                metrics.append({'question_id':q['id'],'mode':mode,'threshold':threshold,
                                'technical_failure':'error' in result,**metric_at_10(ids,positives)})
            print(q['id'], mode, 'error' if 'error' in result else 'ok', flush=True)
    with open(dest/'per_question_metrics.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
    summary={}
    for threshold in (1,2):
        summary[str(threshold)]={}
        for mode in ('bm25','hybrid'):
            rows=[r for r in metrics if r['mode']==mode and r['threshold']==threshold]
            summary[str(threshold)][mode]={key:statistics.mean(r[key] for r in rows) for key in ('recall_at_10','mrr_at_10','hit_at_10')}
            summary[str(threshold)][mode]['queries']=len(rows)
            summary[str(threshold)][mode]['technical_failures']=sum(r['technical_failure'] for r in rows)
    (dest/'metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
