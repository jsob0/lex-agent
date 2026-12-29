"""Exact search over `chunks` and their doc2query questions (no ANN index).

Modes:
- `text`: cosine similarity of the query to the chunk text (header + body).
- `questions`: the best cosine similarity of the query to the chunk's generated questions;
  chunks without questions fall back to their text score.
- `rrf`: reciprocal rank fusion of the two rankings, sum of 1 / (60 + rank). It fuses
  positions, not scores: question-to-question similarity runs higher than
  question-to-statute, so raw scores of the two are not comparable.

On the dev split `questions` ranks best (recall@5 0.96 vs 0.80 text, 0.93 rrf), hence the
default; `eval/results/` has the reports.
"""

from dataclasses import dataclass
from typing import Literal

import numpy as np
import psycopg

Mode = Literal["text", "questions", "rrf"]
MODES: tuple[Mode, ...] = ("text", "questions", "rrf")
DEFAULT_MODE: Mode = "questions"
RRF_K = 60


@dataclass(frozen=True)
class Hit:
    """A retrieved chunk with its ranking score (cosine in `text`/`questions`, RRF sum in `rrf`)."""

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


_COLUMNS = "c.id, c.act, c.article_id, c.provision_ids, c.label, c.citation, c.header, c.body"

# `<=>` is pgvector's cosine distance (1 − cosine). Ties are broken by id so runs repeat.
_TEXT = "1 - (c.embedding <=> %(q)s)"
_BEST_QUESTION = (
    "best AS (SELECT chunk_id, max(1 - (embedding <=> %(q)s)) AS s"
    " FROM chunk_questions GROUP BY chunk_id)"
)
_QUESTION = f"coalesce(best.s, {_TEXT})"

_SQL: dict[Mode, str] = {
    "text": f"SELECT {_COLUMNS}, {_TEXT} AS score FROM chunks c"
    " ORDER BY c.embedding <=> %(q)s, c.id LIMIT %(k)s",
    "questions": f"WITH {_BEST_QUESTION}"
    f" SELECT {_COLUMNS}, {_QUESTION} AS score"
    " FROM chunks c LEFT JOIN best ON best.chunk_id = c.id"
    " ORDER BY score DESC, c.id LIMIT %(k)s",
    "rrf": f"WITH {_BEST_QUESTION}, ranked AS (SELECT c.id,"
    f" row_number() OVER (ORDER BY {_TEXT} DESC, c.id) AS r_text,"
    f" row_number() OVER (ORDER BY {_QUESTION} DESC, c.id) AS r_q"
    " FROM chunks c LEFT JOIN best ON best.chunk_id = c.id)"
    f" SELECT {_COLUMNS}, 1.0 / (%(rrf_k)s + r_text) + 1.0 / (%(rrf_k)s + r_q) AS score"
    " FROM chunks c JOIN ranked USING (id) ORDER BY score DESC, c.id LIMIT %(k)s",
}


def search_vector(
    conn: psycopg.Connection, vector: list[float], k: int = 5, mode: Mode = DEFAULT_MODE
) -> list[Hit]:
    """Top-k chunks for an already embedded query."""
    query = np.asarray(vector, dtype=np.float32)
    rows = conn.execute(_SQL[mode], {"q": query, "k": k, "rrf_k": RRF_K}).fetchall()
    return [Hit(*row[:3], tuple(row[3]), *row[4:8], float(row[8])) for row in rows]
