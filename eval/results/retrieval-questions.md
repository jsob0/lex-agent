# Retrieval eval: questions

Date: 2026-12-20. Splits: dev, test.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `questions, question set claude-sonnet-5-5, exact cosine`

## By split

| split | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| dev | 69 | 0.71 | 0.96 | 0.97 | 0.81 | 3496 |
| test | 33 | 0.52 | 0.85 | 0.94 | 0.67 | 3670 |

## Dev by question type

| type | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| definition | 6 | 0.83 | 1.00 | 1.00 | 0.92 | 2536 |
| fact | 28 | 0.71 | 1.00 | 1.00 | 0.83 | 3997 |
| rule | 35 | 0.69 | 0.91 | 0.94 | 0.78 | 3259 |

## Dev by act

| act | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| kc | 24 | 0.67 | 1.00 | 1.00 | 0.81 | 2506 |
| kp | 34 | 0.82 | 0.97 | 1.00 | 0.88 | 4115 |
| upk | 11 | 0.45 | 0.82 | 0.82 | 0.61 | 3739 |

## Out of scope (dev)

Top-1 similarity: in scope median 0.840, min 0.711; out of scope max 0.662. A threshold at the out-of-scope max would reject 0% of in-scope questions.

## Dev misses (not in top 5): 3

| id | rank | question | expected | top 1 |
|---|---|---|---|---|
| q025 | 7 | jakie długi szef może mi ściągać z pensji | kp/art-87/par-1 | art. 108 Kodeksu pracy |
| q093 | >10 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? | upk/art-38/ust-1 | art. 549 Kodeksu cywilnego |
| q094 | >10 | jak mam poinformować sklep że odstępuję od umowy | upk/art-30/ust-1 | art. 395 Kodeksu cywilnego |
