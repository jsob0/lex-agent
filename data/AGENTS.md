# data

Project data. `raw/<slug>/` is the snapshot of the acts produced by `make fetch` (format: `src/lex_agent/ingest/AGENTS.md`). The snapshot is committed so that evals run on a fixed version of the text; refreshing it changes eval results. `make extract` re-runs text extraction on the stored PDFs without refetching.

`parsed/<slug>.jsonl` is the provision tree produced by `make parse` (format: `src/lex_agent/parse/AGENTS.md`). It is derived data, committed so that parser changes are reviewable as diffs; regenerate it after changing the parser or `raw/`.
