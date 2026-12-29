"""CLI commands `index`, `search` and `ask` (wiring: settings, database, Ollama, printing)."""

import sys
from pathlib import Path

from lex_agent.acts import ACTS
from lex_agent.agent import run_agent
from lex_agent.agent.tools import Tools
from lex_agent.chunk import DEFAULT_MAX_CHARS, chunk_act
from lex_agent.config import get_settings
from lex_agent.db import connect, migrate
from lex_agent.db.chunks import IndexSpec, index_chunks, index_problems
from lex_agent.doc2query import DEFAULT_SET, load_questions
from lex_agent.llm.ollama import Ollama
from lex_agent.parse import read_jsonl
from lex_agent.rag.answer import DISCLAIMER, Answer
from lex_agent.rag.guard import guarded_answer
from lex_agent.rag.search import Hit, Mode, search_vector

STRATEGY = "split"


def index_spec() -> IndexSpec:
    return IndexSpec(get_settings().embed_model, STRATEGY, DEFAULT_MAX_CHARS, DEFAULT_SET)


def index(parsed_dir: Path) -> None:
    spec, ollama = index_spec(), Ollama()

    def embed(texts: list[str]) -> list[list[float]]:
        return ollama.embed(spec.embed_model, texts)

    def progress(done: int, total: int) -> None:
        print(f"\r  {done}/{total}", end="", flush=True)

    with connect() as conn:
        migrate(conn)
        for act in ACTS:
            chunks = chunk_act(
                read_jsonl(parsed_dir / f"{act.slug}.jsonl"), STRATEGY, spec.max_chars
            )
            qs = load_questions(chunks, spec.question_set)
            print(f"{act.slug:4} embedding {len(chunks)} chunks with {spec.embed_model}")
            n_chunks, n_questions = index_chunks(
                conn, act.slug, chunks, embed, spec, qs.questions, progress=progress
            )
            print(f"\r{act.slug:4} {n_chunks:6} chunks, {n_questions:6} questions indexed")
            missing = qs.missing(chunks)
            if missing:
                print(
                    f"     {len(missing)} chunks without questions ({len(qs.stale)} changed since"
                    f" generation), they rank by text only: {', '.join(missing[:5])}"
                )


def require_index(conn) -> IndexSpec:
    """Exit with the reasons when the stored index does not match the settings."""
    spec = index_spec()
    problems = index_problems(conn, [a.slug for a in ACTS], spec)
    if problems:
        sys.exit("Index does not match the settings, run `make index`:\n  " + "\n  ".join(problems))
    return spec


def _retrieve(question: str, k: int, mode: Mode) -> list[Hit]:
    with connect() as conn:
        spec = require_index(conn)
        vector = Ollama().embed(spec.embed_model, [question])[0]
        return search_vector(conn, vector, k, mode)


def search_question(question: str, k: int, mode: Mode) -> None:
    for rank, hit in enumerate(_retrieve(question, k, mode), start=1):
        first_line = hit.body.split("\n", 1)[0]
        print(f"{rank:2}. {hit.score:.3f}  {hit.citation}\n    {first_line[:110]}")


def ask_question(question: str, k: int, mode: Mode) -> None:
    hits = _retrieve(question, k, mode)
    model = get_settings().chat_model
    _print_answer(guarded_answer(question, hits, Ollama(), model, mode))


def ask_agent(question: str) -> None:
    ollama, model = Ollama(), get_settings().chat_model
    with connect() as conn:
        spec = require_index(conn)
        tools = Tools(conn, lambda t: ollama.embed(spec.embed_model, [t])[0])
        result, steps = run_agent(question, tools, ollama, model)
    for step in steps:
        print(
            f"-- {step.action}: {step.argument} -> {'; '.join(step.added) or '-'}", file=sys.stderr
        )
    _print_answer(result)


def _print_answer(result: Answer) -> None:
    hits = result.sources
    print(result.text)
    if result.cited_sources:
        print("\nŹródła:")
        for n in result.cited:
            if 1 <= n <= len(hits):
                print(f"  [{n}] {hits[n - 1].citation}")
    print(f"\n{DISCLAIMER}")
    uncited = [h.citation for i, h in enumerate(hits, start=1) if i not in result.cited]
    print(
        f"\n-- {result.model}, {result.seconds:.1f} s, {result.output_tokens} tokens",
        file=sys.stderr,
    )
    if uncited:
        print(f"-- retrieved but not cited: {'; '.join(uncited)}", file=sys.stderr)
    for problem in result.problems:
        print(f"-- citation problem: {problem}", file=sys.stderr)
