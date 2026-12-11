"""Postgres access: connections and schema migrations."""

from importlib.resources import files

import psycopg
from pgvector.psycopg import register_vector

from lex_agent.config import get_settings

_MIGRATIONS = files("lex_agent.db") / "migrations"


def connect(url: str | None = None) -> psycopg.Connection:
    """Open a connection with the pgvector type registered (vector columns <-> numpy)."""
    conn = psycopg.connect(url or get_settings().database_url)
    register_vector(conn)
    return conn


def migrate(conn: psycopg.Connection) -> list[str]:
    """Apply `migrations/NNN_*.sql` files not applied yet, in order; returns their names.

    Each file runs once, in its own transaction, and is recorded in `schema_migrations`.
    Never edit an applied file; add a new one instead.
    """
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
    conn.commit()
    applied = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
    done = []
    for migration in sorted(_MIGRATIONS.iterdir(), key=lambda f: f.name):
        if not migration.name.endswith(".sql") or migration.name in applied:
            continue
        with conn.transaction():
            conn.execute(migration.read_text(encoding="utf-8"))
            conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (migration.name,))
        done.append(migration.name)
    return done
