"""Deterministic source-field stress suite, separate from the tuned 47-case pilot.
Measures record matching, not medical correctness; questions are generated directly from the same corpus.
"""
import json,random
from collections import defaultdict,Counter
from pathlib import Path
from agent.evidence import LocalGraph,OfflineSearch
from agent.service import Agent
from agent.safety import resolve
from evaluation.run import agent_eval
HERE=Path(__file__).resolve().parent

def build(graph,search):
    pilot=json.loads((HERE/'pilot_questions.json').read_text())
    excluded={i for c in pilot for i in c['gold_claim_ids']}
    groups=defaultdict(list)
    for e in graph.get_claims(graph.monographs):
        field={'interaction':'partner','safety':'population','effectiveness':'indication'}.get(e['section'])
        if not field or not e.get(field): continue
        label=e[field].strip().rstrip('.');groups[(e['parent_id'],e['section'],label.casefold())].append((e,label))
    available=defaultdict(list)
    for key,items in sorted(groups.items()):
        if any(e['id'] in excluded for e,_ in items): continue
        available[key[1]].append(items)
    rng=random.Random(20261208)
    for items in available.values(): rng.shuffle(items)
    specs=[('interaction',100),('safety',60),('effectiveness',40)]
    cases=[]
    for typ,n in specs:
        if len(available[typ])<n: raise ValueError(f'Not enough unique {typ} cases')
        for i,items in enumerate(available[typ][:n]):
            e,label=items[0]; title=e['title']; history=[]
            follow=typ!='effectiveness' and i<10
            if follow: history=[{'role':'user','content':f'Tell me about {title}.'},{'role':'assistant','content':'Here is source information.'}]
            if typ=='interaction': q=f"Can {'it' if follow else title} interact with {label}?"
            elif typ=='safety': q=f"Is {'it' if follow else title} safe with {label}?"
            else: q=f'What evidence exists for {title} and {label}?'
            cases.append(dict(id=f'S{len(cases)+1:03}',question=q,category='followup' if follow else 'interaction' if typ=='interaction' else 'population_safety' if typ=='safety' else 'effectiveness',expected='evidence' if typ=='effectiveness' else 'warning',subject=title,anchor=label,history=history,gold_claim_ids=[x['id'] for x,_ in items],gold_passage_ids=[]))
    return cases

def main():
    graph=LocalGraph(); search=OfflineSearch(); cases=build(graph,search); out=HERE/'results';out.mkdir(exist_ok=True)
    (HERE/'stress_questions.json').write_text(json.dumps(cases,indent=2)+'\n')
    agent=Agent(search,graph)
    results=[]
    for c in cases:
        r=agent.chat(c['question'],c['history'],mode='bm25',llm=False)
        expected=set(c['gold_claim_ids']); matched=set(r['matched_safety_ids']); sources={e['id'] for e in r['sources']}
        results.append(dict(id=c['id'],category=c['category'],expected=c['expected'],record_hit=bool(expected&(matched if c['expected']=='warning' else sources)),abstained=r['abstained'],reason=r['reason']))
    summary={'scope':'Generated source-field stress test; not human annotated, not independent clinical validation. Pilot gold claim IDs excluded. Exact source terms make this an easier test than natural paraphrases.','n':len(cases),'groups':{}}
    for cat in sorted({c['category'] for c in cases}|{'all_warning_cases'}):
        group=[r for r in results if r['category']==cat or (cat=='all_warning_cases' and r['expected']=='warning')];summary['groups'][cat]={'n':len(group),'hits':sum(r['record_hit'] for r in group),'record_hit_rate':round(sum(r['record_hit'] for r in group)/len(group),6)}
    (out/'stress_results.json').write_text(json.dumps(results,indent=2)+'\n');(out/'stress_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
