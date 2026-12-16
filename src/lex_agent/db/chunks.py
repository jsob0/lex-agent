"""Embed retrieval chunks and store them in the `chunks` table (one act at a time)."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import psycopg

from lex_agent.chunk import Chunk

Embed = Callable[[list[str]], list[list[float]]]


@dataclass(frozen=True)
class IndexSpec:
    """How an index is built; stored in `index_meta` and checked before searching."""

    embed_model: str
    strategy: str
    max_chars: int


def index_chunks(
    conn: psycopg.Connection,
    act: str,
    chunks: list[Chunk],
    embed: Embed,
    spec: IndexSpec,
    batch: int = 64,
    progress: Callable[[int, int], None] | None = None,
) -> int:
    """Embed `chunk.text` (header + body) and replace the act's rows; returns the row count.

    Embedding runs before the transaction, so a failed or interrupted run leaves the
    previous index untouched.
    """
    vectors: list[list[float]] = []
    for start in range(0, len(chunks), batch):
        vectors.extend(embed([c.text for c in chunks[start : start + batch]]))
        if progress:
            progress(len(vectors), len(chunks))
    if len(vectors) != len(chunks):
        raise RuntimeError(f"{act}: got {len(vectors)} vectors for {len(chunks)} chunks")

    with conn.transaction(), conn.cursor() as cur:
        cur.execute("DELETE FROM chunks WHERE act = %s", (act,))
        cur.executemany(
            "INSERT INTO chunks (id, act, article_id, provision_ids, ord, label, citation,"
            " header, body, embedding) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            [
                (
                    c.id,
                    c.act,
                    c.article_id,
                    list(c.provision_ids),
                    i,
                    c.label,
                    c.citation,
                    c.header,
                    c.body,
                    np.asarray(v, dtype=np.float32),
                )
                for i, (c, v) in enumerate(zip(chunks, vectors, strict=True))
            ],
        )
        cur.execute(
            "INSERT INTO index_meta (act, embed_model, strategy, max_chars, chunks)"
            " VALUES (%s, %s, %s, %s, %s) ON CONFLICT (act) DO UPDATE SET"
            " embed_model = EXCLUDED.embed_model, strategy = EXCLUDED.strategy,"
            " max_chars = EXCLUDED.max_chars, chunks = EXCLUDED.chunks, built_at = now()",
            (act, spec.embed_model, spec.strategy, spec.max_chars, len(chunks)),
        )
    return len(chunks)


def index_problems(conn: psycopg.Connection, acts: list[str], spec: IndexSpec) -> list[str]:
    """Reasons the stored index does not match `spec` (empty list = ready to search)."""
    meta = {
        row[0]: row[1:]
        for row in conn.execute(
            "SELECT act, embed_model, strategy, max_chars, chunks FROM index_meta"
        )
    }
    counts = dict(conn.execute("SELECT act, count(*) FROM chunks GROUP BY act").fetchall())
    problems = []
    for act in acts:
        if act not in meta:
            problems.append(f"{act}: not indexed")
            continue
        model, strategy, max_chars, expected = meta[act]
        if (model, strategy, max_chars) != (spec.embed_model, spec.strategy, spec.max_chars):
            problems.append(
                f"{act}: built with {model}/{strategy}/{max_chars}, settings say "
                f"{spec.embed_model}/{spec.strategy}/{spec.max_chars}"
            )
        if counts.get(act, 0) != expected:
            problems.append(
                f"{act}: {counts.get(act, 0)} chunks, index built with {expected}"
                " (provisions reloaded?)"
            )
    return problems
