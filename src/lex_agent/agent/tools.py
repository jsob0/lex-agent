"""Tools over the index: search, and an article with the provisions it refers to."""

import re
from collections.abc import Callable
from dataclasses import dataclass

import psycopg

from lex_agent.acts import ACTS_BY_SLUG
from lex_agent.parse.designation import SUPERSCRIPTS, to_ascii_number
from lex_agent.rag.search import Hit, Mixed, search_mixed, search_vector

EmbedOne = Callable[[str], list[float]]

# "36", "36a", "47^1" or "47¹" (Unicode superscript, see parse/designation.py)
_ARTICLE = re.compile(rf"\d+[a-z]*(?:\^[0-9a-z]+|[{SUPERSCRIPTS}]+)?")


@dataclass(frozen=True)
class Reference:
    """A provision in force that an article refers to."""

    act: str
    article: str  # as `get_article` takes it: "47^1"
    citation: str


@dataclass(frozen=True)
class Article:
    citation: str
    status: str  # in_force | repealed | omitted
    text: str
    references: tuple[Reference, ...]


class Tools:
    def __init__(self, conn: psycopg.Connection, embed: EmbedOne) -> None:
        self._conn, self._embed = conn, embed

    def search_law(self, query: str, k: int) -> list[Hit]:
        return search_vector(self._conn, self._embed(query), k, "questions")

    def search_mixed(self, query: str, k: int) -> Mixed:
        """For queries that may use legal terms, i.e. written by another model."""
        return search_mixed(self._conn, self._embed(query), k)

    def get_article(self, act: str, number: str) -> Article | None:
        """A whole article; `number` as a model writes it: "36", "art. 47¹", "47^1"."""
        article_id = article_id_of(act, number)
        row = (
            article_id
            and self._conn.execute(
                "SELECT citation, status, text FROM provisions WHERE id = %s AND kind = 'article'",
                (article_id,),
            ).fetchone()
        )
        if not row:
            return None
        citation, status, text = row
        bodies = [
            r[0]
            for r in self._conn.execute(
                "SELECT body FROM chunks WHERE article_id = %s ORDER BY ord", (article_id,)
            )
        ]
        return Article(citation, status, _join(bodies) or text, self._references(article_id))

    def _references(self, article_id: str) -> tuple[Reference, ...]:
        """In-force provisions of other articles, in the order the text mentions them."""
        rows = self._conn.execute(
            "SELECT t.id, t.citation FROM provisions p"
            " CROSS JOIN jsonb_array_elements(p.refs) WITH ORDINALITY AS r (ref, n)"
            " JOIN provisions t ON t.id = r.ref ->> 'target'"
            " WHERE (p.id = %(id)s OR starts_with(p.id, %(id)s || '/')) AND t.status = 'in_force'"
            " AND t.id <> %(id)s AND NOT starts_with(t.id, %(id)s || '/')"
            " ORDER BY p.ord, r.n",
            {"id": article_id},
        ).fetchall()
        references = []
        for target, citation in rows:
            act, article = target.split("/")[:2]
            if article.startswith("art-"):
                references.append(Reference(act, article.removeprefix("art-"), citation))
        return tuple(dict.fromkeys(references))


def article_id_of(act: str, number: str) -> str | None:
    match = _ARTICLE.search(number)
    if act not in ACTS_BY_SLUG or not match:
        return None
    return f"{act}/art-{to_ascii_number(match.group())}"


def _join(bodies: list[str]) -> str:
    """Chunks of one article; a split list repeats its opening line in every chunk."""
    if not bodies:
        return ""
    opening = bodies[0].split("\n", 1)[0] + "\n"
    return "\n".join([bodies[0], *(b.removeprefix(opening) for b in bodies[1:])])
