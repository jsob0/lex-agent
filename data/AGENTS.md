# data

Project data. `raw/<slug>/` is the snapshot of the acts produced by `make fetch` (format: `src/lex_agent/ingest/AGENTS.md`). The snapshot is committed so that evals run on a fixed version of the text; refreshing it changes eval results. `make extract` re-runs text extraction on the stored PDFs without refetching.

`parsed/<slug>.jsonl` is the provision tree produced by `make parse` (format: `src/lex_agent/parse/AGENTS.md`). It is derived data, committed so that parser changes are reviewable as diffs; regenerate it after changing the parser or `raw/`.

`questions/<set>.jsonl` holds hypothetical layperson questions per retrieval chunk (doc2query), generated once with an LLM from `questions/prompt.txt` and committed as frozen data, so indexing needs no API key and evals are reproducible. Rows are `{"chunk", "hash", "questions"}`; the hash ties them to the chunk text they were written for (format and staleness: `src/lex_agent/doc2query/AGENTS.md`). The `claude-sonnet-5-5` set covers the `split` 1500 chunks of all three acts, 5 questions each.
