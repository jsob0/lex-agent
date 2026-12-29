# agent

Answers questions that need several provisions at once: splits the question, answers each part with `rag.answer` from its own few sources, merges the answers. Compared with plain RAG by `make eval-multi`.

## Structure
- `__init__.py` — `run_agent()` (search → scope guard → plan → answer per part → `merge()`), limits.
- `plan.py` — `plan()`: splits a question into 1–4 self-contained search questions.
- `tools.py` — `Tools`: `search_law` (used by the agent), `get_article`, `follow_reference`, `references()` (tools for other clients, not called by the agent); all return chunks (`Hit`).

## Contracts
- `merge()` deduplicates sources by chunk id and renumbers the `[n]` markers of every part to the joint list. A refused part stays visible as "part: no answer"; the whole answer is a refusal only if every part is.
- `run_agent()` returns the answer and its trace (`Step`: action, argument, citations found).
- An unusable plan falls back to the question itself.

## Conventions and pitfalls
- Every call passes `NUM_CTX`. Ollama's default window (4096 tokens) silently drops the start of a longer prompt.
- Do not pool the sources of all parts into one prompt: with ~9 sources the model cites worse than with 4.
- The scope guard sees the whole question only. A part that loses its context in the plan can pull sources from an unrelated branch of law.
- Prompts are Polish (data) and must not contain anything derived from eval questions.
