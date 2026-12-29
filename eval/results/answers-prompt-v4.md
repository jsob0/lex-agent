# Answer eval: prompt-v4

Date: 2026-12-29. Splits: dev, test.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `questions, question set claude-sonnet-5-5, exact cosine`
- context: `top 5`
- answer model: `hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0`
- prompt: `v4-source-first`
- scope guard: `on`
- questions: `138`

- cited_expected: a cited source contains an expected provision (citation correctness)
- cited_expected_when_retrieved: the same, only where the expected provision was in the context (the answer step alone)
- valid_citations: an answer (not a refusal) with no citation problems

## By split

| split | n | cited_expected | cited_expected_when_retrieved | valid_citations | refused_in_scope | refused_out_of_scope | avg_cited | avg_seconds |
|---|---|---|---|---|---|---|---|---|
| dev | 69 | 0.88 | 0.92 | 1.00 | 0.00 | 1.00 | 2.7 | 11.4 |
| test | 33 | 0.73 | 0.86 | 1.00 | 0.00 | 1.00 | 2.9 | 13.1 |

## In-scope answers without the expected citation: 17

| id | in context | refused | cited | problems | question |
|---|---|---|---|---|---|
| q010 | 1 |  | 2 | 0 | ile minimum muszę mieć przerwy między zmianami w pracy |
| q013 | 1 |  | 2 | 0 | na ile maksymalnie można dać umowę próbną |
| q015 | 1 |  | 2 | 0 | co właściwie podchodzi pod mobbing w pracy? |
| q022 | 1 |  | 2 | 0 | na jak długo mogę iść na wychowawczy? |
| q024 | 1 |  | 2 | 0 | Do którego najpóźniej pracodawca powinien przelać wypłatę za poprzedni miesiąc? |
| q025 | no |  | 5 | 0 | jakie długi szef może mi ściągać z pensji |
| q035 | 1 |  | 1 | 0 | Do kiedy muszę wykorzystać rodzicielski? |
| q036 | 1 |  | 2 | 0 | wyjaśnij mi co to znaczy dyskryminacja bezpośrednia w pracy |
| q053 | no |  | 5 | 0 | po jakim czasie długi się przedawniają |
| q058 | 1 |  | 1 | 0 | czy do odszkodowania wlicza się też kasa której nie zarobiłem przez szkodę |
| q059 | 3 |  | 4 | 0 | Ktoś miał mi zapłacić i nie zrobił tego na czas, mogę naliczyć mu odsetki? |
| q074 | no |  | 5 | 0 | w jakich przypadkach umowa jest z mocy prawa nieważna |
| q086 | no |  | 3 | 0 | Kupiłem rzecz i wiedziałem już przy zakupie że ma wadę, czy sprzedawca nadal za nią odpowiada? |
| q093 | no |  | 4 | 0 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? |
| q094 | no |  | 5 | 0 | jak mam poinformować sklep że odstępuję od umowy |
| q098 | no |  | 4 | 0 | Kupiłem wadliwy produkt, czego mogę się domagać od sprzedawcy? |
| q101 | no |  | 4 | 0 | Sprawdziłem jak działa kupiony produkt i chcę go zwrócić. Czy sklep może potrącić mi coś za zużycie? |
