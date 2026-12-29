"""Integration tests against the dev Postgres; skipped when it is not running.

Each test works in a throwaway schema, so the dev data in `public` is untouched.
"""

import uuid
from pathlib import Path

import psycopg
import pytest

from lex_agent.agent.tools import Tools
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


def _one_hot(i: int) -> list[float]:
    vector = [0.0] * 1024
    vector[i % 1024] = 1.0
    return vector


def test_index_search_and_staleness(conn):
    from lex_agent.chunk import chunk_act
    from lex_agent.db.chunks import IndexSpec, index_chunks, index_problems
    from lex_agent.rag.search import search_vector

    migrate(conn)
    provisions = read_jsonl(PARSED / "upk.jsonl")
    load_provisions(conn, "upk", provisions)
    chunks = chunk_act(provisions, "split", 1500)
    spec = IndexSpec("fake", "split", 1500, "set")
    # chunk i embeds at dimension i; its question embeds at dimension 500 + i
    questions = {chunks[3].id: ["pytanie o trzeci fragment"]}
    vectors = {c.text: i for i, c in enumerate(chunks)} | {"pytanie o trzeci fragment": 503}

    def embed(batch):
        return [_one_hot(vectors[t]) for t in batch]

    assert index_chunks(conn, "upk", chunks, embed, spec, questions, batch=7) == (len(chunks), 1)
    assert index_problems(conn, ["upk"], spec) == []
    assert index_problems(conn, ["upk"], IndexSpec("bge-m3", "split", 1500))[0].startswith(
        "upk: built with fake/split/1500/set"
    )

    hits = search_vector(conn, _one_hot(5), k=3, mode="text")
    assert hits[0].id == chunks[5].id and abs(hits[0].score - 1.0) < 1e-6
    assert hits[0].provision_ids == chunks[5].provision_ids
    # a chunk without questions falls back to its text score
    assert search_vector(conn, _one_hot(5), k=1, mode="questions")[0].id == chunks[5].id
    # the question vector finds its chunk, which the text vector alone would not
    assert search_vector(conn, _one_hot(503), k=1, mode="questions")[0].id == chunks[3].id
    assert search_vector(conn, _one_hot(503), k=1, mode="text")[0].id != chunks[3].id
    # rrf: chunk 5 is first in both rankings, so it scores 1/61 + 1/61
    mixed = search_vector(conn, _one_hot(503), k=2, mode="mixed")
    assert [h.id for h in mixed] == [
        search_vector(conn, _one_hot(503), k=1, mode=m)[0].id for m in ("questions", "text")
    ]
    rrf = search_vector(conn, _one_hot(5), k=2, mode="rrf")
    assert rrf[0].id == chunks[5].id and abs(rrf[0].score - 2 / 61) < 1e-9

    load_provisions(conn, "upk", provisions)  # cascades: chunks and questions are gone
    assert conn.execute("SELECT count(*) FROM chunk_questions").fetchone()[0] == 0
    assert index_problems(conn, ["upk"], spec) == [
        f"upk: 0 chunks, index built with {len(chunks)} (provisions reloaded?)"
    ]


def test_article_with_status_and_references(conn):
    migrate(conn)
    for slug in ("kc", "kp"):
        load_provisions(conn, slug, read_jsonl(PARSED / f"{slug}.jsonl"))
    tools = Tools(conn, None)
    assert tools.get_article("kp", "20").status == "repealed"
    assert tools.get_article("kp", "9999") is None
    article = tools.get_article("kp", "art. 58")
    assert article.citation == "art. 58 Kodeksu pracy"
    assert all((r.act, r.article) != ("kp", "58") for r in article.references)
    assert len(set(article.references)) == len(article.references)
