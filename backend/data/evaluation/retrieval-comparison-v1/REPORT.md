# Retrieval evaluation: BM25 versus BM25 + MedCPT + RRF

December 9, 2026. **Hybrid retrieved slightly more of the reviewed evidence and generally ranked relevant material earlier, but did not consistently rank direct-answer passages better.** This is an AI-labeled, reference-scoped development comparison, not a held-out or clinical benchmark.

## Main results

20 questions; identical verbatim queries; 1,161 indexed NatMed chunks; top 10; no cross-encoder reranking, answer generation, query rewriting, indication filtering or graph expansion. Both arms use the existing search implementation and index.

| Metric | BM25 | Hybrid (BM25 + MedCPT + RRF) |
| --- | ---: | ---: |
| Reference-scoped Recall@10 | 92.50% | 93.75% |
| MRR@10 | 0.8000 | 0.8958 |
| Hit@10 | 20/20 (100%) | 20/20 (100%) |
| Technical failures | 0/20 | 0/20 |

Recall is macro-averaged across questions. Hybrid improved recall by 1.25 percentage points and MRR@10 by 0.0958. These are descriptive differences on 20 development questions; no statistical significance or general superiority is claimed.

## What counts as relevant

Before viewing rankings, the assistant reviewed all 51 indexed chunks overlapping the 20 selected source claim blocks against the saved source text and corrected reference questions. **46 were judged relevant and 5 excluded.** Labels were frozen with hashes before either method ran.

- Grade 2: directly supports the requested conclusion or answer.
- Grade 1: contains a substantive supporting finding or an important qualification needed for the answer.
- Grade 0: wrong scope or a fragment insufficient to support an interpretable answer.
- Primary metrics treat grades 1 and 2 as relevant. A retrieved qualifier can count as a hit without being a complete answer.

For example, a boundary passage containing a complete statement of uncertain lactose-intolerance benefit was retained despite its short overlap. A truncated strain/formulation study tail was excluded. A topical-creatine study tail was excluded from the revised oral-creatine question. Q10 and Q25 use the corrected frozen wording from the earlier reference review, not the original draft.

**Recall denominator limitation:** the positives cover the preselected reference blocks, not every potentially relevant passage throughout the corpus. Thus the result is recall against reviewed reference passages, not exhaustive corpus recall. Other retrieved chunks are unjudged, not clinically irrelevant. MRR and Hit metrics are likewise relative to this label set. Human inter-rater agreement and clinical approval were not performed.

## Direct-answer sensitivity analysis

Using only grade-2 passages as positives:

| Metric | BM25 | Hybrid |
| --- | ---: | ---: |
| Reference-scoped Recall@10 | 95.00% | 95.00% |
| MRR@10 | 0.7458 | 0.7250 |
| Hit@10 | 19/20 | 19/20 |

The denominator changes when supporting passages are excluded; the higher strict recall is not a contradiction. This analysis shows that hybrid often promotes useful supporting passages, but its apparent ranking benefit depends on the relevance definition. **Do not summarize this experiment as hybrid winning on every measure.**

## Examples

- Q2, vitamin D deficiency: first relevant passage moved from rank 6 with BM25 to rank 1 with hybrid.
- Q3, ashwagandha insomnia: first relevant passage moved from rank 3 to rank 1.
- Q10, oral creatine muscle strength: reviewed-passage recall increased from 2/4 to 3/4, but neither arm retrieved the direct-answer passage in its first ten.
- Q30, magnesium osteoporosis: the relevant passage moved from rank 1 with BM25 to rank 4 with hybrid.
- Q5, fish-oil triglycerides and formulation scope: both methods found only 1/3 reviewed passages. A successful first hit does not imply complete context retrieval.

## Per-question primary results

