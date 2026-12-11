# db

Postgres access: connections, schema migrations and loading the parsed provision trees.

## Structure
- `__init__.py` — `connect()` (psycopg 3 with the pgvector type registered) and `migrate()`.
- `migrations/NNN_*.sql` — schema changes, applied in name order, each once, recorded in `schema_migrations`.
- `provisions.py` — `load_provisions()`: replaces one act's rows in `provisions` from `data/parsed/<slug>.jsonl`.

## Contracts
- `provisions` mirrors `Provision` (`src/lex_agent/parse/model.py`) one to one, except `order` → `ord` (`ORDER` is an SQL keyword); `path` and `refs` are JSONB.
- `parent_id` is a foreign key to `provisions.id`; rows are loaded in document order so parents precede children.

## Conventions and pitfalls
- Never edit an applied migration; add a new numbered file. `db/init/` (container start-up) only creates extensions.
- `load_provisions()` deletes an act's rows before inserting: a table with a foreign key to `provisions` must allow that (e.g. `ON DELETE CASCADE`) or be reloaded together.
- `tests/test_db.py` runs in a throwaway schema and is skipped when Postgres is down.
