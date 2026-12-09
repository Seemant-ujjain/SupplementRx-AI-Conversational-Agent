"""Tests for Aura transport selection and citation-safe graph context."""

import json
import unittest
from unittest.mock import patch

from backend.graph import client


class GraphChatTests(unittest.TestCase):
    def test_auto_uses_aura_https_with_explicit_database(self):
        self.assertEqual(
            client._aura_https_url("neo4j+s://example.databases.neo4j.io:7687", "app/data", "auto"),
            "https://example.databases.neo4j.io/db/app%2Fdata/query/v2",
        )
        self.assertIsNone(client._aura_https_url("bolt://localhost:7687", "neo4j", "auto"))
        self.assertIsNone(client._aura_https_url("neo4j+s://example.databases.neo4j.io", "neo4j", "bolt"))
        with self.assertRaises(RuntimeError):
            client._aura_https_url("neo4j+s://example.neo4j.io.invalid", "neo4j", "https")

    def test_batch_passes_stable_ids_and_projects_only_allowed_claim_fields(self):
        claim = {
            "id": "claim:one",
            "clinical_json": json.dumps({
                "original_fields": {
                    "claim_type": "interaction",
                    "claim_text": "Licensed text stays local.",
                    "interaction": {"partner": "Example drug", "occurrence": "possible"},
                },
            }),
            "relationships": [],
        }
        snapshot = "a" * 64
        with patch.object(client, "_read", return_value=[claim]) as read:
            result = client.chat_context(["claim:one", "claim:one"], snapshot)
        self.assertEqual(read.call_args.kwargs["node_ids"], ["claim:one"])
        self.assertEqual(read.call_args.kwargs["snapshot"], snapshot)
        self.assertEqual(read.call_args.kwargs["limit"], client.CHAT_NEIGHBORS)
        self.assertEqual(result["claim:one"]["clinical_fields"], {
            "claim_type": "interaction",
            "interaction_partner": "Example drug",
            "interaction_status": "possible",
        })
        self.assertNotIn("clinical_json", result["claim:one"])

    def test_rejects_chunk_ids_and_missing_snapshot_before_graph_connection(self):
        with patch.object(client, "_read") as read:
            with self.assertRaises(ValueError):
                client.chat_context(["claim:one#p0"], "a" * 64)
            with self.assertRaises(ValueError):
                client.chat_context(["claim:one"], "")
        read.assert_not_called()

    def test_serving_projection_leaves_daily_dosing_out(self):
        serving = {
            "serving_json": json.dumps({"attributes": {
                "minQuantity": 2,
                "maxQuantity": 2,
                "unit": "Capsule(s)",
                "inSFB": True,
                "maxDailyServings": 8,
            }}),
        }
        row = {"id": "label:one", "relationships": [serving]}
        with patch.object(client, "_read", return_value=[row]):
            result = client.chat_context(["label:one"], "a" * 64)
        relations = result["label:one"]["relationships"]
        self.assertEqual(relations, [{"serving_fields": {
            "minQuantity": 2, "maxQuantity": 2, "unit": "Capsule(s)", "inSFB": True,
        }}])
