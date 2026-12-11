"""Integration tests against the dev Postgres; skipped when it is not running.

Each test works in a throwaway schema, so the dev data in `public` is untouched.
"""

import uuid
from pathlib import Path

import psycopg
import pytest

from lex_agent.db import connect, migrate
from lex_agent.db.provisions import load_provisions
from lex_agent.parse import read_jsonl

PARSED = Path(__file__).parent.parent / "data" / "parsed"


@pytest.fixture
def conn():
    try:
        connection = connect()
    except psycopg.OperationalError:
        pytest.skip("Postgres is not running (make up)")
    schema = f"test_{uuid.uuid4().hex[:8]}"
    connection.execute(f"CREATE SCHEMA {schema}")
    connection.execute(f"SET search_path TO {schema}, public")
    connection.commit()
    yield connection
    connection.rollback()
    connection.execute(f"DROP SCHEMA {schema} CASCADE")
    connection.commit()
    connection.close()


def test_migrations_apply_once(conn):
    assert migrate(conn)[0] == "001_provisions.sql"
    assert migrate(conn) == []


def test_load_replaces_act_and_keeps_fields(conn):
    migrate(conn)
    provisions = read_jsonl(PARSED / "upk.jsonl")
    assert load_provisions(conn, "upk", provisions) == len(provisions)
    assert load_provisions(conn, "upk", provisions) == len(provisions)

    count = conn.execute("SELECT count(*) FROM provisions WHERE act = 'upk'").fetchone()[0]
    assert count == len(provisions)
    citation, chapter, first_ref = conn.execute(
        "SELECT citation, path -> 0 ->> 'title', refs -> 0 ->> 'target' "
        "FROM provisions WHERE id = 'upk/art-3a/ust-2'"
    ).fetchone()
    assert citation == "art. 3a ust. 2 ustawy o prawach konsumenta"
    assert chapter is None  # headings live on articles only
    assert first_ref == "upk/art-3a/ust-1"
