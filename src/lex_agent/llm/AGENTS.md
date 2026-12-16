# llm

Clients for language and embedding models.

## Structure
- `ollama.py` — `Ollama.embed()` and `Ollama.chat()` (no streaming, `think: False`); host from `Settings.ollama_host` (`LEX_OLLAMA_HOST`).

## Conventions and pitfalls
- Ollama's default context is 4096 tokens; longer RAG prompts need `num_ctx` in `options` (answer prompts with 5 chunks take ~1–1.5k tokens with Bielik).
- Pass `max_tokens` (`num_predict`) for generation in loops/evals: a model stuck repeating itself otherwise runs until the HTTP timeout. `ChatResult.truncated` tells when the cap was hit.
- `schema` (JSON schema → Ollama `format`) constrains decoding; a reply cut by `max_tokens` can still be invalid JSON.
