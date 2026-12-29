"""Markdown reports and per-question JSON for eval runs."""

import json
from dataclasses import asdict
from datetime import date

from lex_agent.eval.metrics import (
    AnswerRow,
    GuardRow,
    RetrievalRow,
    answer_metrics,
    by_group,
    guard_metrics,
    retrieval_metrics,
    score_separation,
)
from lex_agent.eval.multi import MultiRow, multi_metrics


def _fmt(value: float, key: str) -> str:
    if key in ("n", "n_out_of_scope", "model_calls", "figures", "wrong_figures"):
        return str(int(value))
    if key in ("context_chars",):
        return f"{value:.0f}"
    if key in ("avg_seconds", "avg_cited"):
        return f"{value:.1f}"
    return f"{value:.2f}"


def _table(groups: dict[str, dict], keys: list[str], first: str) -> list[str]:
    lines = [f"| {first} | " + " | ".join(keys) + " |", "|---" * (len(keys) + 1) + "|"]
    for name, values in groups.items():
        cells = [_fmt(values[k], k) if k in values else "–" for k in keys]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines


def _header(title: str, settings: dict[str, str], splits: list[str]) -> list[str]:
    lines = [
        f"# {title}",
        "",
        f"Date: {date.today().isoformat()}. Splits: {', '.join(splits)}.",
        "",
    ]
    lines += [f"- {key}: `{value}`" for key, value in settings.items()]
    return lines + [""]


def retrieval_report(
    name: str, rows: list[RetrievalRow], settings: dict[str, str], splits: list[str]
) -> str:
    keys = ["n", "recall@1", "recall@5", "recall@10", "mrr", "context_chars"]
    dev = [r for r in rows if r.question.split == "dev"]
    dev_in = [r for r in dev if r.question.in_scope]
    lines = _header(f"Retrieval eval: {name}", settings, splits)
    lines += ["## By split", ""]
    lines += _table(by_group(rows, lambda q: q.split, retrieval_metrics), keys, "split")
    lines += ["", "## Dev by question type", ""]
    lines += _table(by_group(dev_in, lambda q: q.type, retrieval_metrics), keys, "type")
    lines += ["", "## Dev by act", ""]
    lines += _table(by_group(dev_in, lambda q: q.act, retrieval_metrics), keys, "act")

    sep = score_separation(dev)
    if sep:
        lines += [
            "",
            "## Out of scope (dev)",
            "",
            f"Top-1 similarity: in scope median {sep['in_median']:.3f}, min {sep['in_min']:.3f};"
            f" out of scope max {sep['out_max']:.3f}. A threshold at the out-of-scope max would"
            f" reject {sep['in_below_out_max']:.0%} of in-scope questions.",
        ]

    misses = [r for r in dev if r.question.in_scope and (r.rank is None or r.rank > 5)]
    lines += ["", f"## Dev misses (not in top 5): {len(misses)}", ""]
    lines += ["| id | rank | question | expected | top 1 |", "|---|---|---|---|---|"]
    for r in misses:
        q = r.question
        lines.append(
            f"| {q.id} | {r.rank or '>10'} | {q.question} | {', '.join(q.expected)} | {r.top1} |"
        )
    return "\n".join(lines) + "\n"


def answers_report(
    name: str, rows: list[AnswerRow], settings: dict[str, str], splits: list[str]
) -> str:
    keys = [
        "n",
        "cited_expected",
        "cited_expected_when_retrieved",
        "valid_citations",
        "refused_in_scope",
        "refused_out_of_scope",
        "avg_cited",
        "avg_seconds",
    ]
    lines = _header(f"Answer eval: {name}", settings, splits)
    lines += [
        "- cited_expected: a cited source contains an expected provision (citation correctness)",
        "- cited_expected_when_retrieved: the same, only where the expected provision was in"
        " the context (the answer step alone)",
        "- valid_citations: an answer (not a refusal) with no citation problems",
        "",
        "## By split",
        "",
    ]
    lines += _table(by_group(rows, lambda q: q.split, answer_metrics), keys, "split")

    failures = [r for r in rows if r.question.in_scope and not r.cited_expected]
    lines += ["", f"## In-scope answers without the expected citation: {len(failures)}", ""]
    lines += [
        "| id | in context | refused | cited | problems | question |",
        "|---|---|---|---|---|---|",
    ]
    for r in failures:
        lines.append(
            f"| {r.question.id} | {r.retrieval_rank or 'no'} | {'yes' if r.refused else ''} |"
            f" {r.n_cited} | {len(r.problems)} | {r.question.question} |"
        )
    return "\n".join(lines) + "\n"


def guard_report(
    name: str, rows: list[GuardRow], settings: dict[str, str], splits: list[str]
) -> str:
    keys = [
        "n",
        "n_out_of_scope",
        "refused_in_scope",
        "refused_by_score",
        "refused_out_of_scope",
        "model_calls",
        "avg_seconds",
    ]
    lines = _header(f"Scope guard eval: {name}", settings, splits)
    lines += [
        "- refused_in_scope: false refusals",
        "- refused_by_score / refused_out_of_scope: out-of-scope questions refused by the score"
        " alone / by the whole guard",
        "- model_calls, avg_seconds: questions that needed the model check, and its cost",
        "",
        "## By split",
        "",
    ]
    lines += _table(by_group(rows, lambda q: q.split, guard_metrics), keys, "split")
    errors = [r for r in rows if r.accepted != r.question.in_scope]
    lines += ["", f"## Errors: {len(errors)}", ""]
    lines += ["| id | split | error | score | decided by | question |", "|---|---|---|---|---|---|"]
    for r in errors:
        kind = "answered out of scope" if r.accepted else "refused in scope"
        lines.append(
            f"| {r.question.id} | {r.question.split} | {kind} | {r.score:.3f} | {r.stage} |"
            f" {r.question.question} |"
        )
    return "\n".join(lines) + "\n"


def multi_report(
    name: str, rows: list[MultiRow], settings: dict[str, str], splits: list[str]
) -> str:
    keys = ["n", "context_share", "context_complete", "cited_share", "cited_complete"]
    keys += ["figures", "wrong_figures", "refused", "context_chars", "avg_seconds"]
    lines = _header(f"Multi-provision eval: {name}", settings, splits)
    lines += [
        "- context_share / context_complete: expected provisions among the sources (average"
        " share / questions with all of them)",
        "- cited_share / cited_complete: the same for the sources cited in the answer",
        "- figures / wrong_figures: numbers in the answers found in some source / those whose"
        " cited source does not contain them",
    ]
    for split in splits:
        groups: dict[str, list[MultiRow]] = {}
        for r in rows:
            if r.question.split == split:
                groups.setdefault(r.system, []).append(r)
        lines += ["", f"## {split.capitalize()}", ""]
        lines += _table({s: multi_metrics(g) for s, g in groups.items()}, keys, "system")
    lines += ["", "## Dev by question (cited / in context / expected)", ""]
    systems = list(dict.fromkeys(r.system for r in rows))
    lines += [f"| id | {' | '.join(systems)} | question |", "|---" * (len(systems) + 2) + "|"]
    dev = [r for r in rows if r.question.split == "dev"]
    for q in dict.fromkeys(r.question for r in dev):
        cells = [
            f"{len(r.cited)} / {len(r.in_context)} / {len(q.expected)}"
            for r in dev
            if r.question == q
        ]
        lines.append(f"| {q.id} | {' | '.join(cells)} | {q.question} |")
    return "\n".join(lines) + "\n"


def rows_json(rows: list) -> str:
    return json.dumps([asdict(r) for r in rows], ensure_ascii=False, indent=1)
