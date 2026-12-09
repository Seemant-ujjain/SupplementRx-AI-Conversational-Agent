"""Read-only Neo4j lookups by graph node id.

A search chunk id such as ``...#p0`` is not a graph node. Callers pass ``kg_node_id``
(and, when needed, ``parent_node_id`` or ``linked_node_ids``).
"""
import json
import os
import re
import threading

NODE_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_:-]{0,240}$")
MAX_NEIGHBORS = 50

_driver = None
_lock = threading.Lock()


def configured():
    return all(os.environ.get(name) for name in ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD"))


def check_node_id(node_id):
    if not isinstance(node_id, str) or "#" in node_id or not NODE_ID.fullmatch(node_id):
        raise ValueError(
            "Pass a graph node id (kg_node_id, parent_node_id, or linked_node_ids). "
            "A chunk id containing # is not a graph node."
        )


def _trust_public_cas():
    """Use certifi's CA bundle when this Python has no system certificate file.

    Verification stays on. neo4j+s does not accept a custom trust setting, so the
    bundle is selected through SSL_CERT_FILE before the driver connects.
    """
    if os.environ.get("SSL_CERT_FILE"):
        return
    try:
        import certifi
    except ImportError:
        return
    os.environ["SSL_CERT_FILE"] = certifi.where()


def _driver_instance():
    global _driver
    if not configured():
        raise RuntimeError("Neo4j is not configured. Set NEO4J_URI, NEO4J_USERNAME, and NEO4J_PASSWORD.")
    with _lock:
        if _driver is None:
            from neo4j import GraphDatabase
            _trust_public_cas()
            _driver = GraphDatabase.driver(
                os.environ["NEO4J_URI"],
                auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
            )
    return _driver


def lookup(node_id, limit=25):
    """Return the node and a bounded set of relationships, or None when the id is absent."""
    check_node_id(node_id)
    limit = max(1, min(int(limit), MAX_NEIGHBORS))
    driver = _driver_instance()
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    with driver.session(database=database, default_access_mode="READ") as session:
        row = session.run(
            "MATCH (n:SupplementRxEntity {id: $id}) "
            "RETURN n.id AS id, n.kg_type AS kg_type, n.kg_snapshot AS kg_snapshot, "
            "n.evidence_ids AS evidence_ids, n.source_review_state AS review_state, "
            "n.source_clinical_approval AS clinical_approval, n.properties_json AS properties_json",
            id=node_id,
        ).single()
        if row is None:
            return None
        neighbors = session.run(
            "MATCH (n:SupplementRxEntity {id: $id})-[r]-(m:SupplementRxEntity) "
            "RETURN CASE WHEN startNode(r) = n THEN 'out' ELSE 'in' END AS direction, "
            "type(r) AS relationship_type, r.id AS relationship_id, r.confidence AS confidence, "
            "r.mapping_id AS mapping_id, r.evidence_ids AS evidence_ids, "
            "m.id AS other_id, m.kg_type AS other_type "
            "ORDER BY relationship_type, relationship_id LIMIT $limit",
            id=node_id, limit=limit,
        )
        links = [dict(record) for record in neighbors]
    properties = row["properties_json"]
    if isinstance(properties, str):
        properties = json.loads(properties)
    return {
        "id": row["id"],
        "kg_type": row["kg_type"],
        "kg_snapshot": row["kg_snapshot"],
        "evidence_ids": list(row["evidence_ids"] or []),
        "review_state": row["review_state"],
        "clinical_approval": row["clinical_approval"],
        "properties": properties,
        "relationships": links,
        "relationship_limit": limit,
    }
