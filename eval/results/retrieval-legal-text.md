# Retrieval eval: legal-text

Date: 2026-12-29. Splits: dev, test.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `text, exact cosine`
- questions: `legal`

## By split

| split | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| dev | 70 | 0.81 | 0.97 | 0.97 | 0.88 | 4128 |
| test | 33 | 0.70 | 0.97 | 0.97 | 0.81 | 4425 |

## Dev by question type

| type | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| definition | 6 | 1.00 | 1.00 | 1.00 | 1.00 | 3738 |
| fact | 28 | 0.86 | 0.96 | 0.96 | 0.91 | 4364 |
| rule | 36 | 0.75 | 0.97 | 0.97 | 0.84 | 4010 |

## Dev by act

| act | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| kc | 24 | 0.71 | 0.96 | 0.96 | 0.81 | 2915 |
| kp | 35 | 0.83 | 0.97 | 0.97 | 0.89 | 4576 |
| upk | 11 | 1.00 | 1.00 | 1.00 | 1.00 | 5353 |

## Out of scope (dev)

Top-1 similarity: in scope median 0.692, min 0.482; out of scope max 0.638. A threshold at the out-of-scope max would reject 21% of in-scope questions.

## Dev misses (not in top 5): 2

| id | rank | question | expected | top 1 |
|---|---|---|---|---|
| l035 | >10 | termin wykorzystania urlopu rodzicielskiego | kp/art-182^1c | art. 182¹ᶠ § 1–2 Kodeksu pracy |
| l055 | >10 | odpowiedzialność za szkodę wyrządzoną z winy sprawcy | kc/art-415 | art. 422 Kodeksu cywilnego |
