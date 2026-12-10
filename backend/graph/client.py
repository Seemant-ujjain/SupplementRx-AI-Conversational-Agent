"""Read-only Neo4j lookups by graph node id.

A search chunk id such as ``...#p0`` is not a graph node. Callers pass ``kg_node_id``
(and, when needed, ``parent_node_id`` or ``linked_node_ids``).
"""
import json
import math
import os
import re
import ssl
import threading
from urllib.parse import quote, urlsplit

NODE_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_:-]{0,240}$")
MAX_NEIGHBORS = 50
MAX_CHAT_NODES = 24
CHAT_NEIGHBORS = 8
CHAT_RELATIONSHIPS = (
    "ABOUT_OCCURRENCE", "ABOUT_SUBJECT", "DECLARES_OCCURRENCE", "DECLARES_SERVING",
    "DENOTES_CONCEPT", "EXACT_MATERIAL_MATCH", "EXCERPT_OF", "HAS_ASSERTION",
    "HAS_PENDING_CLAIM", "HAS_REFERENCE_DOCUMENT", "HAS_SERVING_BASIS",
    "HAS_SOURCE_TOPIC", "HAS_SUBJECT", "PASSAGE_OF", "SUPPORTED_BY_EXCERPT",
)

_driver = None
_http_client = None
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
                connection_timeout=5,
                connection_acquisition_timeout=8,
            )
    return _driver


def close():
    global _driver, _http_client
    with _lock:
        for client in (_driver, _http_client):
            if client is not None:
                client.close()
        _driver = _http_client = None


def _aura_https_url(uri, database, transport):
    if transport not in {"auto", "https", "bolt"}:
        raise RuntimeError("NEO4J_TRANSPORT must be auto, https, or bolt.")
    if transport == "bolt":
        return None
    parsed = urlsplit(uri)
    host = parsed.hostname or ""
    is_aura = parsed.scheme in {"neo4j+s", "bolt+s", "https"} and host.endswith(".neo4j.io")
    if not is_aura:
        if transport == "https":
            raise RuntimeError("HTTPS graph transport requires an encrypted Neo4j Aura URI.")
        return None
    return f"https://{host}/db/{quote(database, safe='')}/query/v2"


def _read_https(url, query, parameters):
    import certifi
    import httpx

    global _http_client
    with _lock:
        if _http_client is None:
            tls = ssl.create_default_context()
            tls.load_verify_locations(cafile=certifi.where())
            _http_client = httpx.Client(
                verify=tls,
                timeout=httpx.Timeout(12.0, connect=5.0),
                follow_redirects=False,
            )
        client = _http_client
    response = client.post(
        url,
        auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
        json={"statement": query, "parameters": parameters, "accessMode": "Read", "maxExecutionTime": 8},
    )
    if not response.is_success:
        raise RuntimeError("Aura Query API rejected the graph request.")
    body = response.json()
    if body.get("errors") or body.get("queryType") not in (None, "r"):
        raise RuntimeError("Aura Query API could not run the read query.")
    data = body["data"]
    return [dict(zip(data["fields"], row, strict=True)) for row in data["values"]]


def _read(query, **parameters):
    if not configured():
        raise RuntimeError("Neo4j is not configured.")
    database = os.environ.get("NEO4J_DATABASE", "neo4j")
    url = _aura_https_url(os.environ["NEO4J_URI"], database, os.environ.get("NEO4J_TRANSPORT", "auto"))
    if url:
        return _read_https(url, query, parameters)

    from neo4j import Query

    with _driver_instance().session(database=database, default_access_mode="READ") as session:
        return [dict(record) for record in session.run(Query(query, timeout=8), **parameters)]


def lookup(node_id, limit=25):
    """Return the node and a bounded set of relationships, or None when the id is absent."""
    check_node_id(node_id)
    limit = max(1, min(int(limit), MAX_NEIGHBORS))
    rows = _read(
        "MATCH (n:SupplementRxEntity {id: $id}) "
        "RETURN n.id AS id, n.kg_type AS kg_type, n.kg_snapshot AS kg_snapshot, "
        "n.evidence_ids AS evidence_ids, n.source_review_state AS review_state, "
        "n.source_clinical_approval AS clinical_approval, n.properties_json AS properties_json",
        id=node_id,
    )
    if not rows:
        return None
    row = rows[0]
    links = _read(
        "MATCH (n:SupplementRxEntity {id: $id})-[r]-(m:SupplementRxEntity) "
        "RETURN CASE WHEN startNode(r) = n THEN 'out' ELSE 'in' END AS direction, "
        "type(r) AS relationship_type, r.id AS relationship_id, r.confidence AS confidence, "
        "r.mapping_id AS mapping_id, r.evidence_ids AS evidence_ids, "
        "m.id AS other_id, m.kg_type AS other_type "
        "ORDER BY relationship_type, relationship_id LIMIT $limit",
        id=node_id, limit=limit,
    )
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


