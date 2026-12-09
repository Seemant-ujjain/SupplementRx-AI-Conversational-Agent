"""API checks that do not load MedCPT or contact Neo4j."""
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import app, hit_payload, json_safe
from backend.graph.client import check_node_id


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self._env = {name: os.environ.pop(name, None) for name in
                     ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD")}

    def tearDown(self):
        for name, value in self._env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn("Supplement", response.text)
        self.assertIn("/v1/search", response.text)

    def test_health_without_indexes(self):
        with TemporaryDirectory() as directory, patch("backend.app.ROOT", Path(directory)):
            response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "ok")
        self.assertFalse(body["search"]["ready"])
        self.assertFalse(body["graph"]["configured"])

    def test_search_requires_a_query(self):
        response = self.client.post("/v1/search", json={"query": "   "})
        self.assertEqual(response.status_code, 422)

    def test_search_rejects_unknown_sources(self):
        response = self.client.post("/v1/search", json={"query": "melatonin", "sources": ["pubmed"]})
        self.assertEqual(response.status_code, 422)

    def test_search_is_unavailable_until_indexes_exist(self):
        with TemporaryDirectory() as directory, patch("backend.app.ROOT", Path(directory)):
            response = self.client.post("/v1/search", json={"query": "melatonin for jet lag"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("setup.sh", response.json()["detail"])

    def test_search_response_keeps_graph_ids_separate_from_chunk_ids(self):
        class Dummy:
            def search(self, query, mode, sources, k, rerank):
                return {"natmed": [{
                    "chunk": {
                        "context": "Melatonin | effectiveness | Jet lag",
                        "index_text": "Melatonin may help jet lag.",
                        "chunk_id": "passage:abc#p0",
                        "kg_node_id": "passage:abc",
                        "parent_node_id": "monograph:melatonin",
                        "linked_node_ids": ["claim:1"],
                        "evidence_ids": ["graph_evidence:1"],
                        "flags": {"heading_from_pending_claim"},
                        "review_status": {"state": "pending"},
                    },
                    "ranks": {"hybrid": (1, 0.2)},
                    "rerank": 12.4,
                    "same_text": [],
                }]}

        with patch("backend.app.get_searcher", return_value=Dummy()):
            response = self.client.post("/v1/search", json={"query": "melatonin for jet lag", "sources": ["natmed"]})
        self.assertEqual(response.status_code, 200, response.text)
        hit = response.json()["results"]["natmed"][0]
        self.assertEqual(hit["chunk_id"], "passage:abc#p0")
        self.assertEqual(hit["kg_node_id"], "passage:abc")
        self.assertEqual(hit["match"], "strong")
        self.assertEqual(hit["flags"], ["heading_from_pending_claim"])
        self.assertIn("does not generate an answer", response.json()["disclaimer"])

    def test_graph_rejects_chunk_ids(self):
        with self.assertRaises(ValueError):
            check_node_id("passage:abc#p0")
        response = self.client.get("/v1/graph/node", params={"id": "passage:abc#p0"})
        self.assertEqual(response.status_code, 400)

    def test_graph_reports_missing_configuration(self):
        response = self.client.get("/v1/graph/node", params={"id": "passage:abc"})
        self.assertEqual(response.status_code, 503)

    def test_hit_payload_serializes_sets(self):
        payload = json_safe(hit_payload("dsld", {
            "chunk": {"chunk_id": "a#p0", "kg_node_id": "a", "flags": {"off_market"}, "extra": {"n": 1}},
            "ranks": {}, "rerank": -1, "same_text": [],
        }))
        self.assertEqual(payload["flags"], ["off_market"])
        self.assertEqual(payload["match"], "weak")


if __name__ == "__main__":
    unittest.main()
