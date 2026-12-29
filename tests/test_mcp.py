"""MCP server through an in-memory client (no database, no models)."""

import asyncio
from contextlib import contextmanager
from typing import get_args

import psycopg
from mcp import Client

from lex_agent.acts import ACTS
from lex_agent.agent.tools import Article, Reference
from lex_agent.mcp import ActSlug, build_server, scope_of
from lex_agent.rag.search import Hit, Mixed

HIT = Hit("kp/art-36", "kp", "kp/art-36", (), "art. 36", "art. 36 KP", "h", "Art. 36. X", 0.9)


class FakeTools:
    def search_mixed(self, query, k):
        return Mixed([HIT][:k], 0.85, 0.6) if query != "nic nie ma" else Mixed([], 0.0, 0.0)

    def get_article(self, act, number):
        if number != "36":
            return None
        return Article("art. 36 KP", "in_force", "Art. 36. X", (Reference("kp", "47^1", "c"),))


@contextmanager
def fake():
    yield FakeTools()


@contextmanager
def no_database():
    raise psycopg.OperationalError("connection refused, password=secret")
    yield


def call(name, args, tools=fake):
    async def run():
        async with Client(build_server(tools)) as client:
            return await client.call_tool(name, args)

    return asyncio.run(run())


def test_tools_are_listed_as_read_only():
    async def run():
        async with Client(build_server(fake)) as client:
            return (await client.list_tools()).tools

    tools = asyncio.run(run())
    assert {t.name for t in tools} == {"search_law", "get_article"}
    assert all(t.annotations.read_only_hint and t.output_schema for t in tools)
    assert get_args(ActSlug) == tuple(a.slug for a in ACTS)


def test_search_returns_citations_and_scope():
    result = call("search_law", {"query": "ile trwa wypowiedzenie"}).structured_content
    assert result["scope"] == "likely_covered"
    assert result["provisions"] == [{"citation": "art. 36 KP", "text": "Art. 36. X"}]
    empty = call("search_law", {"query": "nic nie ma"}).structured_content
    assert empty == {"scope": "likely_not_covered", "provisions": []}
    assert scope_of(0.75, 0.5) == scope_of(0.6, 0.7) == "uncertain"


def test_article_and_its_references():
    result = call("get_article", {"act": "kp", "number": "36"}).structured_content
    assert result["status"] == "in_force"
    assert result["references"] == [{"act": "kp", "article": "47^1", "citation": "c"}]


def test_errors_are_readable_and_leak_nothing():
    missing = call("get_article", {"act": "kp", "number": "999"})
    assert missing.is_error and "no article '999' in kp" in missing.content[0].text
    assert call("get_article", {"act": "kk", "number": "148"}).is_error
    assert call("search_law", {"query": "urlop", "limit": 50}).is_error
    down = call("search_law", {"query": "urlop"}, no_database)
    assert down.is_error and "make up" in down.content[0].text
    assert "secret" not in down.content[0].text
