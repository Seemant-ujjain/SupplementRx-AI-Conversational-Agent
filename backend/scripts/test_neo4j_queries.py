"""Read-only representative query checks against the frozen KG (no search/LLM)."""
import csv
import json
import os
from pathlib import Path
from collections import defaultdict
from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]


def main():
    graph = ROOT / json.loads((ROOT/'schemas/current_kg_reference.json').read_text())['graph']
    csv.field_size_limit(10000000)
    nodes = {}
    for file in sorted((graph/'nodes').glob('*.csv')):
        with file.open() as f:
            for row in csv.DictReader(f):
                row['p'] = json.loads(row['properties_json'])
                nodes[row['id']] = row
    with (graph/'relationships/relationships.csv').open() as f:
        edges = list(csv.DictReader(f))
    specifications = [
        ('DSLD ingredients', 'DECLARES_OCCURRENCE', 'ProductLabel', 'IngredientOccurrence', None),
        ('DSLD servings', 'DECLARES_SERVING', 'ProductLabel', 'Serving', None),
        ('DSLD label statements', 'HAS_ASSERTION', 'ProductLabel', 'LabelAssertion', None),
        ('NatMed claims', 'HAS_PENDING_CLAIM', 'Monograph', 'ClinicalClaim', None),
        ('NatMed supporting excerpts', 'SUPPORTED_BY_EXCERPT', 'ClinicalClaim', 'SourceExcerpt', None),
        ('NatMed passages', 'PASSAGE_OF', 'SourcePassage', 'Monograph', None),
        ('RxNorm mappings', 'DENOTES_CONCEPT', 'IngredientOccurrence', 'TerminologyConcept', 'rxnorm'),
        ('MeSH mappings', 'DENOTES_CONCEPT', 'IngredientOccurrence', 'TerminologyConcept', 'mesh'),
        ('PubChem exact material mappings', 'EXACT_MATERIAL_MATCH', 'IngredientOccurrence', 'ChemicalCompound', 'pubchem'),
        ('Reddit passage source', 'PASSAGE_OF', 'SourcePassage', 'RedditComment', None),
        ('Reddit replies', 'REPLY_TO', 'RedditComment', None, None),
        ('Reddit thread context', 'IN_THREAD', 'RedditComment', 'RedditPost', None),
    ]
    load_dotenv(ROOT.parent/'.env', override=False)
    results = []
    with GraphDatabase.driver(os.environ['NEO4J_URI'], auth=(os.environ['NEO4J_USERNAME'], os.environ['NEO4J_PASSWORD'])) as driver:
        with driver.session(database=os.environ.get('NEO4J_DATABASE', 'neo4j'), default_access_mode='READ') as session:
            for name, relation, start_type, end_type, source in specifications:
                candidates = [e for e in edges if e['type'] == relation
                              and nodes[e['start_id']]['type'] == start_type
                              and (end_type is None or nodes[e['end_id']]['type'] == end_type)
                              and (source is None or nodes[e['end_id']]['p'].get('source') == source)]
                if not candidates:
                    results.append({'case': name, 'status': 'failed', 'reason': 'No frozen example found'})
                    continue
                # Deterministic selection with a preference for an identifiable supplement example.
                def priority(e):
                    p = nodes[e['start_id']]['p']
                    title = str(p.get('display_title', p.get('original_name', ''))).casefold()
                    return (0 if any(x in title for x in ('melatonin', 'creatine', 'magnesium')) else 1, e['start_id'])
                anchor = min(candidates, key=priority)['start_id']
                expected = {e['id']: e for e in candidates if e['start_id'] == anchor}
                target = ':' + end_type if end_type else ''
                query = (f'MATCH (a:{start_type} {{id: $node_id}})-[r:{relation}]->(b{target}) '
                         + ('WHERE b.source_source = $source ' if source else '')
                         + 'RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, '
                           'r.confidence AS confidence, r.evidence_ids AS evidence_ids, '
                           'b.properties_json AS target_json ORDER BY edge_id')
                params = {'node_id': anchor}
                if source: params['source'] = source
                actual = [dict(r) for r in session.run(query, **params)]
                errors = []
                if len(actual) != len(expected) or {r['edge_id'] for r in actual} != set(expected):
                    errors.append('Relationship IDs/count differ from frozen graph')
                for r in actual:
                    e = expected.get(r['edge_id'])
                    if not e: continue
                    if (r['start_id'], r['end_id']) != (e['start_id'], e['end_id']): errors.append('Endpoint mismatch')
                    if r['confidence'] != e['confidence']: errors.append('Confidence mismatch')
                    if r['evidence_ids'] != json.loads(e['evidence_ids']): errors.append('Evidence IDs mismatch')
                    if r['target_json'] != nodes[e['end_id']]['properties_json']: errors.append('Source properties mismatch')
                examples = []
                for r in actual[:2]:
                    p = json.loads(r['target_json']); orig = p.get('original_fields', {})
                    examples.append({'id': r['end_id'], 'confidence': r['confidence'],
                                     'evidence_ids': r['evidence_ids'],
                                     'name': p.get('display_title', p.get('original_name', p.get('display_name'))),
                                     'review_state': p.get('review_state'), 'clinical_approval': p.get('clinical_approval'),
                                     'text_preview': str(orig.get('claim_text', orig.get('text', '')))[:250]})
                results.append({'case': name, 'status': 'passed' if not errors else 'failed',
                                'expected_rows': len(expected), 'returned_rows': len(actual),
                                'query': query, 'parameters': params, 'errors': errors, 'examples': examples})
                print(name + ': ' + results[-1]['status'], flush=True)
            query = 'MATCH (n:SupplementRxEntity {id: $node_id}) RETURN n.id AS id'
            missing = '__supplementrx_deliberately_missing_query_test__'
            assert missing not in nodes
            actual = list(session.run(query, node_id=missing))
            results.append({'case': 'Missing ID returns no rows', 'status': 'passed' if not actual else 'failed',
                            'query': query, 'parameters': {'node_id': missing}, 'returned_rows': len(actual)})
    report = {'status': 'passed' if all(r['status']=='passed' for r in results) else 'failed',
              'graph': str(graph.relative_to(ROOT)), 'mode': 'read_only', 'cases': results,
              'scope': 'Representative graph queries compared with frozen edges, endpoints, source JSON, evidence IDs and confidence. Not MedCPT integration, retrieval evaluation or clinical approval.'}
    (ROOT/'reports/neo4j_query_tests.json').write_text(json.dumps(report, indent=2)+'\n')
    lines = ['// Read-only examples. In Aura Query, run each :param command, then its query separately.']
    for r in results:
        lines.extend(['', '// '+r['case']])
        for k,v in r.get('parameters',{}).items(): lines.append(':param '+k+' => '+json.dumps(v))
        lines.append(r.get('query','')+';')
    (ROOT/'reports/neo4j_query_examples.cypher').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'status': report['status'], 'cases': len(results), 'report': 'reports/neo4j_query_tests.json'}))
    if report['status'] != 'passed': raise SystemExit(1)


if __name__ == '__main__':
    main()
