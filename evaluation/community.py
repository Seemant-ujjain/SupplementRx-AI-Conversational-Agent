"""Exploratory Louvain structural experiment, not a clinical/retrieval benchmark.
Run: python -m evaluation.community (networkx>=3.2). No graph mutation.
"""
import csv,json,statistics,time
from pathlib import Path
import networkx as nx
from agent.evidence import GRAPH

def main():
    g=nx.Graph(); relations=[]
    for path in sorted((GRAPH/'nodes').glob('*.csv')):
        with path.open(encoding='utf-8',newline='') as f:
            for r in csv.DictReader(f): g.add_node(r['id'])
    with (GRAPH/'relationships/relationships.csv').open(encoding='utf-8',newline='') as f:
        for r in csv.DictReader(f):
            a,b=r['start_id'],r['end_id']; t=r['type'];relations.append((a,b,t))
            if a!=b:
                if g.has_edge(a,b):g[a][b]['weight']+=1
                else:g.add_edge(a,b,weight=1)
    start=time.perf_counter(); connected=list(nx.connected_components(g)); communities=nx.community.louvain_communities(g,weight='weight',resolution=1,seed=42);elapsed=time.perf_counter()-start
    labels={n:i for i,community in enumerate(communities) for n in community}
    by_type={}
    for a,b,t in relations:
        counts=by_type.setdefault(t,[0,0]); counts[1]+=1;counts[0]+=labels[a]==labels[b]
    out={'scope':'Exploratory structural analysis of all node and relation types. Undirected projection, multiplicity-weighted, self-loops excluded, resolution 1, seed 42. Does not establish retrieval or clinical benefit.','graph':GRAPH.name,'nodes':len(g),'original_relationships':len(relations),'projected_edges':g.number_of_edges(),'connected_components':len(connected),'connected_component_modularity':nx.community.modularity(g,connected,weight='weight'),'louvain_communities':len(communities),'louvain_modularity':nx.community.modularity(g,communities,weight='weight'),'largest_community':max(map(len,communities)),'median_community_size':statistics.median(map(len,communities)),'singleton_communities':sum(len(c)==1 for c in communities),'relation_locality':{t:{'within':n,'total':d,'fraction':n/d} for t,(n,d) in sorted(by_type.items())},'elapsed_seconds':elapsed,'networkx_version':nx.__version__}
    path=Path(__file__).resolve().parent/'results/community_summary.json';path.parent.mkdir(exist_ok=True);path.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='relation_locality'},indent=2))
if __name__=='__main__':main()
