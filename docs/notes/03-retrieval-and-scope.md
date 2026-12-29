# Retrieval with generated questions, and the scope guard

Date: 2026-12-28

Colloquial questions and statutes use different words ("dyscyplinarka" vs "rozwiązanie umowy bez wypowiedzenia z winy pracownika"). Changing the chunk size did not close that gap; indexing layperson questions generated for every chunk (doc2query) did. The side effect is that the context now always looks relevant, so refusing out-of-scope questions became a separate step.

## Chunk size

Chunk limits from 1 to 3000 characters and whole articles were compared on the eval set. With colloquial questions, dev recall@5 is 0.75–0.86. Small chunks lose on "rule" questions, because a rule and its exceptions get separated; from about 1500 characters the differences are a few questions, while the context keeps growing. Kept: 1500.

## doc2query: the generator decides the gain

An LLM wrote 5 colloquial questions per chunk (1826 chunks, same prompt for every model). Each question has its own vector pointing at the chunk; the answering model never sees the questions. Best variant per generator, bge-m3:

| Generator | Cost | Ranking | dev R@1 | dev R@5 | dev MRR | test R@5 | test MRR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| none | – | statute text | 0.59 | 0.80 | 0.68 | 0.79 | 0.63 |
| Bielik 4.5B (local) | $0, ~4.5 h | rank fusion | 0.52 | 0.86 | 0.67 | 0.79 | 0.69 |
| Claude Haiku 5.5 | $0.21 | rank fusion | 0.61 | 0.88 | 0.74 | 0.82 | 0.68 |
| Claude Sonnet 5.5 | $4.21 | questions only | **0.71** | **0.96** | **0.81** | **0.85** | 0.67 |

- Enrichment can hurt: ranking by Bielik's questions alone dropped dev R@1 from 0.59 to 0.33.
- The best ranking depends on the generator. With good questions, fusion with the statute text only dilutes them (dev R@5 0.96 → 0.93).
- The effect reaches the answers: citations of the right provision rose from 0.67 to 0.87 on dev.
- **Limits.** The gain on test is much smaller, 2 of 33 questions, and test prefers fusion on MRR (0.72 vs 0.67). The eval questions were drafted by an LLM before a human rewrote them, so some affinity with LLM-generated questions cannot be ruled out.

Remaining errors: sale and withdrawal exist in both the Civil Code and the Consumer Rights Act, and generated questions blur which one applies; neighbouring provisions on one topic compete; 5 questions cannot cover a long enumeration.

## Legal terms need the statute text

Added 2026-12-29. An LLM client of the MCP server searched for "roszczenia pracownika przy niezgodnym z prawem rozwiązaniu umowy o pracę bez wypowiedzenia" and missed art. 56 of the Labour Code (rank 48). The index of lay questions had made search good for laypeople only. Recall@5, dev / test, on the everyday questions and on the same questions in legal terms (`eval/legal.jsonl`):

| Ranking | Everyday | Legal terms |
| --- | --- | --- |
| statute text | 0.79 / 0.79 | 0.97 / 0.97 |
| generated questions | 0.94 / 0.85 | 0.73 / 0.76 |
| rank fusion | 0.93 / 0.85 | 0.94 / 0.94 |
| both in turns (`mixed`) | 0.93 / 0.91 | 0.97 / 0.97 |

- The terms matter, not the register: a polite rewrite without legal terms, by another model, behaved like the everyday set (0.96 / 0.82 with generated questions).
- The MCP server uses `mixed`. `ask` and the agent keep the generated questions, because their users are laypeople and Bielik handles extra provisions badly.
- Legal terms also lower the similarity to lay questions: the guard's 0.70 bound alone would call 14 of 103 covered queries out of scope. The server says "likely not covered" only if the best similarity to the statute text is below 0.55 too: no false alarms on either set, but only 24 of 36 out-of-scope queries in legal terms are flagged (29 everyday); the rest are "uncertain".
- **Limits.** The legal-term set was written by an LLM that knows the statutes, so it flatters the text ranking. The 0.55 bound was chosen with both splits visible. An everyday question both rankings place low (q139) is still missed.

## Scope guard

Bielik answered all 4 out-of-scope dev questions from its own knowledge, with real-looking source numbers attached. The JSON schema enforces the form of a citation, not its truth.

Similarity to generated questions separates scope well, unlike similarity to the statute text. The guard (`src/lex_agent/rag/guard.py`) uses the best hit's score:

| Score | Decision |
| --- | --- |
| below 0.70 | refuse, no model call |
| 0.70–0.80 | one short model call: do these provisions answer the question? |
| from 0.80 | answer |

| Split | In scope | False refusals | Out of scope | Refused by score alone | Refused by the guard | Model calls |
| --- | --- | --- | --- | --- | --- | --- |
| dev | 69 | 0 | 24 | 21 | 24 | 18 |
| test | 33 | 0 | 12 | 9 | 12 | 10 |

- About 4–6 s for a checked question, nothing for the rest.
- **How the bounds were set.** 0.70 was proposed on the first 6 out-of-scope questions and held on the 30 added later. 0.80 was picked with the scores of both splits visible, so test does not confirm it independently; one stolen-bike question scores just under it (0.7996).
- **Limits.** 36 questions, 30 of them written by an LLM. A perfect result on this set does not mean a perfect guard. The bounds belong to this embedding model and question set.
