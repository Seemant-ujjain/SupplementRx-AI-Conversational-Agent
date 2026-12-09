# SupplementsRx AI — integration handoff

This add-on was developed against the supplied December 8 main-branch ZIP (commit `9ff936a0ea41ac9f1555279bddc748afa3f1160e`). It does not replace the existing corpus, graph, retrieval implementation, or teammate files. Merge the added directories/files into that repository; review `.env.example` additions if a newer branch modified it. Never commit `.env`, credentials, model weights, or private data. Use only authorized access to licensed source material and do not publicly deploy this prototype or transmit licensed text to a provider unless explicitly permitted.

## Quick start (no Neo4j or LLM credentials required)

From the repository root (where `scripts/` and `data/` exist):

```bash
python -m pip install -r requirements-agent.txt
python -m uvicorn agent.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 for the fallback UI or http://127.0.0.1:8000/docs for interactive API docs. The local mode uses the frozen graph export and BM25 over 1,159 NatMed source passages. It is explicitly labeled `offline_bm25` and does not claim to use MedCPT, FAISS, RRF, or a remote graph. No source records are modified. DSLD label retrieval is available through the official indexed search; the local fallback only indexes NatMed.

## Connect the actual team components

1. Obtain AuraDB connection credentials directly from Seemant, and put them in `.env` (use `.env.example` as a template; do not overwrite an existing `.env`). Install `requirements-neo4j.txt`. Run the existing `python scripts/neo4j_kg.py connect` and `python scripts/test_neo4j_queries.py`.
2. Set `GRAPH_BACKEND=neo4j`. The app uses a bounded, parameterized read-only traversal `Monograph -> HAS_PENDING_CLAIM -> ClinicalClaim -> SUPPORTED_BY_EXCERPT -> SourceExcerpt`. It retains stable IDs, source URLs, review state and evidence pointers; it does not pretend that Drug nodes exist. A remote connection error is not silently replaced with a local success.
3. Obtain the team's prepared retrieval corpus and matching index files, or run `bash setup.sh` in the repository's supported Python environment. The original setup downloads the pinned models and builds indexes. No weights or generated indexes were supplied in the ZIP. Set `SEARCH_BACKEND=indexed`, optionally `SEARCH_INDEX_DIR=/path/to/the/index/run`. Install the agent requirements in that same environment and launch with `supplementsrx_env/bin/python -m uvicorn agent.api:app --host 127.0.0.1 --port 8000`. Default indexed search uses hybrid retrieval and reranking. `/search` can request individual modes.
4. Coordinate with Ashish: `agent/service.py` exposes an optional `select_with_llm` adapter for an OpenAI-compatible endpoint. Set `LLM_MODEL`, `LLM_API_KEY`, and (if required) `LLM_BASE_URL`. The provided adapter deliberately accepts only a JSON list of existing evidence IDs, then renders verbatim attributed excerpts; it does not implement unrestricted natural-language medical synthesis. Source upload is disabled unless `LLM_ALLOW_SOURCE_UPLOAD=1` is explicitly set AND your license/permissions allow it. Do not send user records or licensed material without authorization. If Ashish has implemented his own LLM synthesis, merge his adapter into the orchestration after the safety checks, preserve warnings and source IDs, and evaluate its factuality separately. API clients cannot disable the safety intercept.
5. Coordinate with Pumpking before merging overlapping backend work. The provided fallback UI is optional; Ashish's frontend can call the same API directly (same origin or configured development proxy). Do not enable public unauthenticated hosting of this corpus.

## API contract

- `GET /health` → `status`, `retrieval_backend`, `graph_backend`.
- `POST /search` → `{"query":"magnesium","mode":"bm25","k":10,"rerank":false}`; returns `results` with source ID, parent ID, URL, evidence IDs and text. In indexed mode the NatMed and DSLD source ranks remain separate.
- `POST /chat` → `{"message":"Can turmeric interact with warfarin?","history":[]}`. History is an array of `{ "role":"user"|"assistant", "content":"..." }`. Returns `answer`, `sources`, `warnings`, `abstained`, `reason`, `retrieval_backend`, `graph_backend`, `generator`, `llm_error`, `query`, `matched_safety_ids`.
- The local frontend passes prior turns in memory only. No application database stores conversation history. `mode` can be `bm25`, `dense`, or `hybrid`; unavailable modes return HTTP 400. Backend failures return HTTP 503 rather than ungrounded answers.

## Evaluation commands

```bash
python -m pip install pytest httpx
python -m pytest -q tests
python -m evaluation.build_benchmark
python -m evaluation.run
python -m evaluation.stress
# Once the official indexes/models are ready:
python -m evaluation.run --official --output evaluation/results/official
# Once the live API is running with the intended configuration:
python -m evaluation.live --suite pilot
python -m evaluation.live --suite stress --output evaluation/results/live_stress.json
```

`evaluation/results/summary.json`, `summary.csv`, `stress_summary.json` and per-case files are included from actual local execution. Re-run the benchmark after merging and record the final configuration, commit, counts and results. For official indexed comparisons, passage-level IDs are used because an indexed chunk is a subdivision of a source passage. Duplicated passage IDs are collapsed within the first ten retrieved chunks; therefore recall may underestimate an index that returns several chunks for one passage. Report this limitation.

The 47-case pilot uses curated templates with source-title, section and literal-anchor labels. It was used during development. The 200-case stress suite uses generated questions derived from other claim groups (pilot gold IDs excluded). Neither is a blinded human-annotated clinical benchmark. Warning recall measures detection of a source safety record, not correctness of a medical recommendation. Metadata availability is not factual citation validation. The warning-disabled baseline cannot emit structured warnings by construction. Evaluation of modern dense retrieval, clinician review, external model responses, independent gold labels, and Louvain experiments still needs the team environment or additional work.

## Safety limits

Only 10 NatMed monographs are in the supplied export. All 1,269 clinical annotations are pending review. The system is not a medical device or clinical decision support service. It cannot certify safety, interpret arbitrary medication brand/class synonyms, establish safe doses, cover every symptom, or reliably resolve complex conversations. It uses literal name/partner matching plus limited alias handling, targeted population checks, topic filtering and conservative abstention. Do not infer safety from missing interactions. The LLM adapter is extractive, not a validated answer generator. An external provider must not override warnings or safety decisions. Keep it local and treat its outputs as research demonstrations.
