"""Smoke test of local models: can the embeddings and LLMs handle Polish law?

Deliberately naive article split (regex on "Art. N."); not a substitute for a structure parser.
Queries and the system prompt are in Polish because the assistant works on Polish text.
"""

import math
import re
import time
from pathlib import Path

from lex_agent.llm.ollama import Ollama

EMBED_MODEL = "bge-m3"
CHAT_MODELS = ("qwen3.5:4b", "hf.co/speakleash/Bielik-4.5B-v3.0-Instruct-GGUF:Q8_0")
MAX_ARTICLE_CHARS = 2000

# Colloquial questions that deliberately avoid the wording of the provision.
QUERIES: tuple[tuple[str, str], ...] = (
    ("Ile dni urlopu wypoczynkowego mi przysługuje?", "kp 154"),
    ("Jaki jest okres wypowiedzenia umowy o pracę po 3 latach pracy?", "kp 36"),
    ("Szef nie płaci za nadgodziny – co mi się należy?", "kp 151[1]"),
    ("Kupiłem buty przez internet. W ile dni mogę je oddać bez podania przyczyny?", "upk 27"),
    ("Czy pracodawca może sprawdzić, czy jestem trzeźwy?", "kp 22[1c]"),
    ("Po jakim czasie przedawnia się roszczenie o zaległą pensję?", "kp 291"),
)

SYSTEM_PROMPT = (
    "Jesteś asystentem prawnym. Odpowiadasz po polsku, zwięźle (2–4 zdania), wyłącznie "
    "na podstawie podanych przepisów. Zawsze wskazujesz konkretny przepis w formacie "
    "„art. X § Y Kodeksu pracy” lub „art. X ust. Y ustawy o prawach konsumenta”."
)

_ARTICLE_START = re.compile(r"^Art\. (\d+(?:\[[0-9a-z]+\])?)\. ", re.M)


def split_articles(slug: str, raw_dir: Path) -> dict[str, str]:
    text = (raw_dir / slug / "text.txt").read_text(encoding="utf-8")
    matches = list(_ARTICLE_START.finditer(text))
    articles = {}
    for m, nxt in zip(matches, matches[1:] + [None], strict=True):
        body = text[m.start() : nxt.start() if nxt else len(text)]
        articles[f"{slug} {m.group(1)}"] = body.replace("\n", " ")[:MAX_ARTICLE_CHARS]
    return articles


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def run_embeddings(ollama: Ollama, articles: dict[str, str]) -> None:
    ids = list(articles)
    start = time.perf_counter()
    vectors: list[list[float]] = []
    for i in range(0, len(ids), 32):
        vectors += ollama.embed(EMBED_MODEL, [articles[k] for k in ids[i : i + 32]])
    elapsed = time.perf_counter() - start
    print(f"\n## Embeddings {EMBED_MODEL}: {len(ids)} articles in {elapsed:.1f} s\n")

    hits = 0
    for query, expected in QUERIES:
        qv = ollama.embed(EMBED_MODEL, [query])[0]
        ranked = sorted(zip(ids, vectors, strict=True), key=lambda p: -_cosine(qv, p[1]))
        rank = next((i + 1 for i, (k, _) in enumerate(ranked) if k == expected), None)
        hits += rank is not None and rank <= 5
        top = ", ".join(k for k, _ in ranked[:5])
        print(f"- rank {rank}: {query} (expected {expected}; top5: {top})")
    print(f"\nrecall@5 = {hits}/{len(QUERIES)}")


def run_chat(ollama: Ollama, articles: dict[str, str]) -> None:
    for model in CHAT_MODELS:
        print(f"\n## {model}\n")
        for query, expected in QUERIES[:4]:
            context = articles[expected]
            result = ollama.chat(
                model,
                [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Przepisy:\n{context}\n\nPytanie: {query}"},
                ],
            )
            print(
                f"**{query}** ({result.seconds:.1f} s, {result.output_tokens} tok, "
                f"{result.tokens_per_second:.1f} tok/s)\n> {result.content.strip()}\n"
            )


def main(raw_dir: Path) -> None:
    ollama = Ollama()
    articles = split_articles("kp", raw_dir) | split_articles("upk", raw_dir)
    run_embeddings(ollama, articles)
    run_chat(ollama, articles)
