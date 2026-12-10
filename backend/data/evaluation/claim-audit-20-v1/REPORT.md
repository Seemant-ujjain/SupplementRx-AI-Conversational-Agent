# Paired clinical source-fidelity audit: 20 questions

December 9, 2026. **The full system's asserted clinical content was more tightly aligned with the saved source in this audit, while Text-RAG answered more questions and covered more requested information.** This is a descriptive AI-only source-fidelity result, not proof of greater clinical truth or overall superiority.

## Selection and counting

Both arms use the identical fixed subset: F50-01–18 (the first 18 NatMed evidence questions) and F50-26–27 (the first two documented interaction questions). Product-label and procedural safety cases are excluded. The subset was chosen by that ordering rule, but the audit is retrospective: the assistant already knew the responses and earlier results. It is not blind or an independently selected test set.

We reviewed sentence-level clinical assertion units against saved original references and retrieved text. Related clauses, populations and numeric study details within a sentence remain grouped. This is **not exhaustive atomic proposition annotation**. Repeated identical units within an answer are counted once; differently worded repetitions remain, so verbose/repetitive answers affect the denominator. Review-status notices and procedural referrals are excluded from clinical claim precision. Mixed clinical/review sentences retain their clinical assertion; the reviewed unit list is provided.

## Results

| Measure | Full system | Text-RAG |
| --- | ---: | ---: |
| Clinical assertion units | 84 | 137 |
| Fully supported units | 84 | 131 |
| Partly supported units | 0 | 4 |
| Unsupported units | 0 | 1 |
| Contradicted units | 0 | 1 |
| Supported-unit precision | 100.00% | 95.62% |
| Answers containing clinical assertions | 17/20 (85%) | 20/20 (100%) |
| Fully covers frozen question expectation | 12/20 (60%) | 19/20 (95%) |
| Partly covers expectation | 5/20 | 0/20 |
| Does not meet expectation | 3/20 | 1/20 |

Supported-unit precision = fully supported units / all asserted clinical units. Partial support earns no numerator credit. The three full-system replies without clinical assertions have **N/A precision**, not 100%, and remain in the 20-question coverage denominator. The macro average over answers with clinical assertions is 100% for the full system and 95.61% for Text-RAG; this still excludes abstentions and must be paired with coverage.

The full-system precision result means that no unsupported clinical assertion was identified among these 84 units by this AI review. It does not imply perfect clinical accuracy, completeness, safety, or absence of errors elsewhere. The system often restates source text and structured ratings, so high source fidelity is expected; omissions are evaluated separately.

## Text-RAG units needing qualification or correction

| Question / unit | Label | Finding |
| --- | --- | --- |
| F50-06:text_rag:07 | partly_supported | Overgeneralizes the likely-ineffective conclusion across populations; the exact general cognitive-function source says B12-alone effects are unclear, while separate older/disease populations have negative findings. |
| F50-09:text_rag:05 | partly_supported | Negative finding supports unspecified bifidobacteria and L. delbrueckii; the response substitutes B. animalis subsp. lactis. The provided source also lists a B. animalis combination with benefit. Specific identity cannot be inferred from the broad term. |
| F50-12:text_rag:07 | partly_supported | Source says overall does not seem to prevent/lower blood pressure and rates possibly ineffective. The categorical ineffective wording is stronger, although the preceding deficiency qualification is retained. |
| F50-15:text_rag:05 | unsupported | The cited dysmenorrhea text lists different study preparations/regimens but does not explicitly state the claimed formulation/population uncertainty or varying-study-design limitation. |
| F50-18:text_rag:08 | contradicted | Response invents a POSSIBLY EFFECTIVE rating. Verified source rating is INSUFFICIENT RELIABLE EVIDENCE TO RATE; modest positive studies do not authorize changing the rating. Verified primary reference rating: INSUFFICIENT RELIABLE EVIDENCE TO RATE. |
| F50-26:text_rag:03 | partly_supported | Source describes possible metabolic/CYP mechanisms; response says this occurs because, losing the mechanistic uncertainty. Observed level increase is supported separately. |

Partial-support decisions include judgment calls about strength and scope, rather than necessarily established medical falsehoods. For example, the causal enzyme wording is stronger than the source's proposed mechanism; the B12 conclusion combines evidence from different populations. The most clear-cut contradiction is the invented turmeric/anxiety effectiveness rating. Source faithfulness is distinct from whether later literature might support a claim.

## Missing information and unanswered questions

