# Added conversational-agent integration

See [docs/AGENT_HANDOFF.md](docs/AGENT_HANDOFF.md) for setup, API contract, credentials, testing, and limitations. See [FINAL_REPORT_DRAFT.md](FINAL_REPORT_DRAFT.md) for the editable report with measured preliminary results. All code in `agent/`, `evaluation/` and `webui/` is additive; no original graph or corpus is changed.

See [FINAL_VERIFICATION.md](docs/FINAL_VERIFICATION.md) for the latest verification results, Windows setup, live graph parity check, independent-review worksheet, and final integration instructions. `evaluation/community.py` adds a reproducible exploratory Louvain experiment. The fallback UI now displays structured warnings and expandable evidence cards.
