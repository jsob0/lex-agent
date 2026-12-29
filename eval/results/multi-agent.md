# Multi-provision eval: agent

Date: 2026-12-29. Splits: dev, test.

- embedding: `bge-m3`
- search: `questions, question set claude-sonnet-5-5, exact cosine`
- model: `hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0`
- prompt: `v4-source-first`

- context_share / context_complete: expected provisions among the sources (average share / questions with all of them)
- cited_share / cited_complete: the same for the sources cited in the answer
- figures / wrong_figures: numbers in the answers found in some source / those whose cited source does not contain them

## Dev

| system | n | context_share | context_complete | cited_share | cited_complete | figures | wrong_figures | refused | context_chars | avg_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| rag-5 | 13 | 0.65 | 0.46 | 0.56 | 0.31 | 18 | 4 | 0.00 | 3674 | 21.2 |
| agent | 13 | 0.86 | 0.69 | 0.81 | 0.54 | 21 | 2 | 0.00 | 4919 | 36.4 |

## Test

| system | n | context_share | context_complete | cited_share | cited_complete | figures | wrong_figures | refused | context_chars | avg_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| rag-5 | 6 | 0.50 | 0.17 | 0.42 | 0.17 | 7 | 0 | 0.00 | 3650 | 22.5 |
| agent | 6 | 0.67 | 0.33 | 0.67 | 0.33 | 14 | 1 | 0.00 | 4543 | 38.9 |

## Dev by question (cited / in context / expected)

| id | rag-5 | agent | question |
|---|---|---|---|
| m01 | 1 / 3 / 3 | 2 / 3 / 3 | zwolnili mnie dyscyplinarnie bezprawnie, ile odszkodowania dostanę i ile mam czasu żeby iść do sądu |
| m02 | 0 / 0 / 3 | 3 / 3 / 3 | dostałem niesłuszne wypowiedzenie, czego mogę żądać, ile kasy i do kiedy muszę się odwołać |
| m04 | 2 / 2 / 2 | 2 / 2 / 2 | urodziły mi się bliźniaki, ile tygodni macierzyńskiego i ile rodzicielskiego |
| m05 | 1 / 1 / 2 | 1 / 1 / 2 | niechcący zniszczyłem firmowy sprzęt, ile najwyżej zapłacę i po jakim czasie szef już nie może tego ode mnie chcieć |
| m07 | 1 / 1 / 2 | 1 / 1 / 2 | w tej firmie robię 4 lata a wcześniej 7 lat byłem gdzie indziej, ile mam dni urlopu |
| m08 | 2 / 2 / 2 | 2 / 2 / 2 | został mi urlop z zeszłego roku, do kiedy muszą mi go dać i co z nim będzie jak wcześniej odejdę |
| m10 | 2 / 2 / 2 | 2 / 2 / 2 | co się bardziej opłaca za nadgodziny, ile dostanę dodatku a ile wolnego |
| m12 | 1 / 2 / 2 | 2 / 2 / 2 | zmusili mnie groźbami do podpisania umowy, jak to odkręcić i ile mam na to czasu |
| m13 | 1 / 1 / 3 | 2 / 2 / 3 | sąsiad mnie pobił, czy zapłaci za leczenie i za ból i ile lat mam na pozew |
| m15 | 1 / 1 / 2 | 2 / 2 / 2 | ojciec zostawił same długi, do kiedy mogę odrzucić spadek i gdzie to się załatwia |
| m16 | 2 / 2 / 2 | 2 / 2 / 2 | wynajmuję mieszkanie na gębę na 2 lata, czy taka umowa jest ważna i z jakim wyprzedzeniem mogą mi ją wypowiedzieć |
| m17 | 2 / 2 / 3 | 2 / 3 / 3 | buty z neta nie pasują, ile mam dni na zwrot, kiedy oddadzą kasę i kto płaci za odesłanie |
| m19 | 0 / 0 / 2 | 1 / 1 / 2 | zamówiłem meble i stolarz strasznie się guzdrze, mogę zrezygnować i czy muszę mu coś zapłacić |
