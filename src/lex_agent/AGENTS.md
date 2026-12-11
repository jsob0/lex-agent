# lex_agent

Main package: the `lex-agent` CLI and the registry of acts.

## Structure
- `__init__.py` — CLI (`argparse`): `fetch`, `extract`, `parse`, `smoke`. Subcommand imports are lazy.
- `acts.py` — registry of acts (`slug`, ELI, Polish name, genitive and abbreviation, English name, article subdivision § or ust.); `slug` is the key across the project (`kp`, `kc`, `upk`).
- `smoke.py` — one-off smoke test of local models on Polish legal questions (naive regex article split; not a parser).
- `ingest/` — fetching acts from the ELI API and extracting text from PDFs.
- `parse/` — structure parser: provision tree with references.
- `llm/` — model clients (Ollama).
