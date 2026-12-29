# Retrieval eval: mixed

Date: 2026-12-29. Splits: dev, test.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `mixed, question set claude-sonnet-5-5, exact cosine`
- questions: `everyday`

## By split

| split | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| dev | 70 | 0.70 | 0.93 | 0.97 | 0.79 | 3764 |
| test | 33 | 0.52 | 0.91 | 1.00 | 0.69 | 3889 |

## Dev by question type

| type | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| definition | 6 | 0.83 | 1.00 | 1.00 | 0.92 | 2810 |
| fact | 28 | 0.71 | 0.96 | 1.00 | 0.83 | 4105 |
| rule | 36 | 0.67 | 0.89 | 0.94 | 0.75 | 3659 |

## Dev by act

| act | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| kc | 24 | 0.67 | 0.96 | 1.00 | 0.78 | 2854 |
| kp | 35 | 0.80 | 0.91 | 0.97 | 0.84 | 4202 |
| upk | 11 | 0.45 | 0.91 | 0.91 | 0.67 | 4358 |

## Out of scope (dev)

Top-1 similarity: in scope median 0.839, min 0.711; out of scope max 0.736. A threshold at the out-of-scope max would reject 6% of in-scope questions.

## Dev misses (not in top 5): 5

| id | rank | question | expected | top 1 |
|---|---|---|---|---|
| q001 | 8 | pracuję już 12 lat, ile urlopu mam w ciągu roku | kp/art-154/par-1 | art. 154² Kodeksu pracy |
| q025 | 7 | jakie długi szef może mi ściągać z pensji | kp/art-87/par-1 | art. 108 Kodeksu pracy |
| q055 | 9 | Z mojej winy sąsiad stracił swoje rzeczy. Czy muszę mu za to zapłacić? | kc/art-415 | art. 194 Kodeksu cywilnego |
| q093 | >10 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? | upk/art-38/ust-1 | art. 549 Kodeksu cywilnego |
| q139 | >10 | dostałem dyscyplinarkę niesłusznie, czego mogę żądać od szefa | kp/art-56/par-1 | art. 44 Kodeksu pracy |