| ID | BM25 recall | Hybrid recall | BM25 first relevant rank | Hybrid first relevant rank |
| --- | ---: | ---: | ---: | ---: |
| SRX40-01 | 100.00% | 100.00% | 2 | 1 |
| SRX40-02 | 100.00% | 100.00% | 6 | 1 |
| SRX40-03 | 100.00% | 100.00% | 3 | 1 |
| SRX40-04 | 100.00% | 100.00% | 1 | 1 |
| SRX40-05 | 33.33% | 33.33% | 3 | 1 |
| SRX40-06 | 66.67% | 66.67% | 1 | 1 |
| SRX40-07 | 100.00% | 100.00% | 1 | 1 |
| SRX40-08 | 100.00% | 100.00% | 1 | 1 |
| SRX40-09 | 100.00% | 100.00% | 1 | 1 |
| SRX40-10 | 50.00% | 75.00% | 6 | 6 |
| SRX40-13 | 100.00% | 100.00% | 1 | 1 |
| SRX40-14 | 100.00% | 100.00% | 1 | 1 |
| SRX40-15 | 100.00% | 100.00% | 1 | 1 |
| SRX40-16 | 100.00% | 100.00% | 1 | 1 |
| SRX40-25 | 100.00% | 100.00% | 1 | 1 |
| SRX40-26 | 100.00% | 100.00% | 1 | 1 |
| SRX40-27 | 100.00% | 100.00% | 2 | 2 |
| SRX40-28 | 100.00% | 100.00% | 1 | 1 |
| SRX40-29 | 100.00% | 100.00% | 1 | 1 |
| SRX40-30 | 100.00% | 100.00% | 1 | 4 |

## Configuration and reproducibility

- BM25: k1=1.5, b=0.75. Hybrid: top 50 from BM25 and dense search, RRF constant 60, then top 10 after the existing identical-text collapse.
- MedCPT query/article encoders and existing FAISS index remain pinned to the saved revisions. Query limit is 64 model tokens. No model retraining or index rebuild.
- CPU execution with locally cached models. No LLM API or Neo4j connection was needed.
- Evaluation unit is the returned representative chunk, with no expansion of `same_text` aliases. None of the reviewed-positive chunks belongs to a duplicate-text group.
- The 20 questions cover all ten supplement categories through NatMed's narrower Fish Oil and Lactobacillus acidophilus monographs. DSLD, Reddit and terminology retrieval are not evaluated here.
- These questions were already used in application development; three have explicitly flagged earlier demo/search exposure. The remainder are not established as novel. No new application tuning occurred during this comparison.
- Metric sanity checks covered partial recall, reciprocal rank, the top-10 cutoff, no hits and duplicate IDs. Both arms completed all queries; no failures were discarded.

Run from the repository root with the search environment:

```sh
backend/supplementsrx_env/bin/python backend/scripts/evaluate_retrieval.py
```

The script refuses to overwrite existing results. To rerun, copy the frozen questions, qrels and protocol into a new directory and pass `--evaluation PATH`. Keep that run separate.

## Files

- [Frozen questions](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/retrieval-comparison-v1/questions.jsonl)
- [Reviewed relevance labels and reasons (CSV)](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/retrieval-comparison-v1/qrels.csv) / [JSONL](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/retrieval-comparison-v1/qrels.jsonl)
- [Protocol and input hashes](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/retrieval-comparison-v1/protocol.json)
- [Raw ranked results and component ranks](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/retrieval-comparison-v1/results.jsonl)
- [Per-question metrics](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/retrieval-comparison-v1/per_question_metrics.csv) / [Aggregate metrics](metrics.json)
- [Run configuration and model/index versions](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/retrieval-comparison-v1/run_manifest.json)

Suggested submission wording: “On 20 NatMed development queries with AI-reviewed reference-passage labels, BM25 and BM25–MedCPT RRF achieved reference-scoped Recall@10 of 0.925 and 0.9375 and MRR@10 of 0.800 and 0.896, respectively, without reranking. Both achieved Hit@10 of 1.0. A direct-answer-only sensitivity analysis showed no recall gain and slightly lower hybrid MRR; labels were not independently human reviewed.”