CHAT_CONTEXT_QUERY = """
UNWIND $node_ids AS id
MATCH (n:SupplementRxEntity {id: id, kg_snapshot: $snapshot})
CALL (n) {
    MATCH (n)-[r]-(m:SupplementRxEntity {kg_snapshot: $snapshot})
    WHERE type(r) IN $edge_types
    WITH n, r, m
    ORDER BY CASE type(r) WHEN 'DECLARES_SERVING' THEN 0 WHEN 'HAS_SERVING_BASIS' THEN 1 ELSE 2 END,
             type(r), r.id
    LIMIT $limit
    RETURN collect({
        relationship_type: type(r),
        direction: CASE WHEN startNode(r) = n THEN 'out' ELSE 'in' END,
        other_id: m.id,
        other_type: m.kg_type,
        confidence: r.confidence,
        evidence_ids: coalesce(r.evidence_ids, []),
        title: coalesce(m.source_display_title, m.source_display_name, m.source_name, m.source_original_name),
        scope: coalesce(m.source_scope, m.source_identity_scope),
        review_state: m.source_review_state,
        clinical_approval: m.source_clinical_approval,
        clinical_json: CASE WHEN m.kg_type = 'ClinicalClaim' THEN m.properties_json END,
        serving_json: CASE WHEN m.kg_type = 'Serving' THEN m.properties_json END
    }) AS relationships
}
RETURN n.id AS id, n.kg_type AS kg_type, n.kg_snapshot AS kg_snapshot,
       coalesce(n.evidence_ids, []) AS evidence_ids, n.source_review_state AS review_state,
       n.source_clinical_approval AS clinical_approval,
       coalesce(n.source_display_title, n.source_display_name, n.source_name, n.source_original_name) AS title,
       coalesce(n.source_scope, n.source_identity_scope) AS scope,
       CASE WHEN n.kg_type = 'ClinicalClaim' THEN n.properties_json END AS clinical_json,
       CASE WHEN n.kg_type = 'Serving' THEN n.properties_json END AS serving_json,
       relationships
"""


def _project_clinical_fields(record):
    original = record.pop("clinical_json", None)
    if original is None:
        return
    fields = json.loads(original)["original_fields"]
    excerpt = (fields.get("source") or {}).get("excerpt")
    if isinstance(excerpt, str) and excerpt == fields.get("claim_text"):
        record["source_context"] = excerpt[:16000]
    interaction = fields.get("interaction") or {}
    ingredient = fields.get("ingredient") or {}
    projection = {
        key: fields.get(key)
        for key in ("claim_type", "indication", "adverse_effect_category", "effectiveness_rating", "safety_rating", "population")
    }
    projection.update(
        ingredient_name=ingredient.get("name"),
        ingredient_formulation=ingredient.get("formulation"),
        ingredient_strain=ingredient.get("strain"),
        interaction_partner=interaction.get("partner"),
        interaction_status=interaction.get("occurrence"),
        interaction_severity=interaction.get("severity"),
        interaction_rating=interaction.get("rating"),
    )
    record["clinical_fields"] = {
        key: value for key, value in projection.items()
        if isinstance(value, str) and 0 < len(value) <= 250
    }


def _project_serving_fields(record):
    original = record.pop("serving_json", None)
    if original is None:
        return
    attributes = json.loads(original)["attributes"]
    projected = {}
    for key in ("minQuantity", "maxQuantity"):
        quantity = attributes.get(key)
        if type(quantity) in (int, float) and math.isfinite(quantity) and quantity >= 0:
            projected[key] = quantity
    unit = attributes.get("unit")
    if isinstance(unit, str) and 0 < len(unit) <= 80:
        projected["unit"] = unit
    if isinstance(attributes.get("inSFB"), bool):
        projected["inSFB"] = attributes["inSFB"]
    record["serving_fields"] = projected


def chat_context(node_ids, snapshot):
    """Return version-matched fields and bounded source context for local display."""
    if not isinstance(snapshot, str) or not re.fullmatch(r"[0-9a-f]{64}", snapshot):
        raise ValueError("A frozen graph snapshot SHA-256 is required.")
    ids = list(dict.fromkeys(node_ids))[:MAX_CHAT_NODES]
    for node_id in ids:
        check_node_id(node_id)
    if not ids:
        return {}
    rows = _read(
        CHAT_CONTEXT_QUERY, node_ids=ids, snapshot=snapshot,
        edge_types=list(CHAT_RELATIONSHIPS), limit=CHAT_NEIGHBORS,
    )
    for row in rows:
        for item in (row, *row["relationships"]):
            _project_clinical_fields(item)
            _project_serving_fields(item)
    return {row["id"]: row for row in rows}
