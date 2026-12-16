# Retrieval eval: baseline

Date: 2026-12-16. Splits: dev.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `exact cosine`

## By split

| split | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| dev | 69 | 0.59 | 0.80 | 0.90 | 0.68 | 4095 |

## Dev by question type

| type | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| definition | 6 | 1.00 | 1.00 | 1.00 | 1.00 | 3286 |
| fact | 28 | 0.68 | 0.86 | 0.96 | 0.76 | 4240 |
| out_of_scope | 0 | – | – | – | – | – |
| rule | 35 | 0.46 | 0.71 | 0.83 | 0.56 | 4118 |

## Dev by act

| act | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| kc | 24 | 0.54 | 0.75 | 0.83 | 0.64 | 3301 |
| kp | 34 | 0.62 | 0.85 | 0.94 | 0.71 | 4469 |
| none | 0 | – | – | – | – | – |
| upk | 11 | 0.64 | 0.73 | 0.91 | 0.69 | 4673 |

## Out of scope (dev)

Top-1 similarity: in scope median 0.638, min 0.514; out of scope max 0.541. A threshold at the out-of-scope max would reject 4% of in-scope questions.

## Dev misses (not in top 5): 14

| id | rank | question | expected | top 1 |
|---|---|---|---|---|
| q005 | >10 | za co można dostać dyscyplinarkę? | kp/art-52/par-1 | art. 283 § 1 Kodeksu pracy |
| q010 | >10 | ile minimum muszę mieć przerwy między zmianami w pracy | kp/art-132/par-1 | art. 134 Kodeksu pracy |
| q023 | 8 | jak jestem na l4 to jaki procent wypłaty dostanę | kp/art-92/par-1 | art. 93 § 1–6 Kodeksu pracy |
| q031 | 6 | W jakich sytuacjach mogę rzucić pracę z dnia na dzień z winy pracodawcy? | kp/art-55/par-1^1 | art. 23¹ § 5–6 Kodeksu pracy |
| q035 | 6 | Do kiedy muszę wykorzystać rodzicielski? | kp/art-182^1c | art. 183 § 4⁴–5 Kodeksu pracy |
| q055 | >10 | Z mojej winy sąsiad stracił swoje rzeczy. Czy muszę mu za to zapłacić? | kc/art-415 | art. 846 § 1–4 Kodeksu cywilnego |
| q057 | 10 | Miałem wypadek, czy mogę się starać o jakąś rekompensatę za ból i cierpienie? | kc/art-445/par-1 | art. 237¹ Kodeksu pracy |
| q058 | 6 | czy do odszkodowania wlicza się też kasa której nie zarobiłem przez szkodę | kc/art-361/par-2 | art. 449⁷ Kodeksu cywilnego |
| q067 | >10 | Kto dostaje spadek po osobie która nie napisała testamentu? | kc/art-931/par-1 | art. 934 Kodeksu cywilnego |
| q075 | >10 | Podpisałem umowę ale byłem w błędzie, czy mogę się jeszcze z niej wycofać? | kc/art-84/par-1, kc/art-84/par-2 | art. 43n ust. 1–2 ustawy o prawach konsumenta |
| q084 | >10 | Dostałem przelew który chyba miał trafić do kogoś innego, muszę oddać te pieniądze? | kc/art-405 | art. 921¹ Kodeksu cywilnego |
| q087 | 6 | ile mam czasu na zwrot zakupów z neta | upk/art-27/ust-1 | art. 34 ustawy o prawach konsumenta |
| q093 | >10 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? | upk/art-38/ust-1 | art. 636 Kodeksu cywilnego |
| q099 | 7 | kiedy przy wadliwym towarze mogę zrezygnować z umowy i chcieć zwrotu pieniędzy | upk/art-43e/ust-1, upk/art-43e/ust-4 | art. 561 Kodeksu cywilnego |
