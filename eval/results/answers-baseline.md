# Answer eval: baseline

Date: 2026-12-16. Splits: dev.

- embedding: `bge-m3`
- chunks: `split 1500`
- context: `top 5`
- answer model: `hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0`
- questions: `73`

- cited_expected: a cited source contains an expected provision (citation correctness)
- cited_expected_when_retrieved: the same, only where the expected provision was in the context (the answer step alone)
- valid_citations: an answer (not a refusal) with no citation problems

## By split

| split | n | cited_expected | cited_expected_when_retrieved | valid_citations | refused_in_scope | refused_out_of_scope | avg_cited | avg_seconds |
|---|---|---|---|---|---|---|---|---|
| dev | 69 | 0.49 | 0.62 | 0.01 | 0.00 | 0.25 | 2.3 | 30.5 |

## In-scope answers without the expected citation: 35

| id | in context | refused | cited | problems | question |
|---|---|---|---|---|---|
| q002 | 1 |  | 0 | 1 | Chcę odejść z pracy, jestem w tej firmie od 4 lat. Ile trwa wypowiedzenie? |
| q005 | no |  | 0 | 2 | za co można dostać dyscyplinarkę? |
| q007 | 2 |  | 2 | 2 | maksymalna liczba godzin pracy na dobę |
| q008 | 1 |  | 0 | 1 | ile więcej powinni mi płacić za nadgodziny w nocy albo w niedziele |
| q010 | no |  | 5 | 10 | ile minimum muszę mieć przerwy między zmianami w pracy |
| q011 | 1 |  | 0 | 2 | ile godzin wolnego pod rząd powinienem mieć w każdym tygodniu |
| q019 | 3 |  | 0 | 1 | Odchodzę z firmy i zostało mi trochę urlopu. Czy mi za niego zapłacą? |
| q023 | no |  | 0 | 1 | jak jestem na l4 to jaki procent wypłaty dostanę |
| q025 | 4 |  | 0 | 2 | jakie długi szef może mi ściągać z pensji |
| q028 | 1 |  | 0 | 1 | Przez nieuwagę narobiłem szkód w firmie, ile maksymalnie mogą ode mnie żądać? |
| q031 | no |  | 0 | 1 | W jakich sytuacjach mogę rzucić pracę z dnia na dzień z winy pracodawcy? |
| q035 | no |  | 0 | 1 | Do kiedy muszę wykorzystać rodzicielski? |
| q047 | 3 |  | 0 | 1 | Mam nagłą sytuację rodzinną, ile wolnego mogę dostać w związku z takim zdarzeniem losowym? |
| q049 | 1 |  | 0 | 2 | ile odszkodowania można dostać za wypowiedzenie niezgodne z prawem |
| q050 | 1 |  | 0 | 1 | Dostałem wypowiedzenie i muszę szukać nowej roboty. Czy przysługują mi na to dni wolne? |
| q054 | 1 |  | 0 | 1 | ile lat trzeba posiadać cudzy grunt żeby stał się mój przez zasiedzenie |
| q055 | no |  | 0 | 1 | Z mojej winy sąsiad stracił swoje rzeczy. Czy muszę mu za to zapłacić? |
| q057 | no |  | 5 | 5 | Miałem wypadek, czy mogę się starać o jakąś rekompensatę za ból i cierpienie? |
| q058 | no |  | 5 | 3 | czy do odszkodowania wlicza się też kasa której nie zarobiłem przez szkodę |
| q060 | 3 |  | 0 | 1 | kara w umowie jest strasznie wysoka, da się ją jakoś obniżyć? |
| q061 | 1 |  | 0 | 1 | wytłumacz na czym polega umowa sprzedaży |
| q063 | 1 |  | 0 | 2 | ile wcześniej trzeba dać wypowiedzenie najmu mieszkania |
| q066 | 3 |  | 0 | 2 | czy da się odwołać darowiznę i kiedy |
| q067 | no |  | 4 | 4 | Kto dostaje spadek po osobie która nie napisała testamentu? |
| q069 | 1 |  | 0 | 1 | Chcę sam napisać testament bez notariusza, jak to zrobić żeby był ważny? |
| q072 | 1 |  | 0 | 1 | o co chodzi w umowie o dzieło |
| q073 | 1 |  | 0 | 1 | co właściwie oznacza umowa zlecenie? |
| q075 | no |  | 5 | 3 | Podpisałem umowę ale byłem w błędzie, czy mogę się jeszcze z niej wycofać? |
| q076 | 1 |  | 0 | 1 | ktoś mi groził żebym podpisał umowę, co mogę teraz zrobić |
| q079 | 1 |  | 0 | 1 | Sąsiad ciągle hałasuje i nie mam spokoju we własnym domu, czy wolno mu tak robić? |
| q084 | no |  | 0 | 1 | Dostałem przelew który chyba miał trafić do kogoś innego, muszę oddać te pieniądze? |
| q087 | no |  | 2 | 4 | ile mam czasu na zwrot zakupów z neta |
| q088 | 1 |  | 0 | 2 | od jakiego momentu liczyć termin na odstąpienie od umowy? |
| q093 | no |  | 3 | 5 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? |
| q099 | no |  | 2 | 16 | kiedy przy wadliwym towarze mogę zrezygnować z umowy i chcieć zwrotu pieniędzy |
