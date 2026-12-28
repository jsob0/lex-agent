"""Per-question results and their aggregates (pure functions, no I/O)."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from statistics import mean, median

from lex_agent.eval.dataset import Question
from lex_agent.rag.search import Hit

K_VALUES = (1, 5, 10)
CONTEXT_K = 5  # hits passed to the answering model


def first_hit(expected: Iterable[str], hits: list[Hit]) -> int | None:
    """1-based rank of the first hit containing any expected provision, None if absent."""
    wanted = set(expected)
    for rank, hit in enumerate(hits, start=1):
        if wanted & set(hit.provision_ids):
            return rank
    return None


@dataclass(frozen=True)
class RetrievalRow:
    question: Question
    rank: int | None  # None: no expected provision in the retrieved list (or out of scope)
    top1_score: float
    top1: str  # citation of the best hit, for reading reports
    context_chars: int  # characters of the top CONTEXT_K hits


def retrieval_row(question: Question, hits: list[Hit]) -> RetrievalRow:
    return RetrievalRow(
        question=question,
        rank=first_hit(question.expected, hits) if question.in_scope else None,
        top1_score=hits[0].score if hits else 0.0,
        top1=hits[0].citation if hits else "",
        context_chars=sum(len(h.text) for h in hits[:CONTEXT_K]),
    )


def retrieval_metrics(rows: list[RetrievalRow]) -> dict[str, float]:
    """recall@k, MRR and context size over in-scope rows."""
    rows = [r for r in rows if r.question.in_scope]
    if not rows:
        return {"n": 0}
    ranks = [r.rank for r in rows]
    out: dict[str, float] = {"n": len(rows)}
    for k in K_VALUES:
        out[f"recall@{k}"] = mean(r is not None and r <= k for r in ranks)
    out["mrr"] = mean(1 / r if r else 0.0 for r in ranks)
    out["context_chars"] = mean(r.context_chars for r in rows)
    return out


def score_separation(rows: list[RetrievalRow]) -> dict[str, float]:
    """Top-1 similarity of in-scope vs out-of-scope questions (can a threshold reject?)."""
    inside = [r.top1_score for r in rows if r.question.in_scope]
    outside = [r.top1_score for r in rows if not r.question.in_scope]
    if not inside or not outside:
        return {}
    return {
        "in_median": median(inside),
        "in_min": min(inside),
        "out_max": max(outside),
        "in_below_out_max": mean(s <= max(outside) for s in inside),
    }


@dataclass(frozen=True)
class AnswerRow:
    question: Question
    retrieval_rank: int | None  # first hit within the context given to the model
    refused: bool
    cited_expected: bool  # a cited source contains an expected provision
    n_cited: int
    problems: tuple[str, ...]
    seconds: float
    text: str


def answer_metrics(rows: list[AnswerRow]) -> dict[str, float]:
    """Citation correctness and behaviour; out-of-scope rows only count refusals."""
    inside = [r for r in rows if r.question.in_scope]
    outside = [r for r in rows if not r.question.in_scope]
    found = [r for r in inside if r.retrieval_rank is not None]
    out: dict[str, float] = {"n": len(inside)}
    if inside:
        out |= {
            "cited_expected": mean(r.cited_expected for r in inside),
            # Answer step alone: of the questions whose provision was in the context,
            # how often the model cited it.
            "cited_expected_when_retrieved": mean(r.cited_expected for r in found)
            if found
            else 0.0,
            "valid_citations": mean(not r.problems and not r.refused for r in inside),
            "refused_in_scope": mean(r.refused for r in inside),
            "avg_cited": mean(r.n_cited for r in inside),
            "avg_seconds": mean(r.seconds for r in rows),
        }
    if outside:
        out["refused_out_of_scope"] = mean(r.refused for r in outside)
        out["n_out_of_scope"] = len(outside)
    return out


@dataclass(frozen=True)
class GuardRow:
    question: Question
    score: float  # top-1 similarity
    accepted: bool
    stage: str  # "score" or "check" (model call)
    seconds: float


def guard_metrics(rows: list[GuardRow]) -> dict[str, float]:
    """Both error directions of the scope guard and how often it needs the model."""
    inside = [r for r in rows if r.question.in_scope]
    outside = [r for r in rows if not r.question.in_scope]
    checked = [r for r in rows if r.stage == "check"]
    out: dict[str, float] = {
        "n": len(inside),
        "n_out_of_scope": len(outside),
        "model_calls": len(checked),
    }
    if inside:
        out["refused_in_scope"] = mean(not r.accepted for r in inside)
    if outside:
        out["refused_by_score"] = mean(not r.accepted and r.stage == "score" for r in outside)
        out["refused_out_of_scope"] = mean(not r.accepted for r in outside)
    if checked:
        out["avg_seconds"] = mean(r.seconds for r in checked)
    return out


def by_group(
    rows: list, key: Callable[[Question], str], metric: Callable[[list], dict]
) -> dict[str, dict]:
    groups: dict[str, list] = {}
    for row in rows:
        groups.setdefault(key(row.question), []).append(row)
    return {name: metric(group) for name, group in sorted(groups.items())}
