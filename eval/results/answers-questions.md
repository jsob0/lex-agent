# Answer eval: questions

Date: 2026-12-20. Splits: dev.

- embedding: `bge-m3`
- chunks: `split 1500`
- search: `questions, question set claude-sonnet-5-5, exact cosine`
- context: `top 5`
- answer model: `hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0`
- prompt: `v3-json`
- questions: `73`

- cited_expected: a cited source contains an expected provision (citation correctness)
- cited_expected_when_retrieved: the same, only where the expected provision was in the context (the answer step alone)
- valid_citations: an answer (not a refusal) with no citation problems

## By split

| split | n | cited_expected | cited_expected_when_retrieved | valid_citations | refused_in_scope | refused_out_of_scope | avg_cited | avg_seconds |
|---|---|---|---|---|---|---|---|---|
| dev | 69 | 0.87 | 0.91 | 1.00 | 0.00 | 0.00 | 2.6 | 16.6 |

## In-scope answers without the expected citation: 9

| id | in context | refused | cited | problems | question |
|---|---|---|---|---|---|
| q025 | no |  | 5 | 0 | jakie długi szef może mi ściągać z pensji |
| q055 | 5 |  | 1 | 0 | Z mojej winy sąsiad stracił swoje rzeczy. Czy muszę mu za to zapłacić? |
| q058 | 1 |  | 4 | 0 | czy do odszkodowania wlicza się też kasa której nie zarobiłem przez szkodę |
| q079 | 1 |  | 3 | 0 | Sąsiad ciągle hałasuje i nie mam spokoju we własnym domu, czy wolno mu tak robić? |
| q084 | 1 |  | 2 | 0 | Dostałem przelew który chyba miał trafić do kogoś innego, muszę oddać te pieniądze? |
| q087 | 3 |  | 1 | 0 | ile mam czasu na zwrot zakupów z neta |
| q091 | 1 |  | 3 | 0 | kto pokrywa koszt przesyłki zwrotnej przy zwrocie zakupów |
| q093 | no |  | 2 | 0 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? |
| q094 | no |  | 1 | 0 | jak mam poinformować sklep że odstępuję od umowy |
