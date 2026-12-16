"""Vector search over the `chunks` table (exact cosine, no ANN index)."""

from dataclasses import dataclass

import numpy as np
import psycopg


@dataclass(frozen=True)
class Hit:
    """A retrieved chunk with its similarity to the query (cosine, 1 = identical)."""

    id: str
    act: str
    article_id: str
    provision_ids: tuple[str, ...]
    label: str
    citation: str
    header: str
    body: str
    score: float

    @property
    def text(self) -> str:
        return f"{self.header}\n{self.body}"


def search_vector(conn: psycopg.Connection, vector: list[float], k: int = 5) -> list[Hit]:
    """Top-k chunks by cosine similarity to an already embedded query.

    `<=>` is pgvector's cosine distance (1 − cosine). bge-m3 vectors are unit length, so
    the negative inner product `<#>` would give the same order; cosine keeps the score
    meaningful even for a model that does not normalise.
    """
    query = np.asarray(vector, dtype=np.float32)
    rows = conn.execute(
        "SELECT id, act, article_id, provision_ids, label, citation, header, body,"
        " 1 - (embedding <=> %s) AS score FROM chunks ORDER BY embedding <=> %s, id LIMIT %s",
        (query, query, k),
    ).fetchall()
    return [Hit(*row[:3], tuple(row[3]), *row[4:8], float(row[8])) for row in rows]
