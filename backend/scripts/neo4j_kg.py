"""Import the frozen KG; default plan mode is offline and does not need credentials."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re

from validate_kg_handoff import validate as validate_source

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    require(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', value), 'Invalid schema identifier')
    return '`' + value + '`'


def native(value):
    if type(value) in (str, bool):
        return True
    if type(value) is int:
        return -(2**63) <= value < 2**63
    if type(value) is float:
        return math.isfinite(value)
    if isinstance(value, list):
        return bool(value) and type(value[0]) in (str, bool, int, float) and all(
            type(v) is type(value[0]) and native(v) for v in value)
    return False


def properties(row, snapshot):
    """Keep exact source JSON, including nulls; prefix query fields to prevent collisions."""
    original = json.loads(row['properties_json'])
    props = {'id': row['id'], 'kg_snapshot': snapshot, 'kg_type': row['type'],
             'properties_json': row['properties_json'],
             'evidence_ids': json.loads(row['evidence_ids'])}
    for key, value in original.items():
        if native(value):
            props['source_' + key] = value
    for key in ('mapping_id', 'confidence'):
        if key in row:
            props[key] = row[key]  # Preserve CSV empty-string semantics exactly.
    return props


def load_graph():
    audit = validate_source(ROOT)
    graph = ROOT / audit['graph']
    snapshot = hashlib.sha256((graph / 'manifest.json').read_bytes()).hexdigest()
    csv.field_size_limit(10000000)
    def rows(path):
        with path.open(newline='', encoding='utf-8') as handle:
            result = list(csv.DictReader(handle))
        for row in result:
            identifier(row['type'])
            row['props'] = properties(row, snapshot)
        return result
    nodes = [r for f in sorted((graph / 'nodes').glob('*.csv')) for r in rows(f)]
    edges = rows(graph / 'relationships/relationships.csv')
    plan = dict(audit, snapshot=snapshot, mode='offline_plan',
                node_types=dict(Counter(n['type'] for n in nodes)),
                relationship_types=dict(Counter(e['type'] for e in edges)),
                property_payload_bytes=sum(len(json.dumps(r['props'], ensure_ascii=False).encode())
                                           for r in nodes + edges),
                storage_note='Payload bytes are not Neo4j disk usage; indexes and database overhead differ.',
                provenance='Evidence IDs resolve against the unchanged local provenance/evidence.jsonl; no added evidence nodes.')
    return nodes, edges, plan


def batches(rows, size):
    groups = defaultdict(list)
    for row in rows:
        groups[row['type']].append(row)
    for kind, group in sorted(groups.items()):
        for start in range(0, len(group), size):
            yield kind, group[start:start + size]


def check_target(session, snapshot):
    # A dedicated empty database or a partial import of exactly this snapshot is required.
    n = session.run('MATCH (n) WHERE NOT (n:SupplementRxEntity) OR '
                    'n.kg_snapshot IS NULL OR n.kg_snapshot <> $s RETURN count(n) AS n', s=snapshot).single()['n']
    e = session.run('MATCH ()-[r]->() WHERE r.kg_snapshot IS NULL OR '
                    'r.kg_snapshot <> $s RETURN count(r) AS n', s=snapshot).single()['n']
    require(n == 0 and e == 0, 'Target contains foreign data or another snapshot; use a dedicated database.')


def write_batch(tx, query, rows):
    count = tx.run(query, rows=rows).single()['n']
    require(count == len(rows), 'Batch count mismatch (missing endpoints or duplicate IDs); transaction rolled back.')


def import_graph(session, nodes, edges, snapshot, size):
    check_target(session, snapshot)
    session.run('CREATE CONSTRAINT supplementrx_id IF NOT EXISTS '
                'FOR (n:SupplementRxEntity) REQUIRE n.id IS UNIQUE').consume()
    for kind, rows in batches(nodes, size):
        session.execute_write(write_batch,
            'UNWIND $rows AS row MERGE (n:SupplementRxEntity {id:row.id}) '
            f'SET n:{identifier(kind)} SET n = row.props RETURN count(n) AS n', rows)
    print('Nodes imported; importing relationships.', flush=True)
    for kind, rows in batches(edges, size):
        session.execute_write(write_batch,
            'UNWIND $rows AS row MATCH (a:SupplementRxEntity {id:row.start_id}) '
            'MATCH (b:SupplementRxEntity {id:row.end_id}) '
            f'MERGE (a)-[r:{identifier(kind)} {{id:row.id}}]->(b) '
            'SET r = row.props RETURN count(r) AS n', rows)
    # MERGE supports sequential retries; do not run concurrent importers.


def validate_remote(session, nodes, edges, snapshot):
    check_target(session, snapshot)
    expected = {r['id']: r for r in nodes}
    seen = set()
    for result in session.run('MATCH (n:SupplementRxEntity) RETURN properties(n) AS p, labels(n) AS labels'):
        p = dict(result['p']); key = p.get('id')
        require(key in expected and key not in seen, 'Unknown or duplicate remote node')
        row = expected[key]
        require(p == row['props'], 'Remote node properties differ: ' + key)
        require(set(result['labels']) == {'SupplementRxEntity', row['type']}, 'Node labels differ: ' + key)
        seen.add(key)
    require(len(seen) == len(expected), 'Remote node count mismatch')
    expected = {r['id']: r for r in edges}; seen = set()
    for result in session.run('MATCH (a)-[r]->(b) RETURN properties(r) AS p, type(r) AS t, a.id AS a, b.id AS b'):
        p = dict(result['p']); key = p.get('id')
        require(key in expected and key not in seen, 'Unknown or duplicate remote relationship')
        row = expected[key]
        require(p == row['props'], 'Remote relationship properties differ: ' + key)
        require((result['t'], result['a'], result['b']) ==
                (row['type'], row['start_id'], row['end_id']), 'Remote endpoints/type differ: ' + key)
        seen.add(key)
    require(len(seen) == len(expected), 'Remote relationship count mismatch')
    return {'status': 'passed', 'nodes': len(nodes), 'relationships': len(edges),
            'checks': 'All IDs, types, endpoints and imported properties compared to frozen export; not clinical approval.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['plan', 'connect', 'import', 'validate'], nargs='?', default='plan')
    parser.add_argument('--batch-size', type=int, default=100)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    require(1 <= args.batch_size <= 1000, 'Batch size must be 1..1000')
    if args.mode != 'connect':
        nodes, edges, report = load_graph()
    if args.mode != 'plan':
        from dotenv import load_dotenv
        from neo4j import GraphDatabase
        load_dotenv(ROOT.parent / '.env', override=False)
        uri = os.environ.get('NEO4J_URI', '')
        username = os.environ.get('NEO4J_USERNAME', '')
        password = os.environ.get('NEO4J_PASSWORD', '')
        require(uri.startswith('neo4j+s://') and username and password,
                'Set NEO4J_URI (neo4j+s://), NEO4J_USERNAME and NEO4J_PASSWORD in .env or environment.')
        with GraphDatabase.driver(uri, auth=(username, password)) as driver:
            driver.verify_connectivity()
            with driver.session(database=os.environ.get('NEO4J_DATABASE', 'neo4j')) as session:
                if args.mode == 'connect':
                    require(session.run('RETURN 1 AS ok').single()['ok'] == 1, 'Query failed')
                    report = {'status': 'connected', 'writes': False}
                else:
                    if args.mode == 'import':
                        import_graph(session, nodes, edges, report['snapshot'], args.batch_size)
                    report = dict(report, mode=args.mode,
                                  remote_validation=validate_remote(session, nodes, edges, report['snapshot']))
    if args.report:
        # Reports are derived artifacts; never overwrite graph/raw inputs.
        destination = args.report.resolve()
        require(destination.is_relative_to(ROOT / 'reports'), 'Reports must be written under reports/')
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
