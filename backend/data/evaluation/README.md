# Evaluation results

Start with [EVALUATION_SUMMARY.md](EVALUATION_SUMMARY.md). [EVALUATION_METRICS.json](EVALUATION_METRICS.json) retains the full aggregate metric snapshots.

This compact package contains final reports and aggregate metrics. Detailed questions, source references, raw responses, per-question ratings, relevance judgments and evaluation runners remain in the [complete evaluated snapshot](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/tree/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation) on `evaluation-40-questions`. Links to omitted artifacts in these reports point to that fixed commit.

Backend routing/evidence fixes and their regression tests accompany these results. This branch preserves the newer homepage fix from main. The published evaluation was run before that homepage-only fix; its original configurations and results remain historical records. No new clinical validation is implied.

All scoring was AI-assisted. The 40 questions were development cases; the 50-question challenge was frozen for testing. Keep those results separate. Reports preserve failures, source-fidelity/coverage trade-offs and unperformed proposal experiments. Historical completion-file hashes describe the original full package, not this smaller documentation export.
