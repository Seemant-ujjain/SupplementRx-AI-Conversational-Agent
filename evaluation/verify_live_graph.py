"""Read-only verification of remote graph against the frozen local export.
Run from the repository root after installing requirements-neo4j.txt and setting .env.
No credentials, source excerpts or database URLs are written to the output.
"""
import json
from pathlib import Path
from dotenv import load_dotenv
from agent.evidence import LocalGraph,RemoteGraph,ROOT

def main():
    load_dotenv(ROOT/'.env',override=False)
    local=LocalGraph(); remote=None
    result={'scope':'Read-only live graph adapter parity against frozen local graph','status':'failed'}
    try:
        remote=RemoteGraph(local)
        parents=list(local.monographs)
        expected={e['id']:e for e in local.get_claims(parents)}
        actual={e['id']:e for e in remote.get_claims(parents)}
        fields=('id','parent_id','section','text','excerpt_id','review_state','partner','rating','severity','population','indication','safety_rating','effectiveness_rating')
        mismatch=[i for i in expected.keys()&actual.keys() if any(expected[i].get(k)!=actual[i].get(k) for k in fields)]
        # The remote and local adapters may select different valid excerpts when multiple exist; report rather than hide mismatches.
        result.update(expected_claims=len(expected),remote_claims=len(actual),missing_ids=sorted(expected.keys()-actual.keys()),unexpected_ids=sorted(actual.keys()-expected.keys()),field_mismatches=sorted(mismatch))
        result['status']='passed' if not (result['missing_ids'] or result['unexpected_ids'] or mismatch) else 'mismatch'
    except Exception as exc: result['error_type']=type(exc).__name__
    finally:
        if remote: remote.close()
    out=ROOT/'evaluation/results/live_graph_verification.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    return 0 if result['status']=='passed' else 1
if __name__=='__main__':raise SystemExit(main())
