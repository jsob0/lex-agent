# Retrieval eval: rrf

Date: 2026-12-20. Splits: dev, test.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `rrf, question set claude-sonnet-5-5, exact cosine`

## By split

| split | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| dev | 69 | 0.70 | 0.93 | 0.94 | 0.79 | 3633 |
| test | 33 | 0.58 | 0.85 | 0.94 | 0.72 | 4000 |

## Dev by question type

| type | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| definition | 6 | 1.00 | 1.00 | 1.00 | 1.00 | 2859 |
| fact | 28 | 0.75 | 1.00 | 1.00 | 0.84 | 3887 |
| rule | 35 | 0.60 | 0.86 | 0.89 | 0.71 | 3563 |

## Dev by act

| act | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| kc | 24 | 0.67 | 0.88 | 0.92 | 0.75 | 2815 |
| kp | 34 | 0.79 | 0.97 | 0.97 | 0.86 | 4151 |
| upk | 11 | 0.45 | 0.91 | 0.91 | 0.64 | 3818 |

## Out of scope (dev)

Top-1 similarity: in scope median 0.033, min 0.028; out of scope max 0.032. A threshold at the out-of-scope max would reject 32% of in-scope questions.

## Dev misses (not in top 5): 5

| id | rank | question | expected | top 1 |
|---|---|---|---|---|
| q005 | >10 | za co można dostać dyscyplinarkę? | kp/art-52/par-1 | art. 104¹ § 2 Kodeksu pracy |
| q055 | >10 | Z mojej winy sąsiad stracił swoje rzeczy. Czy muszę mu za to zapłacić? | kc/art-415 | art. 224 Kodeksu cywilnego |
| q067 | 7 | Kto dostaje spadek po osobie która nie napisała testamentu? | kc/art-931/par-1 | art. 964 Kodeksu cywilnego |
| q084 | >10 | Dostałem przelew który chyba miał trafić do kogoś innego, muszę oddać te pieniądze? | kc/art-405 | art. 742 Kodeksu cywilnego |
| q093 | >10 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? | upk/art-38/ust-1 | art. 644 Kodeksu cywilnego |
