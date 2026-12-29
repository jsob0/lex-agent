"""Minimal client for the Ollama HTTP API (embeddings and chat, no streaming)."""

from dataclasses import dataclass

import httpx

from lex_agent.config import get_settings


@dataclass(frozen=True)
class ChatResult:
    content: str
    prompt_tokens: int
    output_tokens: int
    seconds: float
    truncated: bool = False  # generation stopped at the token limit, not by the model

    @property
    def tokens_per_second(self) -> float:
        return self.output_tokens / self.seconds if self.seconds else 0.0


class Ollama:
    def __init__(self, host: str | None = None, timeout: float = 600) -> None:
        self._client = httpx.Client(base_url=host or get_settings().ollama_host, timeout=timeout)

    def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        resp = self._client.post("/api/embed", json={"model": model, "input": texts})
        resp.raise_for_status()
        return resp.json()["embeddings"]

    def chat(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.0,
        max_tokens: int | None = None,
        schema: dict | None = None,
        num_ctx: int | None = None,
    ) -> ChatResult:
        """One non-streaming chat call.

        `max_tokens` caps the output (Ollama `num_predict`): without it a model stuck in a
        repetition loop generates until the HTTP timeout. `schema` (JSON schema) constrains
        decoding: the reply is guaranteed to match it, unless cut by `max_tokens`.
        `num_ctx` sets the context window: Ollama silently drops the start of a prompt that
        does not fit (4096 tokens by default).
        """
        options: dict = {"temperature": temperature}
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        if num_ctx is not None:
            options["num_ctx"] = num_ctx
        body = {
            "model": model,
            "messages": messages,
            "stream": False,
            # Reasoning models (e.g. qwen3.5) otherwise return a long "thinking" section.
            "think": False,
            "options": options,
        }
        if schema is not None:
            body["format"] = schema
        resp = self._client.post("/api/chat", json=body)
        resp.raise_for_status()
        data = resp.json()
        return ChatResult(
            content=data["message"]["content"],
            prompt_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
            seconds=data.get("total_duration", 0) / 1e9,
            truncated=data.get("done_reason") == "length",
        )
