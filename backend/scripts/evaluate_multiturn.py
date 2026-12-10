"""Run frozen multi-turn conversations through a local backend, preserving real replies."""
import hashlib,json,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'backend/data/evaluation/multiturn-8-v1'
def check(m):
    for f,h in m['application_hashes'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
    assert hashlib.sha256((P/'conversations.jsonl').read_bytes()).hexdigest()==m['conversations_sha256']
def main():
    m=json.loads((P/'manifest.json').read_text());check(m);out=P/'responses.jsonl'
    if out.exists():raise SystemExit('Refusing to overwrite evaluation')
    for case in map(json.loads,(P/'conversations.jsonl').read_text().splitlines()):
        messages=[]
        for turn in case['turns']:
            messages.append({'role':'user','content':turn['user']});start=time.perf_counter()
            r={'conversation_id':case['id'],'turn':turn['turn'],'messages_sent':list(messages)}
            req=urllib.request.Request('http://127.0.0.1:8000/v1/chat/completions',data=json.dumps({'model':'supplementrx','messages':messages,'stream':False}).encode(),headers={'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(req,timeout=100) as res:r.update(http_status=res.status,response=json.load(res))
                messages.append({'role':'assistant','content':r['response']['choices'][0]['message']['content']})
            except urllib.error.HTTPError as e:r.update(http_status=e.code,error_body=e.read().decode()[:1000])
            except Exception as e:r['technical_error']=type(e).__name__
            r['latency_seconds']=time.perf_counter()-start
            with open(out,'a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n')
            print(case['id'],turn['turn'],r.get('http_status'),r.get('response',{}).get('supplementrx',{}).get('status'),flush=True)
            if 'response' not in r:
                # No invented assistant reply or continuation after a broken turn.
                break
    check(m)
if __name__=='__main__':main()
