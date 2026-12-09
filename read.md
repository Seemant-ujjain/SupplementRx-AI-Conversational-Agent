# SupplementRx AI

The POC graph is constructed for the ten supplement categories: Magnesium, Vitamin D, Ashwagandha, Melatonin, Omega-3, Vitamin B12, Iron, Turmeric, Probiotics and Creatine. It combines DSLD, PubChem, RxNorm, MeSH, NatMed and Reddit.

**Latest graph: [full-graph-concepts-v1-08c99550a0fa0f86aca9](data/graph/full-graph-concepts-v1-08c99550a0fa0f86aca9/).** It contains **35,998 nodes, 74,122 relationships, 16 node types and 33 relationship types**. It is imported and validated in Neo4j AuraDB; [keyword and semantic search](#search-the-evidence) is available locally. Connecting search to Neo4j context and conversational answering remains future work.

## Neo4j connection and import — completed

- **Imported and validated (December 8, 2026):** all 35,998 nodes and 74,122 relationships match the frozen export's IDs, types, endpoints and imported properties. [Import report](reports/neo4j_import_result.json).
- **Nonempty nodes:** all nodes have IDs, types, evidence IDs and nonempty source properties. Individual unknown fields remain preserved; 26,940 nodes have at least one empty/null top-level source field. [Completeness report](reports/neo4j_node_completeness.json).
- **Query tests:** 13 read-only cases passed across DSLD, NatMed, PubChem/RxNorm/MeSH, Reddit and missing-ID handling. These are graph-query checks, not clinical approval or end-to-end search evaluation. [Results](reports/neo4j_query_tests.json) · [Aura examples](reports/neo4j_query_examples.cypher).
- **Team access:** follow the [connection guide](docs/neo4j_setup.md); existing database users do not need to reimport. Credentials belong in a local, Git-ignored `.env`.
- **Still separate:** embeddings/FAISS/BM25 and evidence-pointer files remain local. Raw data, frozen KG and pending review states are unchanged. The backend team will connect search-result graph IDs to Neo4j and integrate the LLM.

## Search the evidence

**Steps for a new computer (macOS/Linux)**

1. Install Python 3.12 (macOS: `brew install python@3.12`). Have about 4 GB free.
2. Get the code:

   ```sh
   git clone https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent.git
   cd SupplementRx-AI-Conversational-Agent
   ```

   Already cloned? Run `git pull` inside the folder instead.
3. Set up once. This installs the libraries, prepares the text, downloads the MedCPT models (about 1.6 GB on disk) and builds the indexes. It took 12 minutes on an M4 Mac; expect longer without a GPU. It is safe to rerun if interrupted.

   ```sh
   ./setup.sh
   ```

4. Search:

   ```sh
   ./search
   ```

5. Check that it works: type `melatonin for jet lag`. The first NatMed result should be `Melatonin | effectiveness | Jet lag…` with a strong match. Type `:quit` to leave.

Other ways to search:

```sh
./search "can I take turmeric with warfarin"          # one question
./search "melatonin for jet lag" --source natmed -k 5 # one source, five results
./search --help                                       # every option
```

At the prompt: `:source natmed`, `:k 10`, `:full on`, `:compare`, `:scores on`, `:quit`.

- **What it does:** finds source text with BM25 and MedCPT + FAISS, merges them with Reciprocal Rank Fusion, then reorders with the MedCPT cross-encoder. NatMed, DSLD and Reddit are searched separately. It does not generate answers or check safety.
- **Match label:** strong (10 or more), moderate (0 to 10), weak (below 0). Rough guide to relevance only; it says nothing about medical truth and must not be used as a safety or abstention rule.
- **Important results can rank below the top 3.** Use `-k 10`. Safety checks should read every interaction in the graph instead of relying on top results.
- **After the graph or preparation code changes:** `rm -rf data/retrieval data/embeddings && ./setup.sh`. Both folders are generated, contain licensed NatMed text, and are git-ignored; do not commit them.
- **"Search is not set up on this computer yet":** run `./setup.sh`. **"Permission denied":** run `chmod +x search setup.sh backend`.
- **Windows (not tested):** use WSL and the steps above, or run these natively after step 2:

```bat
py -3.12 -m venv supplementsrx_env
supplementsrx_env\Scripts\python -m pip install -r requirements-search.txt
supplementsrx_env\Scripts\python scripts\prepare_indexing_inputs.py
supplementsrx_env\Scripts\python scripts\build_search_index.py
supplementsrx_env\Scripts\python scripts\search.py
```

Code: `scripts/prepare_indexing_inputs.py` and `scripts/prepare_terminology_lookup.py` (prepare text), `scripts/build_search_index.py` (indexes), `scripts/retrieval.py` (search methods), `scripts/search.py` (command line).

**Known limitations**

- The KG has no drug vocabulary (warfarin, metformin and the other drug names tried have no lookup entry), so drug matching for safety checks needs another source. Warnings are still findable as text.
- Headings come from claims still pending review, and many passages start or end mid-sentence. Read `prev_chunk_id` / `next_chunk_id` before quoting a rating.
- Reddit: usernames are redacted, but other personal details are possible. `topics_inherited` comes from the thread, so do not use it as a filter. Do not show Reddit permalinks to users.
- Many DSLD entries are off-market products (flagged, still searchable). Cite the label ID.
- AI agents reviewed examples from each source; no person has yet, and none of this is clinical review.

## Backend API

The local server is [FastAPI](https://github.com/fastapi/fastapi) (MIT license) with [Uvicorn](https://github.com/encode/uvicorn). The graph client is the open-source [Neo4j Python driver](https://github.com/neo4j/neo4j-python-driver). Nothing here is a paid API product. The process runs on the computer that starts it and listens on `127.0.0.1` only.

It returns source passages and graph records. It does not generate answers.

**Run it on a new computer**

```sh
git clone https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent.git
cd SupplementRx-AI-Conversational-Agent
python3 -m pip install -r requirements-api.txt
cp .env.example .env
# Put the team Neo4j URI, username, password, and database name in .env.
# Send those values separately. Do not commit .env.
./backend
```

Then open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). `GET /health` should show `"status": "ok"`.

- `GET /health` — whether the search indexes and Neo4j settings are present.
- `POST /v1/search` — body `{"query":"melatonin for jet lag","sources":["natmed"],"k":5}`. `mode` is `bm25`, `dense`, or `hybrid`. Results keep `chunk_id` separate from `kg_node_id`. This returns 503 until `./setup.sh` has built the indexes.
- `GET /v1/graph/node?id=<kg_node_id>` — the node and a bounded set of relationships. A chunk id containing `#` is rejected.

On macOS, if Python was installed from python.org and Neo4j fails with a certificate error, run that Python's `Install Certificates.command`, then start `./backend` again. Certificate checks stay enabled.

Set `"include_graph": true` on a search request to attach Neo4j records for each hit's `kg_node_id`, `parent_node_id`, and `linked_node_ids`.

## Files to use

| File/folder | Purpose |
|---|---|
| Latest graph `nodes/*.csv` | One file per node type |
| Latest graph `relationships/relationships.csv` | Directed links between stable node IDs |
| Latest graph `provenance/evidence.jsonl` | Source/decision evidence and file pointers |
| Latest graph `review/` | Mapping decisions, exclusions and unresolved issues |
| Latest graph manifests and validation report | Version, file integrity, lineage and validation |
| [Release records](data/graph/poc-concepts-release-v1-9250419f3c2fc93805f9/) | Freeze reference for this graph |
| [Current schema reference](schemas/current_kg_reference.json) | All node/relationship types, CSV columns, observed endpoint types and semantics |
| [Package inventory](reports/kg_handoff_file_list.json) / [path list](reports/kg_handoff_file_list.txt) | 479 data/schema files, about 500.5 MB, needed for the evidence-preserving handoff |
| Referenced `data/raw/` and `data/processed/` files | Resolve citations, original values, text spans and mapping decisions |

Keep relative paths intact. The 479-file inventory covers selected data and the current schema reference; this README, validator and inventory files are additional support files. Existing collection files on `main` are retained; not every existing repository file is part of the handoff inventory.

## Validate locally

From the repository root, using Python 3 and its standard library:

```sh
python3 scripts/validate_kg_handoff.py
```

The validator checks selected-file hashes, graph counts, unique IDs, endpoints, evidence references, **64,312 source pointers**, **1,269 claim excerpts**, and **2,923 field-support anchors**. It does not need the development virtual environment, earlier graph builds or exploratory notebooks.

Only `schemas/current_kg_reference.json` is included on `main`. The six historical processing/mapping specifications remain on `preprocessing-kg-schema`; their frozen lineage references are intentionally preserved.

The graph's `input_manifest.json` records historical build lineage. Some build-time inputs are intentionally excluded from this consumption package; rebuilding all stages requires the development branch. Structural/source-support validation is not clinical approval.

## Reading records

- Node columns: `id`, `type`, `properties_json`, `evidence_ids`.
- Relationships also contain `start_id`, `end_id`, `mapping_id` and `confidence`.
- In CSV files, parse `properties_json` and `evidence_ids` as JSON. In Neo4j, `properties_json` remains lossless JSON text, `evidence_ids` is a native list, and eligible simple source fields are exposed with `source_` prefixes. See the [import representation](docs/neo4j_setup.md#storage-and-semantics).
- Example: an Ashwagandha root-extract occurrence can `DENOTES_CONCEPT` the RxNorm root-extract concept (1309279). The occurrence retains KSM-66/withanolide details; the link does not assert exact material or branded-product equivalence.
- The graph preserves all 400 DSLD labels and 6,462 captured statements, including marketing/disclaimers, as attributed source text.

## Decisions and limitations

- Original values, unknowns, quantities, preparation qualifiers, provenance and source identities are preserved. Equivalent amounts or repeated names do not automatically merge products.
- Mapping confidence describes a specific relationship, not medical certainty. The latest revision added 34 general-concept mappings; it did not approve clinical claims.
- **Original mapping pool:** 4,145 pending and 48 excluded rows. **Additional contextual pool:** 282 pending and 21 excluded. These are candidate/occurrence rows, not unique ingredients. Historical discovery records remain unchanged; `review/general_concept_decisions.jsonl` contains updated dispositions.
- The 4,207 no-candidate lookup rows record original query outcomes; later discovery does not rewrite them. Missing graph links do not establish absence of a real-world relationship.
- All 1,269 NatMed annotations retain pending review and `clinical_approval=false`. Preserve original excerpts and qualifications when retrieving them.
- Topic navigation is not ingredient identity. Reddit direct mentions and inherited thread context remain distinct and are not clinical evidence.
- NatMed Fish Oil and Lactobacillus acidophilus monographs must not be generalized to every Omega-3 or probiotic product. NatMed is licensed material; retain existing private-access handling.
- PubChem, RxNorm and MeSH are separately collected terminology sources, not a downloaded UMLS Metathesaurus or implemented MetaMap pipeline.

## How the KG was built and checked

- **Audit and design:** audited structure/completeness, identifiers, duplicates/ambiguity, mapping quality and provenance across all six sources. Selected POC fields, then used **10 design questions** to define entity types, relationships and source mappings. Topics included quantities, effectiveness, safety/interactions, identity and user experiences. [Design questions and field coverage](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/notebooks/Schema_Design_and_Mapping.ipynb).
- **Normalization and deduplication:** standardized search names and supported mass representations while retaining originals, serving basis and unknowns. Similar records were grouped for review; equal amounts did not justify product merges (for example, 1,500 mg versus 1.5 g). [Normalization rules](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/schemas/dsld_normalization_batch_v1.json) · [Identity/deduplication rules](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/schemas/identity_deduplication_decisions_v1.json).
- **Graph semantics:** this is a property-graph export with typed relationships, source identifiers, qualifiers and provenance—not an RDF/OWL implementation. Terminology links, exact material matches and topic navigation have distinct meanings.
- **Retrieval checks after construction:** **42 development cases = 30 original + 12 additional**, covering label warnings, NatMed evidence and interpretation boundaries such as serving basis and identity scope. The additional cases became development data once used to tune rules. Revision v3 achieved 100% macro precision/recall where defined; six further diagnostic cases achieved 100% precision and 89.3% recall. These are small assistant-reviewed tests on the earlier statements graph, not independent clinical or LLM evaluations. [Original cases](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/data/evaluation/evaluation_cases_v1.json) · [Additional cases](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/data/evaluation/additional_evaluation_cases_v1.json) · [Results and limitations](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/data/evaluation/retrieval_v3_comparison/comparison.json).
- **Text audit:** captured NatMed/Reddit source-word coverage passed. Two NatMed passages and one Reddit passage exceeded the tested MedCPT 512-token limit; DSLD statements fit. Some claims and short comments need linked supporting context. Recheck lengths after selecting indexing templates; the KG was unchanged. [Audit findings](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/reports/retrieval_chunk_audit/Review.md).

## Validation performed

- **Design reviews:** checked question-to-field coverage, source-field mappings, entity/form distinctions and deduplication boundaries. Walked through representative conflicts and missing-context cases; these reviews were design acceptance criteria, not end-to-end tests. [Schema-design notebook](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/notebooks/Schema_Design_and_Mapping.ipynb).
- **Quantity and serving checks:** verified supported unit comparisons while retaining operators and serving basis; preserved unknowns and blocked calculations affected by conflicts or unsupported conversions. [DSLD audit specification](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/schemas/dsld_normalization_batch_v1.json).
- **Evidence and reference checks:** checked claim structure, monograph references, excerpt offsets and field-support spans; resolved evidence references and represented uncaptured targets explicitly. [Audit notebook](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/notebooks/Data_Audit_and_Preprocessing.ipynb).
- **Implementation checks:** verified unique IDs, valid endpoints, source hashes, preserved original values and reproducible outputs at the relevant build stages. The final mapping revision passed 233 tests; this is a historical result, not a new test run. [Construction notebook](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/notebooks/Full_KG_Construction.ipynb) · [Latest mapping validation summary](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/reports/General_Concept_Mapping_Update.md).
- **Scope:** the retrieval cases and schema-bounds checks are summarized in their sections here. Together these checks establish structural consistency, source traceability and rule compliance—not clinical approval, complete mapping recall or end-to-end LLM accuracy.

## Retrospective schema bounds

- **Lower bound:** 14 node types and 20 relationship types required for the chosen POC question families, with required properties, provenance and scoped cardinalities. Unknown clinical values remain valid.
- **Upper bound:** all 16 node types and 33 relationship types permitted in this version, with endpoint and top-level property constraints. Future extensions require schema versioning.
- Bounds were formalized **after** the audit-driven, POC-guided design. The existing 35,998 nodes and 74,122 relationships passed the defined checks without graph edits. Conformance does not establish clinical approval or complete answer coverage.
- Full materials remain on the development branch: [specification](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/schemas/kg_schema_bounds_v1.json), [findings](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/reports/Schema_Bounds_Review.md), [validator](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/scripts/validate_schema_bounds.py) and [validation results](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/preprocessing-kg-schema/reports/schema_bounds_validation_v1.json).

## Development history and next steps

- The `preprocessing-kg-schema` branch retains construction notebooks, scripts, historical snapshots, audits and retrieval experiments. This handoff does not merge that branch wholesale.
- Earlier Python retrieval evaluations used a previous graph and supplied categories/IDs, not general LLM answering; they do not establish this graph's clinical accuracy or end-to-end performance.
- Completed separately: local BM25/MedCPT/FAISS/reranking implementation and validated Neo4j import. Next for the backend team: resolve search compatibility/duplicate-collapsing issues, connect search IDs to bounded graph queries, evaluate retrieval, and integrate the open-source LLM with citations and abstention. No embedding regeneration is required solely because the KG is now in Neo4j.
- Louvain is a separate broad-query experiment. Question-aware R-GCN ranking is an optional extension requiring checked training preferences and comparison against text/evidence baselines.
- Further mappings can be addressed when evaluation identifies consequential gaps; no complete manual resolution of the pending pool is required before the POC.

## Embedding stage — design notes

Implemented for NatMed, DSLD and Reddit text (see [Search the evidence](#search-the-evidence)). The formal retrieval evaluation, entity linking and Neo4j retrieval described below are not.

**First build text embeddings for evidence retrieval.** These are different from learned GNN/RGCN representations. Use the pretrained [MedCPT query encoder, article encoder and cross-encoder](https://github.com/ncbi/MedCPT) according to their intended roles; pin model revisions and evaluate on our supplement corpus before choosing final settings. No model fine-tuning is required for the initial retrieval experiment.

### Already completed versus remaining work

- **Already completed:** dataset audits, POC field selection, structured normalization, KG construction, source links and review metadata. NatMed and Reddit passages already exist in the KG; DSLD has structured label statements. Reuse these rather than restarting preprocessing.
- **Remaining indexing preparation:** choose the exact fields/text template for each source (for example, ingredient + section + passage); check token limits after adding context; split oversized text without silent truncation. Decide which supporting context is included in the text and which is fetched through graph links after retrieval.
- **Scope:** index useful passages, statements, names and synonyms, not every node or raw node JSON. PubChem, RxNorm and MeSH generally need searchable concept records rather than passage chunking; check long descriptions separately.
- **Traceability:** map every search/vector entry to stable KG node IDs and source metadata. Preserve distinct forms, ambiguous mappings, citations and pending review status.
- **Separate retrieval dataset is optional:** read and prepare text directly from the KG when building indexes. Saving that prepared text as JSONL is an optional reproducibility aid, not a new KG or a prerequisite. Keep the current graph export unchanged.

### What to encode

| Content | Representation and source separation |
|---|---|
| NatMed passages/excerpts | Title, section and source text; preserve population, modality, dose context, citations and annotation review status |
| DSLD label statements | Product/ingredient context plus original statement text; keep label claims distinct from clinical evidence |
| Reddit posts/comments/passages | Separate discussion index, explicitly user-reported; retain direct versus inherited context |
| Terminology labels/aliases | Optional separate entity-linking index; similarity proposes candidates, never approves identity mappings |

- Encode evidence text with the **article encoder** and incoming questions with the **query encoder**, following the model's input and pooling conventions. Do not substitute raw serialized node JSON for readable evidence text.
- Choose chunking/token limits before encoding. Retain source offsets and parent passage IDs; avoid losing qualifying sentences through truncation or splitting.
- Every chunk needs a stable ID, text hash, source, source record/passage IDs, associated graph node IDs, evidence IDs and review status. Several nodes may reference the same text; vector reuse must not erase separate provenance.
- Use the same chunk IDs for lexical and dense retrieval so results can be fused reliably. FAISS vector positions must resolve through an explicit row mapping, never an assumed graph CSV row order.
- Metadata filters and graph traversal enforce source/scope distinctions. A high similarity score is not clinical confidence or evidence that two ingredients are identical.

### Proposed storage layout

Create only the artifacts needed when implementing retrieval. The saved text corpus under `data/retrieval/` is optional; indexes still require entry-to-KG mappings and manifests recording source hashes and text preparation. Keep all generated artifacts outside the frozen graph export:

```text
data/retrieval/                    # OPTIONAL saved prepared text
  <corpus-version>/
    corpus_manifest.json           # Graph version, source hashes, chunking policy
    natmed/chunks.jsonl
    dsld/chunks.jsonl
    reddit/chunks.jsonl

data/embeddings/
  <embedding-run-id>/
    manifest.json                  # KG/text hashes, templates, encoder/revision, dimensions
    bm25/                          # Keyword index and entry-to-KG mapping; no embeddings
    natmed/
      vectors.npy                  # One vector per indexed chunk
      row_mapping.jsonl            # vector_row -> chunk_id -> graph/evidence IDs
      index.faiss
    dsld/                          # Same three files
    reddit/                        # Same three files; separate evidence role

data/evaluation/
  <evaluation-version>/
    questions.jsonl                # Question, expected evidence, split/group IDs
    retrieval_results.jsonl        # Ranked chunk IDs, source and method
    metrics.json                   # Recall@10, MRR and related measures
```

- Record exact model revisions, text templates, pooling, token limits, vector dimensions, normalization, similarity metric, FAISS settings, software versions and checksums. Choose and document compatible settings rather than assuming cosine or inner product is interchangeable.
- Validate row counts, finite vectors, unique chunk IDs, source/graph references and index dimensions. Check nearest-neighbor examples before evaluating the whole pipeline.
- For new data, encode new/changed chunks with the same pinned encoder and refresh their row mappings/index. If the encoder or text template changes, create a new version and re-encode the affected corpus. Never silently mix incompatible embedding runs.
- Neo4j stores the graph; FAISS is the proposal's initial vector index. Retrieve chunk IDs from FAISS, resolve graph IDs, then perform bounded Neo4j traversals for related evidence. Neo4j vector indexing can be evaluated later as an alternative, not an additional mandatory duplicate index.

### Implementation and evaluation order

1. Read selected content from the current KG and apply the indexing preparation above. Use reusable scripts and a separate retrieval notebook; preserve the construction notebooks and frozen graph.
2. Build entity lookup from identifiers, preferred names, synonyms and accepted mappings; retain ambiguous/unresolved matches.
3. Build the **BM25 keyword index (no embeddings)**, then generate **MedCPT text embeddings and FAISS vector indexes**. Both return entries linked to KG nodes; a saved intermediate corpus is optional.
4. Combine lexical and dense rankings with Reciprocal Rank Fusion; evaluate cross-encoder reranking separately. Fetch linked supporting context as needed.
5. Connect Neo4j graph queries and the open-source LLM for cited answers, preserving source distinctions, qualifications and uncertainty.
6. Evaluate lexical-only, dense-only and hybrid retrieval using independently reviewed tuning/test questions. Keep duplicate/thread families together and do not tune on held-out questions. Measure precision, recall/ranking, citation support, identity errors, qualification preservation, abstention and latency. Earlier Python rule-baseline scores are not results for this pipeline.
7. Explore Louvain communities and supervised RGCN ranking later. Neither is required to build the initial indexes; test their benefit against the baseline before adopting them.

### Optional RGCN extension

If a supervised graph experiment is adopted, create a separate versioned graph projection with node-ID mappings, directed relation-ID mappings, node features, edge text/features, split IDs and checked response-preference labels. Store checkpoints and training metadata under a separate `models/` run directory. Select meaningful relation types; do not automatically treat every provenance link or vocabulary hub as clinical reasoning evidence.

For the question-aware architecture in the supplied guide, frozen text vectors may be cached, but GNN-updated node states depend on both the question and trained weights. They are not one permanent `rgcn_embeddings.npy` for all questions. Train only after establishing a task and checked supervision, and compare against text/evidence baselines before claiming a benefit.
