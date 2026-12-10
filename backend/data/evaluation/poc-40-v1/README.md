# Forty-question development evaluation

The original 40-question draft was source-reviewed, corrected where needed, frozen and used to identify backend failures. Routing, evidence selection and response rules were refined, then the same questions were rerun. This is development/regression evaluation, not an independent benchmark or clinical validation.

## Included records

- [Original questions and source references](questions.jsonl) / [readable list](questions.md)
- [Agreed review/scoring rules](REVIEW_RULES.md)
- [AI reference review](AI_REFERENCE_REVIEW.md), [CSV](ai_reference_review.csv), [JSONL](ai_reference_review.jsonl), [verification summary](ai_review_summary.json)
- [Before-fixes evaluation](runs/ai-only-v1/REPORT.md)
- [Final after-fixes comparison](runs/after-fixes-final/REPORT.md)
- [Backend fix notes](runs/FIXES.md)
- [All evaluation summary](../EVALUATION_SUMMARY.md)

Human review was waived. NatMed annotations remain pending clinical review. Q10 and Q25 were corrected before answers were collected; the original draft remains unchanged. References, excerpt previews and provenance are source evidence, not approval for personalized treatment.

The shared package excludes blank human-review templates and intermediate debugging runs. Those remain local. Historical manifests and completion hashes describe the original run artifacts; some diagnostic files listed in them are intentionally excluded from Git, as described in the parent evaluation README. Final response/rating files and frozen inputs remain available for inspection.
