"""Run the eval set through retrieval and the answer step (database + models)."""

from collections.abc import Callable

import httpx
import psycopg

from lex_agent.eval.dataset import Question
from lex_agent.eval.metrics import (
    CONTEXT_K,
    K_VALUES,
    AnswerRow,
    GuardRow,
    RetrievalRow,
    first_hit,
    retrieval_row,
)
from lex_agent.rag.answer import ChatModel
from lex_agent.rag.guard import check_scope, guarded_answer
from lex_agent.rag.search import Hit, Mode, search_vector

Embed = Callable[[list[str]], list[list[float]]]
Progress = Callable[[int, int], None]


def retrieve_all(
    conn: psycopg.Connection,
    questions: list[Question],
    embed: Embed,
    k: int,
    mode: Mode,
    batch: int = 64,
) -> list[list[Hit]]:
    vectors: list[list[float]] = []
    for start in range(0, len(questions), batch):
        vectors.extend(embed([q.question for q in questions[start : start + batch]]))
    if len(vectors) != len(questions):
        raise RuntimeError(f"got {len(vectors)} vectors for {len(questions)} questions")
    return [search_vector(conn, v, k, mode) for v in vectors]


def run_retrieval(
    conn: psycopg.Connection, questions: list[Question], embed: Embed, mode: Mode
) -> list[RetrievalRow]:
    hits = retrieve_all(conn, questions, embed, max(K_VALUES), mode)
    return [retrieval_row(q, h) for q, h in zip(questions, hits, strict=True)]


def run_guard(
    conn: psycopg.Connection,
    questions: list[Question],
    embed: Embed,
    llm: ChatModel,
    model: str,
    progress: Progress | None = None,
) -> list[GuardRow]:
    """The scope guard alone, without generating answers."""
    rows = []
    all_hits = retrieve_all(conn, questions, embed, CONTEXT_K, "questions")
    for i, (q, hits) in enumerate(zip(questions, all_hits, strict=True), start=1):
        v = check_scope(q.question, hits, llm, model)
        rows.append(GuardRow(q, hits[0].score, v.accepted, v.stage, v.seconds))
        if progress:
            progress(i, len(questions))
    return rows


def run_answers(
    conn: psycopg.Connection,
    questions: list[Question],
    embed: Embed,
    llm: ChatModel,
    model: str,
    mode: Mode,
    progress: Progress | None = None,
) -> list[AnswerRow]:
    rows = []
    all_hits = retrieve_all(conn, questions, embed, CONTEXT_K, mode)
    for i, (q, hits) in enumerate(zip(questions, all_hits, strict=True), start=1):
        wanted = set(q.expected)
        try:
            result = guarded_answer(q.question, hits, llm, model, mode)
        except httpx.HTTPError as e:  # one stuck call must not lose the whole run
            rows.append(_failed(q, hits, f"model call failed: {e!r}"))
        else:
            rows.append(
                AnswerRow(
                    question=q,
                    retrieval_rank=first_hit(q.expected, hits) if q.in_scope else None,
                    refused=result.refused,
                    cited_expected=any(wanted & set(h.provision_ids) for h in result.cited_sources),
                    n_cited=len(result.cited),
                    problems=tuple(result.problems),
                    seconds=result.seconds,
                    text=result.text,
                )
            )
        if progress:
            progress(i, len(questions))
    return rows


def _failed(q: Question, hits: list[Hit], problem: str) -> AnswerRow:
    return AnswerRow(
        question=q,
        retrieval_rank=first_hit(q.expected, hits) if q.in_scope else None,
        refused=False,
        cited_expected=False,
        n_cited=0,
        problems=(problem,),
        seconds=0.0,
        text="",
    )
