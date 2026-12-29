"""Agent for questions that need several provisions: split, search and answer each part, merge.

Each part gets its own search and its own `rag.answer` call. A small model uses four sources far
better than ten, so the parts are never mixed in one prompt. A variant that gathered all sources
with a tool loop and answered once cited every needed provision less than half as often.
"""

from dataclasses import dataclass, field

from lex_agent.agent.plan import plan
from lex_agent.agent.tools import Tools
from lex_agent.rag.answer import NO_ANSWER, Answer, ChatModel, answer
from lex_agent.rag.citations import cited, renumber
from lex_agent.rag.guard import check_scope
from lex_agent.rag.search import Hit

GUARD_K = 5
PART_K = 4  # hits per part
NUM_CTX = 8192


@dataclass
class Step:
    action: str
    argument: str
    added: list[str] = field(default_factory=list)  # citations of the sources found


def run_agent(question: str, tools: Tools, llm: ChatModel, model: str) -> tuple[Answer, list[Step]]:
    """Search → scope guard → plan → one answer per part → merge."""
    first = tools.search_law(question, GUARD_K)
    verdict = check_scope(question, first, llm, model)
    if not verdict.accepted:
        refusal = Answer(question, NO_ANSWER, first, [], True, model=model, seconds=verdict.seconds)
        return refusal, []
    parts, seconds = plan(question, llm, model, NUM_CTX)
    steps = [Step("plan", " | ".join(parts))]
    answers = []
    for part in parts:
        hits = tools.search_law(part, PART_K)
        answers.append(answer(part, hits, llm, model, num_ctx=NUM_CTX))
        steps.append(Step("answer", part, [h.citation for h in hits]))
    result = merge(question, answers)
    result.seconds += verdict.seconds + seconds
    return result, steps


def merge(question: str, answers: list[Answer]) -> Answer:
    """One answer from the answers to the parts, with `[n]` renumbered to the joint sources."""
    sources: list[Hit] = []
    paragraphs, problems = [], []
    for a in answers:
        for h in a.sources:
            if h.id not in {s.id for s in sources}:
                sources.append(h)
        position = {h.id: n for n, h in enumerate(sources, start=1)}
        numbers = [position[h.id] for h in a.sources]
        problems += a.problems
        if a.refused:  # say which part has no answer
            paragraphs.append(f"{a.question}: {NO_ANSWER}")
        else:
            paragraphs.append(renumber(a.text, numbers))
    refused = all(a.refused for a in answers)
    text = NO_ANSWER if refused else "\n\n".join(paragraphs)
    return Answer(
        question=question,
        text=text,
        sources=sources,
        cited=cited(text),
        refused=refused,
        problems=problems,
        model=answers[0].model,
        seconds=sum(a.seconds for a in answers),
        output_tokens=sum(a.output_tokens for a in answers),
    )
