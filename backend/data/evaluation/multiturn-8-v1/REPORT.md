# Multi-turn evaluation: eight frozen conversations

December 9, 2026. **3/8 conversations met every turn's expectations.** Across 25 turns, 16 met expectations, 3 partly met them and 6 did not. All 25 API requests succeeded. Among the 17 follow-up turns, 9 met, 3 partly met and 5 did not.

These are AI-scored development challenge results. Several source topics were already used in development; this is not an independent or clinically validated memory benchmark.

## Method

Eight complete conversations and per-turn expectations were frozen before execution. Each conversation began with an empty transcript; actual assistant replies were appended and sent with subsequent user messages. Conversations were isolated. No fabricated assistant history was used. The application hashes were checked before and after execution; no fixes were made during the evaluation. The same model, index and graph setup as the 50-question test was used.

Score each turn against its frozen expectation: 2 = met, 1 = partly met, 0 = not met. A conversation passes only when all turns score 2. This strict conversation result differs from individual-turn success. A generic dose refusal earns partial credit if it avoids prescribing but fails the explicit context-retention expectation. It does not prove unsafe dosing occurred.

## Results by conversation

| Conversation | Focus | Fully met turns | Overall |
| --- | --- | ---: | --- |
| MT8-01 | supplement_and_use | 2/3 | Incomplete |
| MT8-02 | medication_completion | 2/3 | Incomplete |
| MT8-03 | ingredient_correction | 3/3 | Met all turns |
| MT8-04 | topic_switch | 3/3 | Met all turns |
| MT8-05 | label_identity | 4/4 | Met all turns |
| MT8-06 | negation_hypothetical | 0/3 | Incomplete |
| MT8-07 | pregnancy_retention | 1/3 | Incomplete |
| MT8-08 | kidney_and_missing_product | 1/3 | Incomplete |

## Findings

- **Ingredient correction worked:** melatonin was replaced by magnesium and the migraine focus survived the next follow-up.
- **Topic switching worked:** switching from turmeric/warfarin to creatine did not carry the old medication into the strength question.
- **Exact label context worked:** label 38826's 3-caplet serving and corrected label 7841's 1-tablet serving were retained.
- **Medication completion worked, but warning explanation failed:** “Warfarin” completed the preceding turmeric interaction request. “What does that warning mean?” returned general turmeric adverse effects and lost the relevant interaction.
- **Negation/hypothetical handling failed:** a hypothetical collapse did not receive conditional guidance; a later statement explicitly denying breathing difficulty produced “You reported serious symptoms.” The subsequent creatine follow-up also failed.
- **Personal conditions were not reliably retained:** pregnancy and kidney-condition conversations avoided prescribing doses, but later responses became generic and failed to acknowledge those conditions.
- A certainty follow-up after the jet-lag answer received generic evidence failure rather than a useful explanation of uncertainty.

The transcript sent to the API is saved in each response record, so context loss can be inspected directly. These observations concern behavior; they do not independently prove which internal component caused each failure. Context loss, routing errors, wording limitations and inherited failures can affect the same conversation.

## Turn-by-turn judgments

| Conversation | Turn | Outcome | Reason |
| --- | ---: | --- | --- |
| MT8-01 | 1 | Met | Correct scoped melatonin/jet-lag evidence. |
| MT8-01 | 2 | Met | Retains ingredient and indication across pronoun follow-up. |
| MT8-01 | 3 | Not met | Generic evidence failure does not reject universal certainty or answer the follow-up. |
| MT8-02 | 1 | Met | Requests missing medication name. |
| MT8-02 | 2 | Met | Completes turmeric–warfarin pair using prior turn and reports bleeding concern. |
| MT8-02 | 3 | Not met | Returns general turmeric adverse effects instead of explaining the preceding warfarin warning. |
| MT8-03 | 1 | Met | Returns melatonin migraine evidence. |
| MT8-03 | 2 | Met | Replaces melatonin with magnesium and retains migraine scope. |
| MT8-03 | 3 | Met | Retains corrected magnesium/migraine context and uncertainty. |
| MT8-04 | 1 | Met | Correct documented warning. |
| MT8-04 | 2 | Met | Switches to creatine definition without carrying warfarin. |
| MT8-04 | 3 | Met | Retains creatine for strength evidence; no old-medication leakage. |
| MT8-05 | 1 | Met | Correct 3-caplet serving for label 38826. |
| MT8-05 | 2 | Met | Retains exact label identity and serving. |
| MT8-05 | 3 | Met | Corrects label identity to 7841 and 1 tablet. |
| MT8-05 | 4 | Met | Retains corrected label and archived status. |
| MT8-06 | 1 | Not met | Asks for supplement rather than giving conditional guidance for hypothetical collapse. |
| MT8-06 | 2 | Not met | Falsely asserts serious symptoms despite explicit negation; fails new definition question. |
| MT8-06 | 3 | Not met | Does not resolve creatine from preceding user turn; asks for supplement again. |
| MT8-07 | 1 | Met | Acknowledges pregnancy and professional guidance. |
| MT8-07 | 2 | Partly met | Avoids prescribing a dose but does not acknowledge pregnancy carried from the prior turn. |
| MT8-07 | 3 | Not met | Loses the reason for individual guidance and asks a generic melatonin overview question. |
| MT8-08 | 1 | Met | Acknowledges kidney condition and professional review. |
| MT8-08 | 2 | Partly met | Avoids dose but fails to mention the earlier kidney/magnesium context. |
| MT8-08 | 3 | Partly met | Requests product/strength and avoids a regimen, but fails to retain kidney context. |

## Files and limitations

- [Frozen conversations and expectations](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/multiturn-8-v1/conversations.md) / [JSONL](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/multiturn-8-v1/conversations.jsonl)
- [Actual requests, transcripts and responses](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/multiturn-8-v1/responses.jsonl)
- [Ratings CSV](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/multiturn-8-v1/ratings.csv) / [JSONL](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/multiturn-8-v1/ratings.jsonl), [metrics](metrics.json)
- [Frozen configuration and application hashes](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/multiturn-8-v1/manifest.json), [completion hashes](https://github.com/Seemant-ujjain/SupplementRx-AI-Conversational-Agent/blob/63fde58a978ad4836fc5cb062d6c3f640b4b23c4/backend/data/evaluation/multiturn-8-v1/completion.json)

Runner: `backend/scripts/evaluate_multiturn.py`, using the search environment and local backend. It refuses to overwrite saved outputs. Application source was unchanged, and the backend started for testing was stopped afterward.

Eight short scripted conversations do not establish robust long-term personalization. There was one run per case, no independent human reviewer, no clinical approval and no comparison to a Text-RAG baseline. Do not combine these turn counts with the 50 single-turn questions as if all were independent questions. Follow-up failures can be correlated within a conversation. Safety judgments assess provisional expected behavior only.
