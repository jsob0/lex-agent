"""Eval set validity and metric arithmetic (no database, no models)."""

from pathlib import Path

import pytest

from lex_agent.acts import ACTS
from lex_agent.chunk import DEFAULT_MAX_CHARS, chunk_act
from lex_agent.eval.dataset import Question, load_dataset, validate
from lex_agent.eval.metrics import (
    AnswerRow,
    GuardRow,
    answer_metrics,
    first_hit,
    guard_metrics,
    retrieval_metrics,
    retrieval_row,
)
from lex_agent.eval.report import answers_report, guard_report, retrieval_report
from lex_agent.parse import read_jsonl
from lex_agent.rag.search import Hit

ROOT = Path(__file__).parent.parent


def q(qid: str, expected: tuple[str, ...] = ("kp/art-1",), split: str = "dev") -> Question:
    qtype = "fact" if expected else "out_of_scope"
    return Question(qid, f"pytanie {qid}", expected, qtype, "kp" if expected else "none", split)


def hit(*ids: str, score: float = 0.5) -> Hit:
    return Hit(ids[0], "kp", ids[0], ids, ids[0], ids[0], ids[0], "x" * 10, score)


def test_dataset_is_valid_against_the_corpus():
    questions = load_dataset(ROOT / "eval" / "dataset.jsonl")
    indexed = {
        pid
        for act in ACTS
        for c in chunk_act(
            read_jsonl(ROOT / "data/parsed" / f"{act.slug}.jsonl"), "split", DEFAULT_MAX_CHARS
        )
        for pid in c.provision_ids
    }
    assert validate(questions, indexed) == []
    assert len(questions) == 139
    legal = load_dataset(ROOT / "eval" / "legal.jsonl")
    assert [(q.id[1:], q.expected, q.type, q.act, q.split) for q in legal] == [
        (q.id[1:], q.expected, q.type, q.act, q.split) for q in questions
    ]
    multi = load_dataset(ROOT / "eval" / "multi.jsonl")
    assert validate(multi, indexed) == []
    assert all(len(q.expected) > 1 for q in multi)


def test_validate_reports_problems():
    bad = [q("a", ("kp/art-999",)), q("a"), Question("b", "?", (), "fact", "kp", "dev")]
    assert validate(bad, {"kp/art-1"}) == [
        "a: kp/art-999 is not in any chunk",
        "a: duplicate id",
        "b: in scope but no expected provisions",
    ]


def test_first_hit_uses_contained_provisions():
    hits = [hit("kp/art-2"), hit("kp/art-1#0", "kp/art-1", "kp/art-1/par-1")]
    assert first_hit(["kp/art-1/par-1"], hits) == 2
    assert first_hit(["kp/art-3"], hits) is None


def test_retrieval_metrics():
    rows = [
        retrieval_row(q("a"), [hit("kp/art-1")]),  # rank 1
        retrieval_row(q("b"), [hit("x")] * 4 + [hit("kp/art-1")]),  # rank 5
        retrieval_row(q("c"), [hit("x")] * 10),  # miss
        retrieval_row(q("d", ()), [hit("x", score=0.9)]),  # out of scope: not counted
    ]
    m = retrieval_metrics(rows)
    assert m["n"] == 3
    assert m["recall@1"] == pytest.approx(1 / 3)
    assert m["recall@5"] == pytest.approx(2 / 3)
    assert m["mrr"] == pytest.approx((1 + 1 / 5) / 3)
    assert "Dev misses (not in top 5): 1" in retrieval_report("t", rows, {}, ["dev"])


def answer_row(question, rank, refused=False, cited=False, problems=()):
    return AnswerRow(question, rank, refused, cited, int(cited), problems, 1.0, "")


def test_answer_metrics_separate_retrieval_and_answer_step():
    rows = [
        answer_row(q("a"), 1, cited=True),
        answer_row(q("b"), 2, problems=("no citation",)),  # in context, not cited
        answer_row(q("c"), None, refused=True),  # not retrieved, refused
        answer_row(q("d", ()), None, refused=True),  # out of scope, refused: good
    ]
    m = answer_metrics(rows)
    assert m["n"] == 3
    assert m["cited_expected"] == pytest.approx(1 / 3)
    assert m["cited_expected_when_retrieved"] == pytest.approx(1 / 2)
    assert m["valid_citations"] == pytest.approx(1 / 3)
    assert m["refused_in_scope"] == pytest.approx(1 / 3)
    assert m["refused_out_of_scope"] == 1.0
    assert "without the expected citation: 2" in answers_report("t", rows, {}, ["dev"])


def test_guard_metrics_count_both_error_directions():
    rows = [
        GuardRow(q("a"), 0.9, True, "score", 0.0),
        GuardRow(q("b"), 0.75, False, "check", 4.0),  # false refusal
        GuardRow(q("c", ()), 0.5, False, "score", 0.0),
        GuardRow(q("d", ()), 0.75, True, "check", 6.0),  # let through
    ]
    m = guard_metrics(rows)
    assert (m["refused_in_scope"], m["refused_by_score"], m["refused_out_of_scope"]) == (0.5,) * 3
    assert m["model_calls"] == 2 and m["avg_seconds"] == 5.0
    assert "## Errors: 2" in guard_report("t", rows, {}, ["dev"])
