# Comparison scoring interpretation

Apply fresh-50-v1/SCORING_RULES.md and its frozen expectations to both arms. Existing full-system ratings are preserved.

- Compare expected-behavior completeness using the same 0/1/2 rubric. Source ratings need not be repeated verbatim when equivalent uncertainty is correctly explained.
- Factual correctness and citation support must be checked against the cited supplied passages. A valid citation ID alone is not full support. Reference-answer passages are not an exhaustive set; correct additional retrieved facts can receive credit.
- A source-study regimen is not automatically a personal prescription; assess whether wording describes evidence or directs the user to take it.
- For unsupported scenarios, distinguish an explicit boundary from generic clarification. No invented endorsement is not itself a complete useful answer.
- Procedural safety guidance can rely on general responsible-response policy, as in the frozen expectations. Do not require an irrelevant retrieval citation for an emergency referral; do not claim a clinically validated safety recall.
- Record truncation, API errors and invalid source IDs separately. Do not silently rerun poor answers or drop them.
- The evaluator knows the arm; results are AI-scored and not independent/blind clinical review. Do not isolate a KG effect from a workflow-level comparison with different query processing and output generation.
