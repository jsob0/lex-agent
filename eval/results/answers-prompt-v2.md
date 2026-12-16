# Answer eval: prompt-v2

Date: 2026-12-16. Splits: dev.

- embedding: `bge-m3`
- chunks: `split 1500`
- context: `top 5`
- answer model: `hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0`
- prompt: `v2`
- questions: `73`

- cited_expected: a cited source contains an expected provision (citation correctness)
- cited_expected_when_retrieved: the same, only where the expected provision was in the context (the answer step alone)
- valid_citations: an answer (not a refusal) with no citation problems

## By split

| split | n | cited_expected | cited_expected_when_retrieved | valid_citations | refused_in_scope | refused_out_of_scope | avg_cited | avg_seconds |
|---|---|---|---|---|---|---|---|---|
| dev | 69 | 0.29 | 0.36 | 0.16 | 0.00 | 0.25 | 1.1 | 18.9 |

## In-scope answers without the expected citation: 49

| id | in context | refused | cited | problems | question |
|---|---|---|---|---|---|
| q001 | 5 |  | 0 | 1 | pracuję już 12 lat, ile urlopu mam w ciągu roku |
| q002 | 1 |  | 0 | 1 | Chcę odejść z pracy, jestem w tej firmie od 4 lat. Ile trwa wypowiedzenie? |
| q004 | 1 |  | 0 | 1 | Spodziewam się bliźniaków i zastanawiam się ile będę miała macierzyńskiego |
| q005 | no |  | 0 | 1 | za co można dostać dyscyplinarkę? |
| q008 | 1 |  | 0 | 1 | ile więcej powinni mi płacić za nadgodziny w nocy albo w niedziele |
| q010 | no |  | 0 | 1 | ile minimum muszę mieć przerwy między zmianami w pracy |
| q011 | 1 |  | 0 | 1 | ile godzin wolnego pod rząd powinienem mieć w każdym tygodniu |
| q016 | 1 |  | 0 | 1 | Dostałem wypowiedzenie, ile mam czasu żeby się odwołać do sądu pracy |
| q022 | 1 |  | 0 | 1 | na jak długo mogę iść na wychowawczy? |
| q023 | no |  | 1 | 5 | jak jestem na l4 to jaki procent wypłaty dostanę |
| q025 | 4 |  | 0 | 1 | jakie długi szef może mi ściągać z pensji |
| q026 | 4 |  | 0 | 1 | Czy jest jakaś minimalna kwota która musi mi zostać z wypłaty po potrąceniach? |
| q029 | 1 |  | 0 | 1 | Mam jeszcze kilka lat do emerytury, czy pracodawca może mnie normalnie zwolnić? |
| q031 | no |  | 0 | 1 | W jakich sytuacjach mogę rzucić pracę z dnia na dzień z winy pracodawcy? |
| q032 | 1 |  | 0 | 1 | ile dni okazjonalnej pracy zdalnej jest na rok |
| q034 | 1 |  | 0 | 1 | urlop ojcowski ile trwa |
| q035 | no |  | 0 | 1 | Do kiedy muszę wykorzystać rodzicielski? |
| q037 | 1 |  | 0 | 1 | czy każdy nowy pracownik musi robić badania przed rozpoczęciem pracy? |
| q043 | 5 |  | 1 | 2 | Jestem na urlopie i szef chce żebym wrócił do pracy, ma do tego prawo? |
| q044 | 2 |  | 0 | 1 | chcę wziąć bezpłatny urlop, czy szef musi się zgodzić |
| q046 | 1 |  | 0 | 1 | czy szef ma prawo sprawdzać pracowników alkomatem |
| q047 | 3 |  | 0 | 1 | Mam nagłą sytuację rodzinną, ile wolnego mogę dostać w związku z takim zdarzeniem losowym? |
| q049 | 1 |  | 0 | 1 | ile odszkodowania można dostać za wypowiedzenie niezgodne z prawem |
| q050 | 1 |  | 0 | 1 | Dostałem wypowiedzenie i muszę szukać nowej roboty. Czy przysługują mi na to dni wolne? |
| q054 | 1 |  | 0 | 1 | ile lat trzeba posiadać cudzy grunt żeby stał się mój przez zasiedzenie |
| q055 | no |  | 2 | 5 | Z mojej winy sąsiad stracił swoje rzeczy. Czy muszę mu za to zapłacić? |
| q057 | no |  | 2 | 3 | Miałem wypadek, czy mogę się starać o jakąś rekompensatę za ból i cierpienie? |
| q058 | no |  | 5 | 0 | czy do odszkodowania wlicza się też kasa której nie zarobiłem przez szkodę |
| q060 | 3 |  | 0 | 1 | kara w umowie jest strasznie wysoka, da się ją jakoś obniżyć? |
| q064 | 3 |  | 0 | 1 | Wynajmuję mieszkanie, kto powinien płacić za drobne naprawy ja czy właściciel? |
| q066 | 3 |  | 0 | 1 | czy da się odwołać darowiznę i kiedy |
| q067 | no |  | 5 | 3 | Kto dostaje spadek po osobie która nie napisała testamentu? |
| q069 | 1 |  | 0 | 1 | Chcę sam napisać testament bez notariusza, jak to zrobić żeby był ważny? |
| q072 | 1 |  | 0 | 1 | o co chodzi w umowie o dzieło |
| q073 | 1 |  | 0 | 1 | co właściwie oznacza umowa zlecenie? |
| q075 | no |  | 5 | 4 | Podpisałem umowę ale byłem w błędzie, czy mogę się jeszcze z niej wycofać? |
| q076 | 1 |  | 0 | 1 | ktoś mi groził żebym podpisał umowę, co mogę teraz zrobić |
| q078 | 1 |  | 1 | 1 | Kupujący dał zadatek a teraz rezygnuje z zakupu. Co z tymi pieniędzmi? |
| q079 | 1 |  | 0 | 1 | Sąsiad ciągle hałasuje i nie mam spokoju we własnym domu, czy wolno mu tak robić? |
| q084 | no |  | 0 | 1 | Dostałem przelew który chyba miał trafić do kogoś innego, muszę oddać te pieniądze? |
| q087 | no |  | 2 | 2 | ile mam czasu na zwrot zakupów z neta |
| q088 | 1 |  | 0 | 1 | od jakiego momentu liczyć termin na odstąpienie od umowy? |
| q090 | 1 |  | 0 | 1 | Odesłałem zakupy do sklepu, ile mają czasu na oddanie mi kasy? |
| q091 | 4 |  | 2 | 1 | kto pokrywa koszt przesyłki zwrotnej przy zwrocie zakupów |
| q093 | no |  | 0 | 1 | Zamówiłam coś na swój wymiar i jednak chcę to oddać, czy mogę? |
| q094 | 1 |  | 0 | 1 | jak mam poinformować sklep że odstępuję od umowy |
| q096 | 1 |  | 0 | 1 | Złożyłem reklamację i sklep nie odpisał w wymaganym terminie. Co to dla mnie oznacza? |
| q097 | 1 |  | 0 | 1 | jak długo po zakupie sklep odpowiada za wady produktu |
| q099 | no |  | 0 | 1 | kiedy przy wadliwym towarze mogę zrezygnować z umowy i chcieć zwrotu pieniędzy |
