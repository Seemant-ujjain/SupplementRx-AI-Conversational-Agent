import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from neo4j_kg import identifier, properties, write_batch, validate_remote


class ImportTests(unittest.TestCase):
    def test_lossless_json_and_reserved_ids(self):
        original = {'id': 'upstream', 'confidence': None, 'clinical_approval': False,
                    'dose': {'value': None}, 'mixed': [1, 'g'], 'nulls': [None],
                    'empty': [], 'names': ['a', 'b'], 'large': 2**80}
        row = {'id': 'graph-id', 'type': 'ClinicalClaim', 'properties_json': json.dumps(original),
               'evidence_ids': '["ev1"]', 'confidence': '', 'mapping_id': ''}
        p = properties(row, 'snapshot')
        self.assertEqual(json.loads(p['properties_json']), original)
        self.assertEqual(p['id'], 'graph-id')
        self.assertEqual(p['source_id'], 'upstream')
        self.assertIs(p['source_clinical_approval'], False)
        for key in ('confidence', 'dose', 'mixed', 'nulls', 'empty', 'large'):
            self.assertNotIn('source_' + key, p)
        self.assertEqual(p['source_names'], ['a', 'b'])
        self.assertEqual(p['confidence'], '')

    def test_schema_injection_rejected(self):
        with self.assertRaises(ValueError):
            identifier('Bad` DELETE n')

    def test_missing_endpoints_abort_transaction(self):
        class Result:
            def single(self): return {'n': 0}
        class Tx:
            def run(self, *args, **kwargs): return Result()
        with self.assertRaises(ValueError):
            write_batch(Tx(), 'query', [{'id': 'edge'}])

    def test_remote_checks_detect_changed_properties(self):
        class Result(list):
            def single(self): return self[0]
        class Session:
            def run(self, query, **kwargs):
                if 'count(' in query: return Result([{'n': 0}])
                if 'labels(n)' in query:
                    return Result([{'p': {'id': 'n', 'source_clinical_approval': True},
                                    'labels': ['SupplementRxEntity', 'ClinicalClaim']}])
                return Result()
        nodes = [{'id': 'n', 'type': 'ClinicalClaim',
                  'props': {'id': 'n', 'source_clinical_approval': False}}]
        with self.assertRaisesRegex(ValueError, 'properties differ'):
            validate_remote(Session(), nodes, [], 's')


if __name__ == '__main__':
    unittest.main()
