"""Embed retrieval chunks and their questions into `chunks` / `chunk_questions` (per act)."""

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
    question_set: str = ""  # doc2query set name; "" = no questions


def _embed_all(
    texts: list[str],
    embed: Embed,
    batch: int,
    progress: Callable[[int, int], None] | None,
) -> list[np.ndarray]:
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch):
        vectors.extend(embed(texts[start : start + batch]))
        if progress:
            progress(len(vectors), len(texts))
    if len(vectors) != len(texts):
        raise RuntimeError(f"got {len(vectors)} vectors for {len(texts)} texts")
    return [np.asarray(v, dtype=np.float32) for v in vectors]


def index_chunks(
    conn: psycopg.Connection,
    act: str,
    chunks: list[Chunk],
    embed: Embed,
    spec: IndexSpec,
    questions: dict[str, list[str]] | None = None,
    batch: int = 64,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[int, int]:
    """Embed `chunk.text` (header + body) and the chunks' questions, then replace the act's
    rows; returns (chunks, questions) stored.

    Embedding runs before the transaction, so a failed or interrupted run leaves the
    previous index untouched. `progress` counts chunks and questions together.
    """
    questions = questions or {}
    pairs = [(c.id, i, q) for c in chunks for i, q in enumerate(questions.get(c.id, []))]
    texts = [c.text for c in chunks] + [q for _, _, q in pairs]
    vectors = _embed_all(texts, embed, batch, progress)
    chunk_vectors, question_vectors = vectors[: len(chunks)], vectors[len(chunks) :]

    with conn.transaction(), conn.cursor() as cur:
        cur.execute("DELETE FROM chunks WHERE act = %s", (act,))  # cascades to questions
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
                    v,
                )
                for i, (c, v) in enumerate(zip(chunks, chunk_vectors, strict=True))
            ],
        )
        cur.executemany(
            "INSERT INTO chunk_questions (chunk_id, ord, question, embedding)"
            " VALUES (%s, %s, %s, %s)",
            [(*pair, v) for pair, v in zip(pairs, question_vectors, strict=True)],
        )
        cur.execute(
            "INSERT INTO index_meta (act, embed_model, strategy, max_chars, chunks,"
            " question_set, questions) VALUES (%s, %s, %s, %s, %s, %s, %s)"
            " ON CONFLICT (act) DO UPDATE SET embed_model = EXCLUDED.embed_model,"
            " strategy = EXCLUDED.strategy, max_chars = EXCLUDED.max_chars,"
            " chunks = EXCLUDED.chunks, question_set = EXCLUDED.question_set,"
            " questions = EXCLUDED.questions, built_at = now()",
            (
                act,
                spec.embed_model,
                spec.strategy,
                spec.max_chars,
                len(chunks),
                spec.question_set,
                len(pairs),
            ),
        )
    return len(chunks), len(pairs)


def index_problems(conn: psycopg.Connection, acts: list[str], spec: IndexSpec) -> list[str]:
    """Reasons the stored index does not match `spec` (empty list = ready to search)."""
    meta = {
        row[0]: row[1:]
        for row in conn.execute(
            "SELECT act, embed_model, strategy, max_chars, chunks, question_set, questions"
            " FROM index_meta"
        )
    }
    counts = dict(conn.execute("SELECT act, count(*) FROM chunks GROUP BY act").fetchall())
    q_counts = dict(
        conn.execute(
            "SELECT c.act, count(*) FROM chunk_questions q JOIN chunks c ON c.id = q.chunk_id"
            " GROUP BY c.act"
        ).fetchall()
    )
    problems = []
    for act in acts:
        if act not in meta:
            problems.append(f"{act}: not indexed")
            continue
        model, strategy, max_chars, expected, question_set, expected_q = meta[act]
        built = (model, strategy, max_chars, question_set)
        wanted = (spec.embed_model, spec.strategy, spec.max_chars, spec.question_set)
        if built != wanted:
            problems.append(
                f"{act}: built with {'/'.join(map(str, built))}, settings say "
                f"{'/'.join(map(str, wanted))}"
            )
        if counts.get(act, 0) != expected:
            problems.append(
                f"{act}: {counts.get(act, 0)} chunks, index built with {expected}"
                " (provisions reloaded?)"
            )
        elif q_counts.get(act, 0) != expected_q:
            problems.append(
                f"{act}: {q_counts.get(act, 0)} questions, index built with {expected_q}"
            )
    return problems
