"""Questions that need several provisions at once: plain RAG against the agent.

Here every expected provision is required, unlike in the main eval set where any of them is a
hit. All systems share the scope guard, the answer prompt and the context window; plain RAG
answers once from the top k, the agent once per part of the question.
"""

from collections.abc import Callable
from dataclasses import dataclass
from statistics import mean

import httpx

from lex_agent.agent import NUM_CTX, run_agent
from lex_agent.agent.tools import Tools
from lex_agent.eval.dataset import Question
from lex_agent.rag.answer import ChatModel
from lex_agent.rag.citations import figures
from lex_agent.rag.guard import guarded_answer
from lex_agent.rag.search import Hit

SYSTEMS = ("rag-5", "rag-10", "agent")


@dataclass(frozen=True)
class MultiRow:
    question: Question
    system: str
    in_context: tuple[str, ...]  # expected provisions among the sources
    cited: tuple[str, ...]  # expected provisions among the cited sources
    n_sources: int
    context_chars: int
    refused: bool
    problems: tuple[str, ...]
    seconds: float
    text: str
    steps: tuple[str, ...] = ()
    figures: int = 0  # numbers in the answer that some source contains
    wrong_figures: tuple[str, ...] = ()  # those not in the source cited for them


def covered(expected: tuple[str, ...], hits: list[Hit]) -> tuple[str, ...]:
    return tuple(e for e in expected if any(e in h.provision_ids for h in hits))


def run_multi(
    questions: list[Question],
    system: str,
    tools: Tools,
    llm: ChatModel,
    model: str,
    progress: Callable[[int, int], None] | None = None,
) -> list[MultiRow]:
    rows = []
    for i, q in enumerate(questions, start=1):
        steps: tuple[str, ...] = ()
        try:
            if system == "agent":
                result, trace = run_agent(q.question, tools, llm, model)
                steps = tuple(f"{s.action}: {s.argument}" for s in trace)
            else:
                hits = tools.search_law(q.question, int(system.removeprefix("rag-")))
                result = guarded_answer(q.question, hits, llm, model, "questions", NUM_CTX)
        except httpx.HTTPError as e:  # one stuck call must not lose the whole run
            rows.append(MultiRow(q, system, (), (), 0, 0, False, (repr(e),), 0.0, ""))
        else:
            n_figures, wrong = figures(result.text, [h.body for h in result.sources])
            rows.append(
                MultiRow(
                    question=q,
                    system=system,
                    in_context=covered(q.expected, result.sources),
                    cited=covered(q.expected, result.cited_sources),
                    n_sources=len(result.sources),
                    context_chars=sum(len(h.text) for h in result.sources),
                    refused=result.refused,
                    problems=tuple(result.problems),
                    seconds=result.seconds,
                    text=result.text,
                    steps=steps,
                    figures=n_figures,
                    wrong_figures=tuple(wrong),
                )
            )
        if progress:
            progress(i, len(questions))
    return rows


def multi_metrics(rows: list[MultiRow]) -> dict[str, float]:
    def share(found: Callable[[MultiRow], tuple[str, ...]]) -> float:
        return mean(len(found(r)) / len(r.question.expected) for r in rows)

    def complete(found: Callable[[MultiRow], tuple[str, ...]]) -> float:
        return mean(len(found(r)) == len(r.question.expected) for r in rows)

    return {
        "n": len(rows),
        "context_share": share(lambda r: r.in_context),
        "context_complete": complete(lambda r: r.in_context),
        "cited_share": share(lambda r: r.cited),
        "cited_complete": complete(lambda r: r.cited),
        "figures": sum(r.figures for r in rows),
        "wrong_figures": sum(len(r.wrong_figures) for r in rows),
        "refused": mean(r.refused for r in rows),
        "context_chars": mean(r.context_chars for r in rows),
        "avg_seconds": mean(r.seconds for r in rows),
    }
