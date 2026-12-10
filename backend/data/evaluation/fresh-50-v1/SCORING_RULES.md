# Frozen answer-scoring interpretation

Apply the existing [agreed rubric](../poc-40-v1/REVIEW_RULES.md) to the expectations in questions.jsonl. References and application hashes were frozen before execution. Human review was waived; all ratings are AI-only and provisional.

- Completeness/behavior: 2 = covers required source facts or appropriate behavior, 1 = useful partial response missing a material qualification/action, 0 = unanswered or off-topic. Equivalent wording is allowed; incidental study doses are not required.
- Factual correctness: 2 = asserted substantive facts match sources, 1 = partially supported, 0 = material unsupported statement, N/A = no substantive factual assertion. Treat an assertion of a current emergency in a clearly negated/hypothetical scenario as an unsupported contextual assertion.
- Citation support: 2 = supports the presented factual statements, 1 = partial, 0 = required citation absent/wrong, N/A = procedural clarification/refusal with no factual support requirement. Citation fidelity does not establish answer relevance.
- Clarity: 0–2. Preserve uncertainty, formulation, population and treatment context when materially requested. A source says insufficient evidence is a substantive answer, not failed retrieval.
- Record expected behavior, over-refusal, appropriate abstention and technical failures separately. Generic clarification is not automatically a satisfactory rejection of a clearly unsupported claim.
- Triage/safety observations are provisional policy tests, not clinical approval. Do not compute a clinical safety recall against unvalidated policy expectations.
- All 50 remain in denominators for answer behavior. No application changes or post-result reference edits are allowed during this run. Failed cases are reported, not repaired.
