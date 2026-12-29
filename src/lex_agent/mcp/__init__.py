"""MCP server (stdio): the search index and the texts of the acts as tools for any MCP client.

It exposes retrieval, not `ask`: the client's own model writes the answer, so it needs the
provisions, their exact citations and a hint when the question is out of scope.
"""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from typing import Annotated, Literal

import httpx
import psycopg
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from lex_agent.acts import ACTS
from lex_agent.agent.tools import Tools
from lex_agent.config import get_settings
from lex_agent.db import connect
from lex_agent.db.chunks import index_problems
from lex_agent.llm.ollama import Ollama
from lex_agent.rag.cli import index_spec
from lex_agent.rag.guard import ACCEPT_FROM, REJECT_BELOW

ActSlug = Literal["kp", "kc", "upk"]
Scope = Literal["likely_covered", "uncertain", "likely_not_covered"]
OpenTools = Callable[[], AbstractContextManager[Tools]]

INSTRUCTIONS = f"""\
Polish law: {", ".join(f"{a.name_en} ({a.slug})" for a in ACTS)}. No other acts are available.
Search in everyday Polish, the way a layperson would ask ("szef mnie zwolnił, czego mogę żądać"),
not in legal terms: the index is made of such questions. One legal issue per query; split a
question that asks several things and rephrase when the results miss the point.
Base every statement on the returned provisions and cite them exactly as in `citation`.
If `scope` is "likely_not_covered", say these acts do not answer the question.
The text is an unofficial consolidated version. Tell the user it is not legal advice."""


class FoundProvision(BaseModel):
    citation: str
    text: str
    score: float = Field(description="Similarity to the query, 0-1")


class SearchResult(BaseModel):
    scope: Scope = Field(description="Whether these acts seem to cover the query at all")
    provisions: list[FoundProvision]


class ReferenceOut(BaseModel):
    act: str
    article: str
    citation: str


class ArticleOut(BaseModel):
    citation: str
    status: str = Field(description="in_force, repealed or omitted")
    text: str
    references: list[ReferenceOut] = Field(
        description="Provisions the article refers to; fetch them with get_article"
    )


def scope_of(score: float) -> Scope:
    """The scope guard's bounds, without its model call for the scores in between."""
    if score < REJECT_BELOW:
        return "likely_not_covered"
    return "likely_covered" if score >= ACCEPT_FROM else "uncertain"


@contextmanager
def open_tools() -> Iterator[Tools]:
    """One connection per call: calls run in threads, and the database may restart in between."""
    ollama, spec = Ollama(timeout=60), index_spec()
    with connect() as conn:
        problems = index_problems(conn, [a.slug for a in ACTS], spec)
        if problems:
            raise ToolError("The index is not ready, run `make index`: " + "; ".join(problems))
        yield Tools(conn, lambda text: ollama.embed(spec.embed_model, [text])[0])


@contextmanager
def _reported() -> Iterator[None]:
    """Name the missing service; other exceptions reach the client without details."""
    try:
        yield
    except psycopg.OperationalError as e:
        raise ToolError("The database is not available, run `make up`.") from e
    except psycopg.errors.UndefinedTable as e:
        raise ToolError("The database is empty, run `make load` and `make index`.") from e
    except httpx.HTTPError as e:
        model = get_settings().embed_model
        raise ToolError(f"Ollama is not available or has no model {model}.") from e


def build_server(tools: OpenTools = open_tools) -> MCPServer:
    server = MCPServer("lex-agent", instructions=INSTRUCTIONS)
    read_only = ToolAnnotations(read_only_hint=True, open_world_hint=False)

    @server.tool(title="Search Polish law", annotations=read_only)
    def search_law(
        query: Annotated[
            str,
            Field(min_length=3, max_length=500, description="A question in everyday Polish"),
        ],
        limit: Annotated[int, Field(ge=1, le=10)] = 5,
    ) -> SearchResult:
        """Find the provisions that answer a question, best first."""
        with _reported(), tools() as t:
            hits = t.search_law(query, limit)
        return SearchResult(
            scope=scope_of(hits[0].score if hits else 0.0),
            provisions=[
                FoundProvision(citation=h.citation, text=h.body, score=round(h.score, 3))
                for h in hits
            ],
        )

    @server.tool(title="Get an article", annotations=read_only)
    def get_article(
        act: Annotated[
            ActSlug, Field(description=", ".join(f"{a.slug} = {a.name_en}" for a in ACTS))
        ],
        number: Annotated[
            str, Field(max_length=20, description='Article number: "36", "22^1a" or "22¹ᵃ"')
        ],
    ) -> ArticleOut:
        """Get the full text of one article, its status and the provisions it refers to."""
        with _reported(), tools() as t:
            article = t.get_article(act, number)
        if article is None:
            raise ToolError(f"There is no article {number!r} in {act}.")
        return ArticleOut.model_validate(article, from_attributes=True)

    return server


def serve() -> None:
    build_server().run()
