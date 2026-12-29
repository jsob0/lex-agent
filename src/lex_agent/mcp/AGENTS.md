# mcp

MCP server over stdio: `uv run lex-agent mcp`. Lets any MCP client search the acts and read articles; the client's model writes the answer.

## Structure
- `__init__.py` — `build_server(tools)`: tools `search_law` and `get_article`, result models, `INSTRUCTIONS`; `open_tools()`: connection and index check per call; `serve()`.

## Contracts
- Read-only. Results are structured (`SearchResult`, `ArticleOut`); citations come from the database, never from a model.
- `scope` needs low scores in both rankings to say "likely_not_covered" and calls no model: "uncertain" is left to the client's model.
- A failure the client can explain or fix is a `ToolError` (missing article, database, Ollama or index); other exceptions reach the client without details.
- The server starts without the database or Ollama and reports them on the first call.

## Conventions and pitfalls
- stdout is the protocol channel: never `print()` in code the tools call.
- Models tend to query with legal terms, which the question index alone misses, hence `Tools.search_mixed`. Check changes with `lex-agent eval --set legal --search mixed`.
- Tools are plain functions; the SDK runs them in threads, hence one connection per call.
- `ActSlug` repeats the slugs of `acts.py`, because the tool schema needs literals (checked by a test).
