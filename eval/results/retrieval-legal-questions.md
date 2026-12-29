# Retrieval eval: legal-questions

Date: 2026-12-29. Splits: dev, test.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `questions, question set claude-sonnet-5-5, exact cosine`
- questions: `legal`

## By split

| split | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| dev | 70 | 0.50 | 0.73 | 0.89 | 0.61 | 3077 |
| test | 33 | 0.45 | 0.76 | 0.88 | 0.58 | 3428 |

## Dev by question type

| type | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| definition | 6 | 0.83 | 0.83 | 1.00 | 0.86 | 2684 |
| fact | 28 | 0.57 | 0.79 | 0.93 | 0.67 | 3368 |
| rule | 36 | 0.39 | 0.67 | 0.83 | 0.52 | 2916 |

## Dev by act

| act | n | recall@1 | recall@5 | recall@10 | mrr | context_chars |
|---|---|---|---|---|---|---|
| kc | 24 | 0.38 | 0.71 | 0.96 | 0.54 | 2265 |
| kp | 35 | 0.66 | 0.83 | 0.91 | 0.74 | 3398 |
| upk | 11 | 0.27 | 0.45 | 0.64 | 0.35 | 3826 |

## Out of scope (dev)

Top-1 similarity: in scope median 0.768, min 0.632; out of scope max 0.775. A threshold at the out-of-scope max would reject 54% of in-scope questions.

## Dev misses (not in top 5): 19

| id | rank | question | expected | top 1 |
|---|---|---|---|---|
| l001 | 10 | wymiar urlopu wypoczynkowego pracownika z 12-letnim stażem pracy | kp/art-154/par-1 | art. 154² Kodeksu pracy |
| l005 | >10 | przyczyny rozwiązania umowy o pracę bez wypowiedzenia z winy pracownika | kp/art-52/par-1 | art. 63 Kodeksu pracy |
| l010 | 10 | minimalny dobowy odpoczynek pracownika | kp/art-132/par-1 | art. 134 Kodeksu pracy |
| l031 | 7 | rozwiązanie umowy o pracę bez wypowiedzenia przez pracownika z winy pracodawcy | kp/art-55/par-1^1 | art. 63 Kodeksu pracy |
| l047 | >10 | zwolnienie od pracy z powodu działania siły wyższej, wymiar | kp/art-148^1/par-1 | art. 298² Kodeksu pracy |
| l054 | 7 | nabycie własności nieruchomości przez zasiedzenie, wymagany okres posiadania | kc/art-172/par-1 | art. 304 Kodeksu cywilnego |
| l055 | >10 | odpowiedzialność za szkodę wyrządzoną z winy sprawcy | kc/art-415 | art. 114 Kodeksu pracy |
| l061 | 6 | definicja umowy sprzedaży | kc/art-535 | art. 605 Kodeksu cywilnego |
| l067 | 8 | kolejność dziedziczenia ustawowego | kc/art-931/par-1 | art. 926 Kodeksu cywilnego |
| l075 | 6 | uchylenie się od skutków oświadczenia woli złożonego pod wpływem błędu | kc/art-84/par-1, kc/art-84/par-2 | art. 88 Kodeksu cywilnego |
| l078 | 6 | skutki niewykonania umowy przez stronę, która dała zadatek | kc/art-394/par-1 | art. 94 Kodeksu cywilnego |
| l084 | 7 | bezpodstawne wzbogacenie, obowiązek zwrotu korzyści | kc/art-405 | art. 414 Kodeksu cywilnego |
| l087 | >10 | termin odstąpienia od umowy zawartej na odległość | upk/art-27/ust-1 | art. 42 ustawy o prawach konsumenta |
| l090 | 7 | termin zwrotu płatności przez przedsiębiorcę po odstąpieniu od umowy | upk/art-32/ust-1 | art. 494 Kodeksu cywilnego |
| l091 | >10 | koszty zwrotu towaru ponoszone przez konsumenta po odstąpieniu od umowy | upk/art-34/ust-2 | art. 23 ustawy o prawach konsumenta |
| l093 | >10 | wyłączenie prawa odstąpienia dla rzeczy wykonanej według specyfikacji konsumenta | upk/art-38/ust-1 | art. 7 ustawy o prawach konsumenta |
| l094 | 7 | forma oświadczenia o odstąpieniu od umowy zawartej na odległość | upk/art-30/ust-1 | art. 395 Kodeksu cywilnego |
| l099 | >10 | przesłanki odstąpienia od umowy lub obniżenia ceny przy niezgodności towaru z umową | upk/art-43e/ust-1, upk/art-43e/ust-4 | art. 611 Kodeksu cywilnego |
| l139 | >10 | roszczenia pracownika w razie niezgodnego z prawem rozwiązania umowy o pracę bez wypowiedzenia | kp/art-56/par-1 | art. 67 Kodeksu pracy |
