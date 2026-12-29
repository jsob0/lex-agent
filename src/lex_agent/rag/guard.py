"""Scope guard: refuse before answering when the retrieved provisions do not cover the question.

The answering model rarely refuses by itself: the context always looks relevant, so it answers
out-of-scope questions from its own knowledge and attaches real source numbers. The guard looks
at the best hit's similarity to its generated questions (search mode `questions`):

- below `REJECT_BELOW`: refuse, no model call;
- from `ACCEPT_FROM` up: answer, no model call;
- in between: one short model call decides whether the provisions answer the question.

The bounds are cosine values of bge-m3 against the current question set. They mean nothing for
the `text` and `rrf` scores and must be re-measured (`make eval-guard`) when either changes.
"""

import json
from dataclasses import dataclass
from typing import Literal

from lex_agent.rag.answer import NO_ANSWER, Answer, ChatModel, answer
from lex_agent.rag.search import Hit, Mode

REJECT_BELOW = 0.70
ACCEPT_FROM = 0.80
CHECK_HITS = 3
CHECK_CHARS = 900  # per hit; enough to see the topic, keeps the call at ~5 s locally
CHECK_TOKENS = 120

CHECK_PROMPT = """\
Oceniasz, czy podane przepisy pozwalają odpowiedzieć na pytanie. "odpowiada": true tylko wtedy, \
gdy któryś przepis zawiera odpowiedź na to konkretne pytanie. Jeśli przepisy dotyczą innego \
tematu albo tylko używają podobnych słów, "odpowiada": false. Najpierw w "temat_pytania" \
i "temat_przepisow" nazwij krótko tematy."""

# The topics come first so the model names both before it decides.
CHECK_SCHEMA = {
    "type": "object",
    "properties": {
        "temat_pytania": {"type": "string", "maxLength": 80},
        "temat_przepisow": {"type": "string", "maxLength": 120},
        "odpowiada": {"type": "boolean"},
    },
    "required": ["temat_pytania", "temat_przepisow", "odpowiada"],
}

Stage = Literal["score", "check"]


@dataclass(frozen=True)
class Verdict:
    accepted: bool
    stage: Stage  # what decided: the score alone or the model call
    seconds: float = 0.0


def check_scope(question: str, hits: list[Hit], llm: ChatModel, model: str) -> Verdict:
    """Decide on hits from the `questions` search mode."""
    score = hits[0].score if hits else 0.0
    if score < REJECT_BELOW:
        return Verdict(False, "score")
    if score >= ACCEPT_FROM:
        return Verdict(True, "score")
    blocks = "\n\n".join(
        f"[{i}] {h.header}\n{h.body[:CHECK_CHARS]}" for i, h in enumerate(hits[:CHECK_HITS], 1)
    )
    result = llm.chat(
        model,
        [
            {"role": "system", "content": CHECK_PROMPT},
            {"role": "user", "content": f"Przepisy:\n\n{blocks}\n\nPytanie: {question}"},
        ],
        temperature=0.0,
        max_tokens=CHECK_TOKENS,
        schema=CHECK_SCHEMA,
    )
    try:
        accepted = json.loads(result.content)["odpowiada"] is not False
    except (json.JSONDecodeError, KeyError, TypeError):
        accepted = True  # a cut reply is no evidence against the question; let the model answer
    return Verdict(accepted, "check", result.seconds)


def guarded_answer(
    question: str,
    hits: list[Hit],
    llm: ChatModel,
    model: str,
    mode: Mode,
    num_ctx: int | None = None,
) -> Answer:
    """`answer()` behind the scope guard; modes other than `questions` are not guarded."""
    if mode != "questions":
        return answer(question, hits, llm, model, num_ctx)
    verdict = check_scope(question, hits, llm, model)
    if not verdict.accepted:
        return Answer(question, NO_ANSWER, hits, [], True, model=model, seconds=verdict.seconds)
    result = answer(question, hits, llm, model, num_ctx)
    result.seconds += verdict.seconds
    return result
