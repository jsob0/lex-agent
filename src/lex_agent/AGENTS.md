# lex_agent

Main package: the `lex-agent` CLI and the registry of acts.

## Structure
- `__init__.py` — CLI (`argparse`): `fetch`, `extract`, `parse`, `load`, `chunk`, `index`, `search`, `ask`, `eval`, `eval-answers`, `smoke`. Subcommand imports are lazy.
- `config.py` — `Settings` (pydantic-settings): `LEX_*` environment variables and `.env`; defaults for the database URL, Ollama host and models.
- `acts.py` — registry of acts (`slug`, ELI, Polish name, genitive and abbreviation, English name, article subdivision § or ust.); `slug` is the key across the project (`kp`, `kc`, `upk`).
- `smoke.py` — one-off smoke test of local models on Polish legal questions (naive regex article split; not a parser).
- `ingest/` — fetching acts from the ELI API and extracting text from PDFs.
- `parse/` — structure parser: provision tree with references.
- `chunk/` — retrieval chunks from provision trees (strategies `article`, `split`).
- `db/` — Postgres: connections, migrations, loading provisions, the chunk index.
- `rag/` — search over the chunk index and one-shot answers with checked citations.
- `eval/` — runs `eval/dataset.jsonl` through retrieval and answers, writes reports to `eval/results/`.
- `llm/` — model clients (Ollama).
