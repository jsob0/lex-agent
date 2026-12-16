# Answer eval: prompt-v3-json

Date: 2026-12-16. Splits: dev.

- embedding: `bge-m3`
- chunks: `split 1500`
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
| dev | 69 | 0.67 | 0.84 | 0.99 | 0.01 | 0.25 | 2.4 | 18.0 |

## In-scope answers without the expected citation: 23

| id | in context | refused | cited | problems | question |
|---|---|---|---|---|---|
| q002 | 1 | yes | 0 | 0 | Chcę odejść z pracy, jestem w tej firmie od 4 lat. Ile trwa wypowiedzenie? |
| q005 | no |  | 2 | 0 | za co można dostać dyscyplinarkę? |
| q010 | no |  | 2 | 0 | ile minimum muszę mieć przerwy między zmianami w pracy |
| q019 | 3 |  | 2 | 0 | Odchodzę z firmy i zostało mi trochę urlopu. Czy mi za niego zapłacą? |
| q023 | no |  | 1 | 0 | jak jestem na l4 to jaki procent wypłaty dostanę |
| q025 | 4 |  | 1 | 0 | jakie długi szef może mi ściągać z pensji |
| q026 | 4 |  | 1 | 0 | Czy jest jakaś minimalna kwota która musi mi zostać z wypłaty po potrąceniach? |
| q031 | no |  | 2 | 0 | W jakich sytuacjach mogę rzucić pracę z dnia na dzień z winy pracodawcy? |
| q035 | no |  | 4 | 0 | Do kiedy muszę wykorzystać rodzicielski? |
| q043 | 5 |  | 1 | 0 | Jestem na urlopie i szef chce żebym wrócił do pracy, ma do tego prawo? |
| q055 | no |  | 2 | 0 | Z mojej winy sąsiad stracił swoje rzeczy. Czy muszę mu za to zapłacić? |
| q057 | no |  | 2 | 0 | Miałem wypadek, czy mogę się starać o jakąś rekompensatę za ból i cierpienie? |
| q058 | no |  | 3 | 0 | czy do odszkodowania wlicza się też kasa której nie zarobiłem przez szkodę |
| q060 | 3 |  | 2 | 0 | kara w umowie jest strasznie wysoka, da się ją jakoś obniżyć? |
| q063 | 1 |  | 3 | 0 | ile wcześniej trzeba dać wypowiedzenie najmu mieszkania |
| q067 | no |  | 1 | 0 | Kto dostaje spadek po osobie która nie napisała testamentu? |
| q070 | 2 |  | 1 | 0 | ile czasu mam żeby odrzucić spadek |
| q075 | no |  | 2 | 0 | Podpisałem umowę ale byłem w błędzie, czy mogę się jeszcze z niej wycofać? |
| q084 | no |  | 4 | 0 | Dostałem przelew który chyba miał trafić do kogoś innego, muszę oddać te pieniądze? |
| q087 | no |  | 5 | 0 | ile mam czasu na zwrot zakupów z neta |
| q088 | 1 |  | 4 | 0 | od jakiego momentu liczyć termin na odstąpienie od umowy? |
| q093 | no |  | 2 | 0 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? |
| q099 | no |  | 2 | 0 | kiedy przy wadliwym towarze mogę zrezygnować z umowy i chcieć zwrotu pieniędzy |
