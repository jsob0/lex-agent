# db

Postgres access: connections, schema migrations and loading the parsed provision trees.

## Structure
- `__init__.py` — `connect()` (psycopg 3 with the pgvector type registered) and `migrate()`.
- `migrations/NNN_*.sql` — schema changes, applied in name order, each once, recorded in `schema_migrations`.
- `provisions.py` — `load_provisions()`: replaces one act's rows in `provisions` from `data/parsed/<slug>.jsonl`.
- `chunks.py` — `index_chunks()`: embeds one act's chunks and their doc2query questions and replaces its rows in `chunks`, `chunk_questions` and `index_meta`; `index_problems()`: why the stored index does not match the settings.

## Contracts
- `provisions` mirrors `Provision` (`src/lex_agent/parse/model.py`) one to one, except `order` → `ord` (`ORDER` is an SQL keyword); `path` and `refs` are JSONB.
- `parent_id` is a foreign key to `provisions.id`; rows are loaded in document order so parents precede children.
- `chunks` mirrors `Chunk` (`src/lex_agent/chunk/`) plus `ord` and `embedding vector(1024)` (bge-m3). `article_id` cascades on delete: reloading provisions drops the act's chunks, and `index_problems()` then reports a count mismatch until `make index`.
- `chunk_questions`: generated questions per chunk (`src/lex_agent/doc2query/`) with their own vectors; `chunk_id` cascades from `chunks`.
- `index_meta`: one row per act — embedding model, strategy, `max_chars`, question set, chunk and question counts. Search refuses to run when it differs from the settings.
- No vector index: exact cosine scan (`<=>`), ~2k chunks and ~9k questions.

## Conventions and pitfalls
- Never edit an applied migration; add a new numbered file. `db/init/` (container start-up) only creates extensions.
- `load_provisions()` deletes an act's rows before inserting: a table with a foreign key to `provisions` must allow that (e.g. `ON DELETE CASCADE`) or be reloaded together.
- `tests/test_db.py` runs in a throwaway schema and is skipped when Postgres is down.
