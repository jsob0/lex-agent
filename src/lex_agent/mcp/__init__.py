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

# Best similarity to a chunk text (bge-m3) below which no act covers the query, provided the
# generated questions do not match either: legal terms score low on the questions alone.
TEXT_REJECT_BELOW = 0.55

ActSlug = Literal["kp", "kc", "upk"]
Scope = Literal["likely_covered", "uncertain", "likely_not_covered"]
OpenTools = Callable[[], AbstractContextManager[Tools]]

INSTRUCTIONS = f"""\
Polish law: {", ".join(f"{a.name_en} ({a.slug})" for a in ACTS)}. No other acts are available.
Search in Polish, one legal issue per query; split a question that asks several things and
rephrase when the results miss the point.
Base every statement on the returned provisions and cite them exactly as in `citation`.
If `scope` is "likely_not_covered", say these acts do not answer the question.
The text is an unofficial consolidated version. Tell the user it is not legal advice."""


class FoundProvision(BaseModel):
    citation: str
    text: str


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


def scope_of(question_score: float, text_score: float) -> Scope:
    """Like the scope guard, but it needs both scores to be low and calls no model."""
    if question_score < REJECT_BELOW and text_score < TEXT_REJECT_BELOW:
        return "likely_not_covered"
    return "likely_covered" if question_score >= ACCEPT_FROM else "uncertain"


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
            Field(min_length=3, max_length=500, description="A question or a legal term in Polish"),
        ],
        limit: Annotated[int, Field(ge=1, le=10)] = 5,
    ) -> SearchResult:
        """Find the provisions that may answer a question; read all of them."""
        with _reported(), tools() as t:
            found = t.search_mixed(query, limit)
        return SearchResult(
            scope=scope_of(found.question_score, found.text_score),
            provisions=[FoundProvision(citation=h.citation, text=h.body) for h in found.hits],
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