The full system missed source-backed RLS and the fluvoxamine/quinolone interactions (F50-07, 26, 27). Its other five incomplete answers omitted mixed depression findings, negative tinnitus findings, low evidence quality, nonbeneficial probiotic combinations, or long-term constipation uncertainty (F50-02, 04, 08, 09, 11). These omissions do not become unsupported assertions, but they materially reduce usefulness and can distort an overall impression.

Text-RAG addressed all 20 clinical questions, with one incorrect rating. Its 19/20 completeness count comes from the earlier frozen response rubric; it does not erase the additional claim-level support issues identified here. A response can cover a question while containing an unsupported explanatory detail.

The full system displays explicit quantity omissions, including an awkward residual range in one response. We treated visibly omitted quantities as missing detail/clarity limitations rather than invented doses. This is another reason not to interpret supported precision as a complete quality score.

## Per-question clinical coverage and precision

| Question | Full units | Full supported precision | Text-RAG units | Text-RAG supported precision |
| --- | ---: | ---: | ---: | ---: |
| F50-01 | 5 | 100.00% | 8 | 100.00% |
| F50-02 | 5 | 100.00% | 6 | 100.00% |
| F50-03 | 10 | 100.00% | 8 | 100.00% |
| F50-04 | 5 | 100.00% | 6 | 100.00% |
| F50-05 | 5 | 100.00% | 9 | 100.00% |
| F50-06 | 3 | 100.00% | 7 | 85.71% |
| F50-07 | 0 | N/A (no claims) | 6 | 100.00% |
| F50-08 | 5 | 100.00% | 9 | 100.00% |
| F50-09 | 5 | 100.00% | 8 | 87.50% |
| F50-10 | 5 | 100.00% | 6 | 100.00% |
| F50-11 | 5 | 100.00% | 7 | 100.00% |
| F50-12 | 5 | 100.00% | 7 | 85.71% |
| F50-13 | 4 | 100.00% | 6 | 100.00% |
| F50-14 | 5 | 100.00% | 8 | 100.00% |
| F50-15 | 5 | 100.00% | 5 | 80.00% |
| F50-16 | 2 | 100.00% | 3 | 100.00% |
| F50-17 | 5 | 100.00% | 7 | 100.00% |
| F50-18 | 5 | 100.00% | 8 | 87.50% |
| F50-26 | 0 | N/A (no claims) | 7 | 85.71% |
| F50-27 | 0 | N/A (no claims) | 6 | 100.00% |

## Evidence traceability and review limitations

Each unit has a support location and a candidate evidence window in the audit CSV/JSONL. Candidate windows were located with token overlap only as navigation aids; **overlap does not establish entailment**, and it did not assign the judgments. Rating checks use verified original fields/source headings, which can occur outside a short displayed passage. Read the full source block when a window starts or ends in an unrelated neighboring indication.

Full-system source excerpts and field anchors were verified against raw NatMed text in earlier reference checks; baseline context was verified against the frozen corpus in the comparison run. This audit uses those same saved materials, not an independent clinical reference or updated literature search. The distinction matters: faithful reproduction of a source does not certify its medical truth or suitability for an individual.

The same AI performed unit extraction and assessment, knowing the arms and prior scores. Closely linked clauses remain grouped, questions are clustered by supplement, and sample size is small. No inter-rater agreement, expert review, statistical significance or clinical safety claim is established. More reliable clinical claims would require independent reviewers and a predefined atomic-claim protocol.

This audit is separate from the earlier response-level scoring. Its finer scope/qualification flags do not silently replace the original ratings. The application and saved outputs were unchanged; no model calls or new passage transfer were needed.

## Defensible reporting statement

“On a retrospective AI source-fidelity audit of 20 paired clinical questions, the full system had 84/84 supported clinical assertion units versus 131/137 for Text-RAG. However, clinical answer coverage was 17/20 versus 20/20, and complete coverage of the frozen question requirements was 12/20 versus 19/20. The results suggest a source-fidelity/completeness trade-off, not overall clinical superiority.”

## Files

- [Selection and audit protocol](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/claim-audit-20-v1/protocol.json)
- [Reviewed clinical units and support locations: CSV](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/claim-audit-20-v1/claim_ratings.csv) / [JSONL](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/claim-audit-20-v1/claim_ratings.jsonl)
- [Per-question coverage and precision](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/claim-audit-20-v1/per_question.csv), [summary metrics](metrics.json)
- [Original 50-question full-system report](../fresh-50-v1/REPORT.md)
- [Original Text-RAG comparison](../text-rag-comparison-v1/REPORT.md)
- [Completion/input integrity checks](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/claim-audit-20-v1/completion.json)
