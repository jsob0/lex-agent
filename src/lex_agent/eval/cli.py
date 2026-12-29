"""CLI commands `eval` (retrieval), `eval-guard` (scope guard), `eval-answers` (answer step)."""

import sys
from pathlib import Path

from lex_agent.acts import ACTS
from lex_agent.agent.tools import Tools
from lex_agent.chunk import chunk_act
from lex_agent.config import get_settings
from lex_agent.db import connect
from lex_agent.eval.dataset import Question, load_dataset, validate
from lex_agent.eval.metrics import CONTEXT_K
from lex_agent.eval.multi import run_multi
from lex_agent.eval.report import (
    answers_report,
    guard_report,
    multi_report,
    retrieval_report,
    rows_json,
)
from lex_agent.eval.run import run_answers, run_guard, run_retrieval
from lex_agent.llm.ollama import Ollama
from lex_agent.parse import read_jsonl
from lex_agent.rag.answer import PROMPT_VERSION
from lex_agent.rag.cli import STRATEGY, require_index
from lex_agent.rag.guard import ACCEPT_FROM, REJECT_BELOW
from lex_agent.rag.search import Mode

DATASET = Path("eval/dataset.jsonl")
SETS = {"everyday": DATASET, "legal": Path("eval/legal.jsonl")}
MULTI_DATASET = Path("eval/multi.jsonl")
RESULTS = Path("eval/results")


def _questions(
    parsed_dir: Path, max_chars: int, with_test: bool, dataset: Path = DATASET
) -> tuple[list[Question], list[str]]:
    questions = load_dataset(dataset)
    indexed = {
        pid
        for act in ACTS
        for chunk in chunk_act(read_jsonl(parsed_dir / f"{act.slug}.jsonl"), STRATEGY, max_chars)
        for pid in chunk.provision_ids
    }
    problems = validate(questions, indexed)
    if problems:
        sys.exit("Invalid eval set:\n  " + "\n  ".join(problems))
    splits = ["dev", "test"] if with_test else ["dev"]
    return [q for q in questions if q.split in splits], splits


def _write(stem: str, report: str, rows: list) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{stem}.md").write_text(report, encoding="utf-8")
    (RESULTS / f"{stem}.json").write_text(rows_json(rows), encoding="utf-8")
    print(f"-> {RESULTS / stem}.md")


def eval_retrieval(
    parsed_dir: Path, name: str, with_test: bool, mode: Mode, question_set: str = "everyday"
) -> None:
    ollama = Ollama()
    with connect() as conn:
        spec = require_index(conn)
        questions, splits = _questions(parsed_dir, spec.max_chars, with_test, SETS[question_set])
        rows = run_retrieval(conn, questions, lambda t: ollama.embed(spec.embed_model, t), mode)
    settings = {
        "embedding": spec.embed_model,
        "chunks": f"{spec.strategy} {spec.max_chars}",
        "search": _search_label(mode, spec.question_set),
        "questions": question_set,
    }
    report = retrieval_report(name, rows, settings, splits)
    print(report.split("## Dev by question type")[0])
    _write(f"retrieval-{name}", report, rows)


def _progress(done: int, total: int) -> None:
    print(f"\r  {done}/{total}", end="", flush=True)


def eval_guard(parsed_dir: Path, name: str, with_test: bool) -> None:
    ollama, model = Ollama(timeout=180), get_settings().chat_model
    with connect() as conn:
        spec = require_index(conn)
        questions, splits = _questions(parsed_dir, spec.max_chars, with_test)
        rows = run_guard(
            conn,
            questions,
            lambda t: ollama.embed(spec.embed_model, t),
            ollama,
            model,
            _progress,
        )
    print()
    settings = {
        "embedding": spec.embed_model,
        "search": _search_label("questions", spec.question_set),
        "bounds": f"refuse below {REJECT_BELOW:.2f}, accept from {ACCEPT_FROM:.2f}",
        "check model": model,
    }
    report = guard_report(name, rows, settings, splits)
    print(report)
    _write(f"guard-{name}", report, rows)


def eval_multi(parsed_dir: Path, name: str, with_test: bool, systems: list[str]) -> None:
    ollama, model = Ollama(timeout=180), get_settings().chat_model
    rows = []
    with connect() as conn:
        spec = require_index(conn)
        questions, splits = _questions(parsed_dir, spec.max_chars, with_test, MULTI_DATASET)
        tools = Tools(conn, lambda t: ollama.embed(spec.embed_model, [t])[0])
        for system in systems:
            print(system)
            rows += run_multi(questions, system, tools, ollama, model, _progress)
            print()
    settings = {
        "embedding": spec.embed_model,
        "search": _search_label("questions", spec.question_set),
        "model": model,
        "prompt": PROMPT_VERSION,
    }
    report = multi_report(name, rows, settings, splits)
    print(report)
    _write(f"multi-{name}", report, rows)


def _search_label(mode: Mode, question_set: str) -> str:
    if mode == "text":
        return "text, exact cosine"
    return f"{mode}, question set {question_set}, exact cosine"


def eval_answers(
    parsed_dir: Path, name: str, with_test: bool, limit: int | None, mode: Mode
) -> None:
    # 512 output tokens take ~40 s locally; a call this slow is stuck, not thinking.
    ollama, model = Ollama(timeout=180), get_settings().chat_model

    with connect() as conn:
        spec = require_index(conn)
        questions, splits = _questions(parsed_dir, spec.max_chars, with_test)
        questions = questions[:limit] if limit else questions
        rows = run_answers(
            conn,
            questions,
            lambda t: ollama.embed(spec.embed_model, t),
            ollama,
            model,
            mode,
            _progress,
        )
    print()
    settings = {
        "embedding": spec.embed_model,
        "chunks": f"{spec.strategy} {spec.max_chars}",
        "search": _search_label(mode, spec.question_set),
        "context": f"top {CONTEXT_K}",
        "answer model": model,
        "prompt": PROMPT_VERSION,
        "scope guard": "on" if mode == "questions" else "off",
        "questions": str(len(questions)) + (f" (first {limit})" if limit else ""),
    }
    report = answers_report(name, rows, settings, splits)
    print(report.split("## In-scope answers")[0])
    _write(f"answers-{name}", report, rows)
