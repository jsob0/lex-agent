# Scope guard eval: score-check

Date: 2026-12-28. Splits: dev, test.

- embedding: `bge-m3`
- search: `questions, question set claude-sonnet-5-5, exact cosine`
- bounds: `refuse below 0.70, accept from 0.80`
- check model: `hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0`

- refused_in_scope: false refusals
- refused_by_score / refused_out_of_scope: out-of-scope questions refused by the score alone / by the whole guard
- model_calls, avg_seconds: questions that needed the model check, and its cost

## By split

| split | n | n_out_of_scope | refused_in_scope | refused_by_score | refused_out_of_scope | model_calls | avg_seconds |
|---|---|---|---|---|---|---|---|
| dev | 69 | 24 | 0.00 | 0.88 | 1.00 | 18 | 5.5 |
| test | 33 | 12 | 0.00 | 0.75 | 1.00 | 10 | 5.9 |

## Errors: 0

| id | split | error | score | decided by | question |
|---|---|---|---|---|---|
