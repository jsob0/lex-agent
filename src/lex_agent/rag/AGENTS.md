# rag

One-shot retrieval-augmented answering: the baseline that later retrieval changes and the agent are measured against.

## Structure
- `search.py` — `Hit`, `search_vector(conn, vector, k, mode)`: exact top-k over `chunks`; `mode` ranks by chunk text, by the best doc2query question (default), by both in turns (`mixed`, `search_mixed()`) or by their rank fusion.
- `answer.py` — prompt (`SYSTEM_PROMPT`, few-shot examples, `PROMPT_VERSION`), reply schema (`answer_schema()`) and `render()` of the JSON reply into text with `[n]` markers, `answer(question, hits, llm, model)` → `Answer`.
- `guard.py` — scope guard: `check_scope(question, hits, llm, model)` → `Verdict` (similarity bounds, one short model call in between), `guarded_answer()` = guard + `answer()`.
- `citations.py` — `cited()` and `check_citations()`: source markers `[n]` in answers; `unsourced_articles()`: articles named in the text but absent from the sources; `figures()`: numbers attributed to a source that does not contain them (used by evals).
- `cli.py` — `index`, `search`, `ask`, `agent` commands (`--search text|questions|mixed|rrf`): wiring of settings, database and Ollama, printing.

## Contracts
- The model sees numbered blocks `[1] <header>\n<body>` and cites them as `[n]`; code maps markers to `Hit.citation`. Markers are validated (in range, at least one, every paragraph cited) and problems are reported, never fixed silently.
- The model replies in JSON constrained by `answer_schema()`: `odmowa` (refusal flag) and up to 4 sentences, each with source numbers limited to the blocks given. Code renders it; a refusal becomes `NO_ANSWER` and is not checked for citations. A reply that is not valid JSON (cut by `max_tokens`) is kept as raw text and reported.
- The guard works on `questions` scores only; `text` and `rrf` are answered unguarded. Its bounds belong to the embedding model and the question set: re-measure with `make eval-guard` when either changes.
- `DISCLAIMER` is printed by the caller after every answer; it is not part of the prompt.
- Generated questions only rank chunks; the answering model sees the chunk text, never the questions.
- Search embeds the query with the same model as the index; the CLI refuses to search when `index_problems()` (`db/chunks.py`) reports a mismatch.

## Conventions and pitfalls
- `answer()` takes the hits instead of searching, so evals and the agent can supply their own retrieval.
- Prompts and refusal text are Polish (data); code, comments and docs are English.
- Temperature 0: answers are reproducible enough to compare runs.
