# Evaluation reports

**Start here: [Consolidated evaluation summary](EVALUATION_SUMMARY.md)** · [All metric snapshots](EVALUATION_METRICS.json)

- [Original 40-question development evaluation](poc-40-v1/runs/ai-only-v1/REPORT.md)
- [After-fixes development regression](poc-40-v1/runs/after-fixes-final/REPORT.md)
- [Initial 20-query BM25/hybrid comparison](retrieval-comparison-v1/REPORT.md)
- **[Fresh 50-question challenge and new retrieval comparison](fresh-50-v1/REPORT.md)**

Keep development and fresh challenge results separate. All labels/ratings are AI-only, not independent clinical validation. Retrieval denominators and relevance definitions differ between experiments; read their reports before comparing scores.

- [Eight-conversation multi-turn evaluation](multiturn-8-v1/REPORT.md)

- [Text-RAG versus full-system comparison](text-rag-comparison-v1/REPORT.md)

- [Paired clinical source-fidelity audit of 20 questions](claim-audit-20-v1/REPORT.md)

## Shared package

Includes backend fixes, regression tests, four evaluation runners, frozen questions/references, final responses, ratings, metrics and reports. Intermediate `after-fixes-v1/v2/v3` runs, failed startup output, blank reviewer templates, draft claim extraction and duplicate application patches remain local and are not committed. Historical manifests/completion hashes retain their original records, so they may mention these excluded local diagnostics. Do not interpret their omission as a changed evaluation result.

The 40-question original and final runs are both included. No graph data, embeddings, environment files or unrelated project outputs are added by this package. Original source excerpts are included within the project's existing source-access arrangements.
