# Final integration and verification (December 8, 2026)

Main is the integration target. The preprocessing-kg-schema branch is historical development material; its scripts and earlier graph snapshots must not overwrite the frozen main-branch graph. The source archives contain no newer external LLM adapter or generated indexes. The prior AuraDB import and 13 query tests are recorded in main, but the current environment cannot resolve the AuraDB hostname (DNS failure; no authentication attempted). Use a new credential locally after rotating any exposed password. Never put secrets in a commit, screenshot or report.

## Run locally (Windows PowerShell)

1. From the repository root, extract the updated integration ZIP. Preserve team changes, reviewing overlapping files before committing. Use a supported Python environment (3.12 for the existing retrieval setup).
2. Install `python -m pip install -r requirements-agent.txt`; for testing install `pytest httpx`; for graph access install `requirements-neo4j.txt`.
3. Start a local test: `$env:GRAPH_BACKEND='local'; $env:SEARCH_BACKEND='offline'; python -m uvicorn agent.api:app --host 127.0.0.1 --port 8000`. Open http://127.0.0.1:8000.
4. In a new terminal run `python -m pytest -q tests`, `python -m evaluation.run`, `python -m evaluation.stress`, and `python -m evaluation.live --suite pilot --output evaluation/results/http_pilot.json`. Use `--suite stress` for the 200 generated cases. For Louvain, `python -m pip install -r requirements-community.txt` then `python -m evaluation.community`.
5. For remote verification create a private `.env` from `.env.example`, enter rotated database credentials and set `GRAPH_BACKEND=neo4j`. Remove any overriding local setting from the PowerShell session (`Remove-Item Env:GRAPH_BACKEND -ErrorAction SilentlyContinue`). Run `python scripts/neo4j_kg.py connect`, `python scripts/test_neo4j_queries.py`, and `python -m evaluation.verify_live_graph`. Verify IDs and fields; multiple valid excerpts can cause parity differences which require inspection. Do not import or overwrite AuraDB just to run this test.
6. Obtain the exact generated indexes or build them using the original `setup.sh` (WSL/macOS/Linux) or the Windows commands in `read.md`. Activate the same environment, install agent dependencies there, set `SEARCH_BACKEND=indexed`, and run `python -m evaluation.run --official --output evaluation/results/official`. Check summary.json for incomplete experiments. The existing script reports partial failure; do not treat missing metrics as successes.
7. Merge the team's LLM provider implementation after coordinating response schema and permissions. The included adapter only selects existing evidence IDs, and external source upload is disabled by default. Do not send licensed data or sensitive questions to an external provider without authorization. Start the intended integrated API and run the HTTP harness again. Record which generator/backend actually ran, any errors and the model configuration. The fallback extractive generator is not a free-form LLM answer generator.
8. Review independent questions manually. `evaluation/human_review_template.csv` is an unfilled worksheet for two reviewers; it is not a completed human evaluation. Use independent questions with gold evidence spans, not the pilot/stress questions as an independent test. Record correctness, completeness, clarity, citation support and possible harm. Confirm team contributions and update the IEEE report with any additional measured results. Replace GroupXX/ProjectXX with assigned numbers.

## Measured results included
- 15/15 local automated tests passed (rerun).
- 47 pilot and 200 stress HTTP requests completed with 0 errors; all 188 designated source-warning cases detected. Pilot 9/9 designated abstentions. Source-derived labels, not clinical accuracy.
- Louvain: 471 communities, modularity 0.859229; exploratory structural analysis, not a retrieval performance gain.
- Both UI images replay recorded real local HTTP responses through the implemented browser renderer; direct browser navigation to localhost was blocked. HTTP evaluation itself was live locally.

## Remaining evidence needed for final submission
- Group and project numbers; exact per-person contributions; live database verification, generated indexes and modern retrieval experiments; final LLM and frontend integration and human/independent evaluation. Do not claim these are completed until results are available.
