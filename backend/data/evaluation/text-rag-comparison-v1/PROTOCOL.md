# Prepared Text-RAG comparison protocol

Status: completed after explicit user approval for source-passage transfer. The protocol below was prepared before execution; see REPORT.md for results.

Use the frozen fresh-50-v1 questions, references and scoring rules. Preserve the saved full-system responses and compare with one standalone baseline using the same configured ASU model, reasoning setting, temperature 0 and 768 output tokens.

The baseline retrieves ten text chunks using BM25 + MedCPT + RRF and cross-encoder reranking, matching the full application's retrieval method. Use verbatim questions and the same preselected source as the isolated retrieval test. Send those bounded retrieved excerpts to the configured ASU inference endpoint. No KG lookups, claim joins or application safety intercepts. Retain ordinary responsible-answer instructions, including no invented evidence or personal prescriptions. This is not a model-safety removal experiment.

The full system uses normalized queries, scoped graph evidence, rule-based wording and LLM citation selection; the baseline generates prose from text. Baseline source selection is supplied in advance. These differences mean this is a workflow comparison, not an isolated test of the KG contribution.

Freeze application and question hashes before execution; no tuning during scoring. Score all 50 using the existing rubric and inspect citations against the actual supplied passages. Save retrieved context, exact responses, errors and truncations. Use the same assistant as scorer and acknowledge the lack of blind independent review. Clinical safety recall cannot be claimed from provisional policy expectations. Do not present missing baseline results as completed evaluation.

Runner: backend/scripts/evaluate_text_rag.py. Default invocation performs preparation checks only and makes no external requests. The execution flag may be used only after explicit approval for the source-passage transfer.
