"""Read-only graph adapter and explicit offline retrieval fallback."""
import csv
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from threading import RLock
from scripts.retrieval import BM25, Searcher, ROOT

GRAPH = ROOT / 'data/graph/full-graph-concepts-v1-08c99550a0fa0f86aca9'
csv.field_size_limit(sys.maxsize)

def rows(kind, graph=GRAPH):
    with (graph / 'nodes' / (kind + '.csv')).open(encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            yield r['id'], json.loads(r['properties_json']), json.loads(r['evidence_ids'])

def claim_evidence(cid, p, ids, url, excerpt=None, excerpt_id=None, edge_ids=None):
    f = p['original_fields']
    return dict(id=cid, source='natmed', role='clinical_reference', title=f['ingredient']['name'],
                section=f['claim_type'], text=excerpt or f['source']['excerpt'], url=url,
                parent_id=p['record_id'], evidence_ids=list(dict.fromkeys(ids + (edge_ids or []))),
                excerpt_id=excerpt_id, review_state=p.get('review_state'), clinical_approval=False,
                partner=f.get('interaction',{}).get('partner'), rating=f.get('interaction',{}).get('rating'),
                severity=f.get('interaction',{}).get('severity'), population=f.get('population'),
                indication=f.get('indication'), safety_rating=f.get('safety_rating'),
                effectiveness_rating=f.get('effectiveness_rating'))

class LocalGraph:
    mode = 'local_export'
    def __init__(self, graph=GRAPH):
        self.graph = graph
        self.monographs = {i: (p['display_title'],p['original_fields'].get('source_url')) for i,p,_ in rows('Monograph',graph)}
        self.claims = defaultdict(list)
        excerpts = {i:(p,ids) for i,p,ids in rows('SourceExcerpt',graph)}
        links = defaultdict(list)
        parents = {}
        with (graph/'relationships/relationships.csv').open(encoding='utf-8',newline='') as f:
            for r in csv.DictReader(f):
                if r['type']=='SUPPORTED_BY_EXCERPT': links[r['start_id']].append((r['end_id'],json.loads(r['evidence_ids'])))
                elif r['type']=='HAS_PENDING_CLAIM': parents[r['end_id']]=r['start_id']
        for i,p,ids in rows('ClinicalClaim',graph):
            parent=parents.get(i)
            if parent not in self.monographs or parent != p['record_id']: continue
            for eid, edgeids in links[i]:
                if eid not in excerpts: continue
                ep, eids=excerpts[eid]
                if not ep.get('text'): continue
                self.claims[parent].append(claim_evidence(i,p,ids,self.monographs[parent][1],ep['text'],eid,edgeids+eids))
                break
    def get_claims(self, parent_ids):
        return [e for parent in sorted(set(parent_ids)) for e in self.claims.get(parent,())]
    def close(self): pass

class RemoteGraph:
    mode = 'neo4j'
    def __init__(self, local):
        from neo4j import GraphDatabase
        self.monographs=local.monographs
        self.driver=GraphDatabase.driver(os.environ['NEO4J_URI'],auth=(os.environ['NEO4J_USERNAME'],os.environ['NEO4J_PASSWORD']), connection_timeout=10)
        self.database=os.getenv('NEO4J_DATABASE','neo4j')
        try: self.driver.verify_connectivity()
        except Exception:
            self.driver.close(); raise
    def get_claims(self,parent_ids):
        # Bounded, parameterized, read-only traversal; all matching claims for known monographs.
        query='''MATCH (m:Monograph)-[:HAS_PENDING_CLAIM]->(c:ClinicalClaim)-[r:SUPPORTED_BY_EXCERPT]->(e:SourceExcerpt)
                 WHERE m.id IN $ids RETURN m.id AS parent,c.id AS id,c.properties_json AS claim,
                 c.evidence_ids AS ids,e.id AS excerpt_id,e.properties_json AS excerpt,e.evidence_ids AS excerpt_ids,r.evidence_ids AS edge_ids
                 ORDER BY c.id,e.id LIMIT 5000'''
        ids=sorted(set(parent_ids)&self.monographs.keys())
        if not ids: return []
        records,_,_=self.driver.execute_query(query,ids=ids,database_=self.database,routing_='r')
        out={}
        for r in records:
            p=json.loads(r['claim']); ep=json.loads(r['excerpt'])
            if p['record_id']!=r['parent'] or not ep.get('text'): continue
            out.setdefault(r['id'],claim_evidence(r['id'],p,r['ids'] or [],self.monographs[r['parent']][1],ep['text'],r['excerpt_id'],(r['edge_ids'] or [])+(r['excerpt_ids'] or [])))
        return list(out.values())
    def close(self): self.driver.close()

class OfflineSearch:
    """No downloaded model required; native unsplit clinical passages, NOT official indexed chunks."""
    mode='offline_bm25'
    def __init__(self,graph=GRAPH):
        self.docs=[]
        for i,p,ids in rows('SourcePassage',graph):
            if p.get('source')!='natmedpro': continue
            f=p['original_fields']; section=f['section']
            if section in ('preamble','references') or not f.get('text','').strip(): continue
            self.docs.append(dict(id=i, source='natmed', role='clinical_reference', title=f['title'],section=section,
                 text=f['text'],url=f.get('source_url'),parent_id=f['record_id'],evidence_ids=ids,clinical_approval=False,review_state='source_requires_review'))
        self.index=BM25.build([d['title']+' | '+d['section']+'\n'+d['text'] for d in self.docs])
    def search(self,q,mode='bm25',k=10,rerank=False):
        if mode!='bm25' or rerank: raise ValueError('Offline search supports only BM25 without reranking; build the official indexes for dense/hybrid.')
        return [{**self.docs[i],'rank':rank,'score':score} for rank,(i,score) in enumerate(self.index.search(q,k),1)]

class IndexedSearch:
    mode='official_index'
    def __init__(self,run=None):
        self.searcher=Searcher(run)
        self.lock=RLock()
    def search(self,q,mode='hybrid',k=10,rerank=False):
        with self.lock:
            results=self.searcher.search(q,mode=mode,sources=('natmed','dsld'),k=k,rerank=rerank)
        out=[]
        for source,rs in results.items():
            for rank,r in enumerate(rs,1):
                c=r['chunk']; out.append(dict(id=c['chunk_id'],source=source,role=c['evidence_role'],title=c['title'],section=c['section'],text=c['index_text'],url=c.get('source_url'),parent_id=c.get('parent_node_id'),kg_node_id=c.get('kg_node_id'),linked_node_ids=c.get('linked_node_ids',[]),evidence_ids=c['evidence_ids'],review_state=c.get('review_status'),clinical_approval=False,rank=rank,same_text=r['same_text']))
        return out

def load_search():
    setting=os.getenv('SEARCH_BACKEND','auto')
    run=os.getenv('SEARCH_INDEX_DIR')
    if setting not in ('auto','indexed','offline'): raise ValueError('Invalid SEARCH_BACKEND')
    if setting=='indexed' or (setting=='auto' and (run or list((ROOT/'data/embeddings').glob('medcpt-bm25-v1-*')))):
        try: return IndexedSearch(run)
        except SystemExit as e: raise RuntimeError(str(e)) from e
    return OfflineSearch()
