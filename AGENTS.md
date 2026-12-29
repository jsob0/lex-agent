# lex-agent

RAG assistant/agent for Polish law (Labour Code, Civil Code, Consumer Rights Act) that cites provisions and is measured with evals. Design notes and findings: `docs/notes/`.

## Structure
- `src/lex_agent/` — Python package (CLI, ingestion, parser, database, model clients).
- `data/raw/` — raw texts of the acts fetched from the ELI API (frozen snapshot, committed).
- `data/parsed/` — provision trees produced by `make parse` (committed, so parser changes show up as diffs).
- `data/questions/` — generated layperson questions per chunk (doc2query), frozen data used by `make index`.
- `db/init/` — SQL run on the first start of the Postgres container (extensions).
- `eval/` — eval set (`dataset.jsonl`, see its README) and measurement reports (`results/`).
- `tests/` — pytest tests.
- `docs/notes/` — numbered notes on design decisions and measurements.
- `docker-compose.yml` — `db` (Postgres 17 + pgvector); `ollama` only in the `ollama` profile.

## Conventions and pitfalls
- Python 3.13, dependencies via `uv`. Configuration: `LEX_*` variables or `.env` (see `.env.example`, `src/lex_agent/config.py`).
- Local development uses a native Ollama (iGPU) on `localhost:11434`; the `ollama` profile container would take the same port.
- The set of acts is frozen (`src/lex_agent/acts.py`); extending it is a separate decision.
- Changes in `db/init/` apply only to a fresh volume (`docker compose down -v`).

## Commands
- `make up | fetch | extract | parse | load | chunk | index | eval | eval-guard | eval-multi | eval-answers | smoke | test | lint` — see `Makefile`.
- `uv run lex-agent search "…"` (top chunks) and `uv run lex-agent ask "…"` (answer with citations), `uv run lex-agent agent "…"` (the same for questions that need several provisions); all need `make index`.
- `uv run lex-agent mcp` — MCP server over stdio (`src/lex_agent/mcp/`).
