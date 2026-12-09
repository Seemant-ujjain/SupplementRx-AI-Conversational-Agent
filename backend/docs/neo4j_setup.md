# Neo4j integration

Status (December 8, 2026): AuraDB connection, import and remote validation completed. All 35,998 nodes and 74,122 relationships match the frozen export. Thirteen representative read-only query tests passed. The local chat backend uses the same instance for read-only evidence lookups.

## Setup

From the repository root, install the driver into the existing Python 3.12 search environment:

```sh
uv pip install --python backend/supplementsrx_env/bin/python -r backend/requirements-neo4j.txt
```

At the repository root, copy `.env.example` to `.env` only if `.env` does not exist; otherwise edit the existing file. Obtain authorized connection credentials from the instance administrator and enter the supplied URI, username and password locally. Do not assume the username is `neo4j`. Never commit credentials. Environment variables override `.env`; use the encrypted `neo4j+s://` URI and the actual database name (default `neo4j`). Console invitations and Python database credentials are separate access mechanisms.

## Connect to the existing team database

No reimport is needed. From the project root:

```sh
backend/supplementsrx_env/bin/python backend/scripts/neo4j_kg.py connect
backend/supplementsrx_env/bin/python backend/scripts/test_neo4j_queries.py
```

The first command should return `status: connected` and `writes: false`. The second runs 13 read-only graph tests, compares results with the local frozen export, and refreshes the query report/examples. It does not run MedCPT, FAISS or the LLM.

These maintenance commands use the Neo4j Bolt driver. The chat backend also supports the Aura HTTPS Query API when Bolt routing is unavailable. See the [local app instructions](../../README.md#run-the-chat-app-locally) to start the backend and verify it against the populated instance.

For Python 3.13 installed from python.org on macOS, a certificate verification failure may be resolved by running `/Applications/Python 3.13/Install Certificates.command`, then retrying. Keep certificate verification enabled; persistent failures require checking the local trust/network configuration.

## Import or rebuild — instance administrator only

From the project root, using that environment:

```sh
backend/supplementsrx_env/bin/python backend/scripts/neo4j_kg.py plan --report backend/reports/neo4j_import_plan.json
backend/supplementsrx_env/bin/python backend/scripts/neo4j_kg.py connect
backend/supplementsrx_env/bin/python backend/scripts/neo4j_kg.py import --report backend/reports/neo4j_import_result.json
backend/supplementsrx_env/bin/python backend/scripts/neo4j_kg.py validate --report backend/reports/neo4j_validation.json
```

- `plan` is offline, uses only the standard library, and validates the frozen source package and evidence before producing an import plan.
- `connect` makes a read-only connection test. It does not import anything.
- `import` writes to the configured database. Use a dedicated empty instance. Only this exact snapshot's partial import is allowed on rerun; foreign data causes a refusal. Never run two importers concurrently. Nodes/edges use stable IDs and MERGE for sequential retries, with transactions of 100 records by default. A failure can leave completed batches; rerun to finish. No deletion or automatic rollback of earlier batches occurs.
- After import, validation reads back every node and relationship to check all imported properties, labels, IDs, endpoints and counts. `validate` can repeat this read-only check independently.

## Storage and semantics

- The frozen CSV/JSONL files are unchanged. The importer loads the graph identified by `reports/kg_handoff_file_list.json` and validates the package and frozen manifest; `schemas/current_kg_reference.json` describes the same snapshot.
- Each node gets its original type label plus the technical `SupplementRxEntity` label for a global ID constraint. This adds no nodes or domain relationship types.
- `id` is the exported graph ID; `kg_snapshot` is the manifest SHA-256; `kg_type` is the original type.
- `properties_json` preserves the original JSON text, including nested objects, empty lists and explicit nulls. Native scalar and nonempty homogeneous-list fields are additionally exposed with `source_` prefixes. E.g. `source_review_state`, `source_clinical_approval`. Prefixing prevents upstream IDs overwriting graph IDs. Nested fields are decoded from `properties_json` by the application; this initial import does not flatten them.
- Relationship CSV `confidence` and `mapping_id` are preserved separately, including empty strings. No new confidence decisions or clinical approvals are made.
- `evidence_ids` remain a list pointing to local `provenance/evidence.jsonl`. Source documents and evidence-pointer records are NOT uploaded as extra nodes. The application still needs the handoff files to resolve those pointers. This database is not a standalone copy of the entire evidence package.
- Payload size in the plan is not an estimate of final Neo4j storage. Check actual storage after import before assuming the Free tier fits.
- No embeddings, indexes, retrieval code or raw data are changed. The snapshot guard deliberately refuses importing a future version over this one; updates need a separate migration plan.

## Initial read-only queries

```cypher
MATCH (n:SupplementRxEntity)
RETURN n.kg_type AS node_type, count(*) AS count ORDER BY node_type;
```

```cypher
MATCH ()-[r]->()
RETURN type(r) AS relationship_type, count(*) AS count ORDER BY relationship_type;
```

```cypher
MATCH (n:ClinicalClaim)
RETURN n.id, n.source_review_state, n.source_clinical_approval,
       n.evidence_ids, n.properties_json LIMIT 3;
```

```cypher
MATCH (p:ProductLabel)-[r]->(linked)
RETURN p.id, type(r), linked.id, r.evidence_ids LIMIT 10;
```

Structural and source consistency checks establish graph integrity. Claim review status remains available in the API.

## Test evidence and next owner

- [Import report](../reports/neo4j_import_result.json): every imported node/relationship checked against the frozen export, including original JSON and evidence IDs.
- [Node completeness](../reports/neo4j_node_completeness.json): all 35,998 nodes are nonempty; no missing IDs/types/evidence IDs or invalid/entirely empty source JSON. Individual missing fields are not import failures or clinical completeness guarantees.
- [Query report](../reports/neo4j_query_tests.json) and [copyable queries](../reports/neo4j_query_examples.cypher): DSLD ingredients/servings/statements; NatMed claims/excerpts/passages; terminology mappings; Reddit sources/replies/threads; missing-ID behavior. In Aura Query, run each `:param` command separately before its associated query.
- The chat backend uses each search chunk's `kg_node_id` and applicable `parent_node_id` / `linked_node_ids` to look up Neo4j's `id` property with bounded, parameterized reads. A derived `chunk_id` such as `...#p0` identifies a text chunk.
- Search models and generated indexes remain local/Git-ignored: share them through an agreed artifact channel or rebuild them using the search setup. The database does not contain embeddings. Existing search compatibility and duplicate-collapsing issues still need resolution; these graph tests do not validate search behavior.
- The local app combines search, graph context, and ASU model access. Its end-to-end clinical evaluation remains future work.
