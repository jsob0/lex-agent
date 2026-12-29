# mcp

MCP server over stdio: `uv run lex-agent mcp`. Lets any MCP client search the acts and read articles; the client's model writes the answer.

## Structure
- `__init__.py` — `build_server(tools)`: tools `search_law` and `get_article`, result models, `INSTRUCTIONS`; `open_tools()`: connection and index check per call; `serve()`.

## Contracts
- Read-only. Results are structured (`SearchResult`, `ArticleOut`); citations come from the database, never from a model.
- `scope` uses the bounds of `rag/guard.py` on the best score, without the guard's model call: "uncertain" is left to the client's model.
- A failure the client can explain or fix is a `ToolError` (missing article, database, Ollama or index); other exceptions reach the client without details.
- The server starts without the database or Ollama and reports them on the first call.

## Conventions and pitfalls
- stdout is the protocol channel: never `print()` in code the tools call.
- The index consists of colloquial questions, so formal queries, which models tend to write, can miss badly; `INSTRUCTIONS` ask for everyday Polish.
- Tools are plain functions; the SDK runs them in threads, hence one connection per call.
- `ActSlug` repeats the slugs of `acts.py`, because the tool schema needs literals (checked by a test).
