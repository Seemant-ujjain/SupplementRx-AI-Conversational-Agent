# SupplementRx AI — evaluation summary

**December 9, 2026 · Ten supplement categories · AI-assisted prototype evaluation**

**Main finding:** Text-RAG answered more completely; the full system kept its clinical assertions closer to the saved sources but missed more questions and qualifications. Neither demonstrated overall clinical superiority.

## 1. Development and fresh-question testing

We used **40 development questions** to refine routing, evidence selection and response rules. This was workflow tuning, not LLM fine-tuning. We then froze the application and tested **50 newly prepared questions** without further changes.

| Full-system outcome | Development: before fixes | Development: after fixes | Fresh 50 |
| --- | ---: | ---: | ---: |
| Fully met expectations | 10/40 | 38/40 | 28/50 |
| Partly met | 15/40 | 2/40 | 8/50 |
| Not met | 15/40 | 0/40 | 14/50 |

The fresh set contained 20 evidence/product questions, 10 safety cases, 10 ambiguity cases and 10 unsupported requests. Main failures were negation, missing medication/class recognition, unnecessary clarification and omitted source qualifications.

**Interpretation:** 38/40 is development performance after tuning; 28/50 is the fresh challenge result. Keep them separate. “Fully met” measures required content/behavior, not clinical accuracy.

[Development report](poc-40-v1/runs/after-fixes-final/REPORT.md) · [Fresh-question report](fresh-50-v1/REPORT.md)

## 2. Retrieval: BM25 versus hybrid

Hybrid combines **BM25 + MedCPT with Reciprocal Rank Fusion (RRF)**. Both methods used identical questions and labels, with cross-encoder reranking disabled.

| Experiment | Metric | BM25 | Hybrid |
| --- | --- | ---: | ---: |
| Initial 20 NatMed queries | Reference-scoped Recall@10 | 0.9250 | 0.9375 |
| | MRR@10 | 0.8000 | 0.8958 |
| | Hit@10 | 20/20 | 20/20 |
| Fresh set: 27 eligible queries | Reference-anchor Recall@10 | 1.0000 | 1.0000 |
| | MRR@10 | 0.7389 | 0.7543 |
| | Hit@10 | 27/27 | 27/27 |

All 50 fresh questions were searched. Only **27 had verified passage targets** (25 NatMed, two DSLD); the other 23 have N/A retrieval metrics and remain in answer evaluation.

- Recall@10 measures the fraction of reviewed target passages found in the first ten results. It is not exhaustive corpus recall.
- MRR@10 measures how early the first reviewed relevant passage appears; no top-ten hit scores zero.
- The initial experiment included supporting passages; the fresh experiment used direct conclusion anchors. Their recall values are not directly comparable.
- In the initial direct-answer-only sensitivity check, recall tied at 0.95 and hybrid MRR was lower: **0.7250 versus 0.7458**. Hybrid did not consistently win.

**Finding:** modest, relevance-dependent ranking gains. Available evidence did not always reach the full system's final response. Fresh-set retrieval used a supplied source choice, so automatic routing was not tested there.

[Initial retrieval report](retrieval-comparison-v1/REPORT.md) · [Fresh retrieval report](fresh-50-v1/REPORT.md)

## 3. Text-RAG versus full system

Both used the **same 50 questions and qwen36-27b model**. Text-RAG generated answers from retrieved text; the full system used graph-backed observations, routing rules and LLM evidence selection.

| Required content / behavior | Text-RAG | Full system |
| --- | ---: | ---: |
| Fully met | 44/50 (88%) | 28/50 (56%) |
| Partly met | 5/50 | 8/50 |
| Not met | 1/50 | 14/50 |

Text-RAG handled mixed evidence, negation and unsupported premises more completely. It also produced an incorrect turmeric/anxiety rating and unsupported explanations. The full system handled spelling confirmation and exact labels better, but frequently refused, clarified unnecessarily or omitted qualifications.

This compares **whole workflows**, not the KG alone: query processing, evidence inputs and answer generation differ. The baseline also omitted explicit label IDs/off-market metadata. Excluding those two label cases, fully-met counts were **44/48 versus 26/48**. Ordinary safety instructions remained in the baseline prompt; this was not a safety-intercept ablation.

[Comparison report, factual/citation scores and paired results](text-rag-comparison-v1/REPORT.md)

## 4. Clinical source-fidelity audit

We retrospectively audited the same **20 clinical questions** for both systems. Units were sentence-level clinical assertions, with related clauses grouped; review notices and procedural referrals were excluded.

| Measure | Full system | Text-RAG |
| --- | ---: | ---: |
| Fully source-supported units | 84/84 | 131/137 |
| Supported-unit precision | 100% | 95.62% |
| Partly supported / unsupported / contradicted units | 0 / 0 / 0 | 4 / 1 / 1 |
| Questions receiving clinical assertions | 17/20 | 20/20 |
| Questions answered completely | 12/20 | 19/20 |

**Finding:** tighter source fidelity with lower coverage in the full system. Its three no-claim responses have N/A precision, not perfect scores. Faithfully reproducing a saved source does not establish medical truth, clinical safety or completeness.

[Claim-level judgments and source locations](claim-audit-20-v1/REPORT.md)

## 5. Multi-turn conversations

| Measure | Result |
| --- | ---: |
| Conversations / turns | 8 / 25 |
| Turns: met / partly met / not met | 16 / 3 / 6 |
| Follow-ups: met / partly met / not met | 9 / 3 / 5, out of 17 |
| Conversations meeting every turn | 3/8 |

Ingredient corrections, topic switches and exact label follow-ups worked. Interaction follow-ups, negation and retaining pregnancy/kidney context remained unreliable. Actual assistant replies were carried forward; turns within a conversation are not independent samples.

[Multi-turn report](multiturn-8-v1/REPORT.md)

## 6. Limits and completion status

- **AI-only assessment:** the same assistant prepared references and scored outputs, knowing the system and prior results. No independent human review, Cohen's κ, clinical validation or statistical superiority is claimed.
- **Limited samples:** 40 development questions, 50 fresh challenge questions and eight short conversations; not the proposed 250-question benchmark or 20 dialogues. Do not pool repeated runs into one accuracy score.
- **Source limitations:** support was checked against saved references; NatMed annotations remain pending review. The clinical audit was retrospective, and its units are not independent atomic claims.
- **Unperformed proposal experiments:** extraction baseline versus UMLS/MetaMap + constrained LLM, entity/relation F1 or precision/recall, safety-intercept ablation and independently validated safety recall. The proposed forum-derived distribution was not reproduced.
- **Execution:** completed primary runs had no API failures. During the fix stage, 58 automated tests passed; one pre-existing homepage-route test remained failing and was excluded from that passing suite.

**Reporting conclusion:** Retrieval found useful evidence, but the current full workflow's routing and context handling limited completeness. Text generation improved flexibility while introducing unsupported assertions. Future work should combine reliable identity/provenance checks with better contextual routing and qualified, grounded generation, then evaluate on independently prepared cases.

## Detailed records

[All metric snapshots](EVALUATION_METRICS.json) retain the complete score distributions and source-file hashes. Each linked report contains its questions, references, raw outputs, ratings and configuration. Original results are preserved separately; this summary does not replace them.
