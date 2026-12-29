"""Agent tools over the chunk index: search, fetch an article, list and follow references.

Every tool returns chunks (`Hit`), the same units the one-shot answer uses, so sources,
citations and evals work the same for both.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

import psycopg

from lex_agent.acts import ACTS_BY_SLUG
from lex_agent.parse.designation import SUPERSCRIPTS, to_ascii_number
from lex_agent.rag.search import COLUMNS, Hit, search_vector

EmbedOne = Callable[[str], list[float]]
MAX_ARTICLE_CHUNKS = 4  # a few articles are split into many chunks

# "36", "36a", "47^1" or "47¹" (Unicode superscript, see parse/designation.py)
_ARTICLE = re.compile(rf"\d+[a-z]*(?:\^[0-9a-z]+|[{SUPERSCRIPTS}]+)?")


@dataclass(frozen=True)
class Reference:
    """A reference from a source's text to a provision that is in the corpus."""

    target: str  # provision id
    citation: str


class Tools:
    def __init__(self, conn: psycopg.Connection, embed: EmbedOne) -> None:
        self._conn, self._embed = conn, embed

    def search_law(self, query: str, k: int) -> list[Hit]:
        return search_vector(self._conn, self._embed(query), k, "questions")

    def get_article(self, act: str, number: str) -> list[Hit]:
        """Chunks of an article; `number` as a model writes it: "36", "art. 47¹", "47^1"."""
        match = _ARTICLE.search(number)
        if act not in ACTS_BY_SLUG or not match:
            return []
        article_id = f"{act}/art-{to_ascii_number(match.group())}"
        return self._chunks("c.article_id = %s", article_id)

    def follow_reference(self, target: str) -> list[Hit]:
        """Chunks that contain the referenced provision."""
        return self._chunks("%s = ANY(c.provision_ids)", target)

    def references(self, hits: list[Hit]) -> list[Reference]:
        """In-force provisions the hits refer to and that no hit contains yet, in text order."""
        have = {pid for h in hits for pid in h.provision_ids}
        rows = self._conn.execute(
            "SELECT DISTINCT ON (t.id) t.id, t.citation, s.n FROM unnest(%s::text[])"
            " WITH ORDINALITY AS s (id, n) JOIN provisions p ON p.id = s.id"
            " CROSS JOIN jsonb_array_elements(p.refs) AS r"
            " JOIN provisions t ON t.id = r ->> 'target'"
            " WHERE t.status = 'in_force' ORDER BY t.id, s.n",
            ([pid for h in hits for pid in h.provision_ids],),
        ).fetchall()
        rows.sort(key=lambda r: r[2])
        return [Reference(r[0], r[1]) for r in rows if r[0] not in have]

    def _chunks(self, where: str, value: str) -> list[Hit]:
        rows = self._conn.execute(
            f"SELECT {COLUMNS} FROM chunks c WHERE {where} ORDER BY c.ord LIMIT %s",
            (value, MAX_ARTICLE_CHUNKS),
        ).fetchall()
        return [Hit(*r[:3], tuple(r[3]), *r[4:8], 0.0) for r in rows]
