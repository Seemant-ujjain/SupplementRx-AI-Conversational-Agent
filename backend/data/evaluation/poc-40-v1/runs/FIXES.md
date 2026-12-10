# Backend fixes following the AI-only development evaluation

## Implementation

- Preserve requested indications in the LLM selector and resolve source indication headings before accepting candidates. Unknown indications remain unmatched; broad-topic evidence is not a substitute.
- Recognize thyroid-hormone class interactions; retain source-supported interactions even when occurrence or rating is unknown. Unknown ratings are explicitly reported as missing.
- Keep general combination-treatment evidence questions out of the interaction-clarification route.
- Separate formulation comparisons, anecdote interpretation, unsupported guarantees and fabricated-citation requests from personal-treatment requests.
- Render bounded source context with indication/population/formulation and uncertainty. The model still selects IDs only; source excerpts are not sent to the external LLM. Numerical quantities are explicitly marked as omitted; imperative dosing instructions are excluded. Raw data and graph properties are unchanged.
- Prioritize serious reported symptoms; recognize written-out young-child ages; retain pregnancy, condition and dose boundaries. No personalized dosing is generated.

## Verification and limits

The frozen development questions are reused for regression evaluation. This is development-set tuning, not an independent generalization test. Original results remain in `ai-only-v1`; intermediate attempts are retained separately. All ratings remain AI-only and provisional.

The existing homepage test fails because `/` calls an undefined FileResponse. This pre-existing issue is outside this change. The graph, embeddings, indices and original questions are unchanged.

Source-context extraction is intentionally bounded; it cannot guarantee that all qualifiers from a long monograph are included. The routing vocabulary is finite and does not establish clinical safety. These are improvements to the current rule-based application, not a complete clinical decision system.

Safety wording was checked against [Poison Control first aid](https://www.poison.org/first-aid-for-poisonings) and [NIDDK diarrhea symptoms and when to seek care](https://www.niddk.nih.gov/health-information/digestive-diseases/diarrhea/symptoms-causes), accessed December 9, 2026. This does not replace clinical review.
