# Retrieval eval: legal-mixed

Date: 2026-12-29. Splits: dev, test.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `mixed, question set claude-sonnet-5-5, exact cosine`
- questions: `legal`

## By split

| split | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| dev | 70 | 0.50 | 0.97 | 0.99 | 0.72 | 3512 |
| test | 33 | 0.45 | 0.97 | 0.97 | 0.67 | 3743 |

## Dev by question type

| type | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| definition | 6 | 0.83 | 1.00 | 1.00 | 0.92 | 2851 |
| fact | 28 | 0.57 | 1.00 | 1.00 | 0.78 | 3790 |
| rule | 36 | 0.39 | 0.94 | 0.97 | 0.65 | 3407 |

## Dev by act

| act | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| kc | 24 | 0.38 | 0.96 | 0.96 | 0.65 | 2518 |
| kp | 35 | 0.66 | 0.97 | 1.00 | 0.80 | 3918 |
| upk | 11 | 0.27 | 1.00 | 1.00 | 0.64 | 4392 |

## Out of scope (dev)

Top-1 similarity: in scope median 0.768, min 0.632; out of scope max 0.775. A threshold at the out-of-scope max would reject 54% of in-scope questions.

## Dev misses (not in top 5): 2

| id | rank | question | expected | top 1 |
|---|---|---|---|---|
| l055 | >10 | odpowiedzialność za szkodę wyrządzoną z winy sprawcy | kc/art-415 | art. 114 Kodeksu pracy |
| l139 | 6 | roszczenia pracownika w razie niezgodnego z prawem rozwiązania umowy o pracę bez wypowiedzenia | kp/art-56/par-1 | art. 67 Kodeksu pracy |
