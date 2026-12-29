# Lex Agent

An assistant for Polish law that answers questions about the Labour Code (*Kodeks pracy*), the Civil Code (*Kodeks cywilny*) and the Consumer Rights Act (*ustawa o prawach konsumenta*), always cites specific provisions (e.g. *art. 30 § 1 Kodeksu pracy*), and has measured quality.

Polish, with its rich inflection, and the hierarchical structure of legal acts (article → § → point, superscript-numbered insertions like art. 22¹ᶜ) are the core problems the project tackles. Everything runs locally for about $0.

> Educational project – the answers are not legal advice. The texts of the acts come from ISAP unified texts (*teksty ujednolicone*, Sejm ELI API), which are not an official source.

## Stack

| Layer | Choice |
| --- | --- |
| Data | Sejm ELI API (api.sejm.gov.pl) – ISAP unified texts as PDF |
| Core | Python: ingestion, structure-aware chunking, retrieval, hand-written agent, evals |
| Models | Ollama, local: multilingual embeddings (bge-m3), local LLMs (Qwen, Bielik) |
| Database | PostgreSQL + pgvector + full-text search, one database for hybrid search |
| Integration | MCP server exposing `search_law` and `get_article` |

## Quick start

Requirements: Docker, [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com).

```bash
make up       # Postgres 17 + pgvector
make models   # bge-m3, qwen3.5:4b, Bielik 4.5B (~10 GB)
make fetch    # fetch the acts from the ELI API into data/raw/
make parse    # build provision trees in data/parsed/
make load     # apply DB migrations and load the provision trees
make index    # embed chunks and their generated questions (~50 min on an iGPU)
make smoke    # smoke test of embeddings and LLMs
make test
uv run lex-agent ask "ile trwa wypowiedzenie po 4 latach pracy?"
uv run lex-agent agent "zwolnili mnie bezprawnie, ile dostanę odszkodowania i do kiedy iść do sądu?"
make eval     # retrieval metrics; reports in eval/results/
```

Without a native Ollama: `docker compose --profile ollama up -d`.

## MCP server

`lex-agent mcp` serves two read-only tools over stdio: `search_law` (provisions for a question, with exact citations and a hint when the acts do not cover it) and `get_article` (full text, status, references). The client's own model writes the answer. It needs the database, the index and Ollama with bge-m3. For Claude Code:

```bash
claude mcp add lex-agent -- uv run --directory /absolute/path/to/lex-agent lex-agent mcp
```

## Roadmap

- [x] Fetch the 3 acts and extract clean text; smoke-test local models – [notes](docs/notes/01-data-source-and-models.md)
- [x] Structure parser: article → § → point → letter, with headings, statuses and resolved cross-references – [notes](docs/notes/02-structure-parser.md)
- [x] Embeddings, vector search, baseline RAG with citations
- [x] Eval dataset (questions with expected provisions) and harness: recall@k, citation correctness – [eval set](eval/README.md)
- [x] Generated layperson questions per chunk (doc2query) as the search index
- [ ] LLM-as-judge for answers
- [ ] Hybrid search: BM25 with Polish lemmatization + vectors + reranker
- [x] Agent for questions that need several provisions; agent vs RAG evaluation – [notes](docs/notes/04-agent-and-citations.md)
- [x] MCP server: search and article texts for any MCP client
- [x] Out-of-scope refusal and disclaimer
- [ ] Observability, prompt injection tests
