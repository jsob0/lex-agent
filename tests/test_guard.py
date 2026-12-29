"""Scope guard decisions (no database, no models)."""

import json

import pytest

from lex_agent.llm.ollama import ChatResult
from lex_agent.rag.answer import NO_ANSWER
from lex_agent.rag.guard import ACCEPT_FROM, REJECT_BELOW, check_scope, guarded_answer
from lex_agent.rag.search import Hit

ANSWER = json.dumps({"odmowa": False, "zdania": [{"tekst": "Tak.", "zrodla": [1]}]})


def hits(score: float) -> list[Hit]:
    return [Hit("kp/art-1", "kp", "kp/art-1", ("kp/art-1",), "art. 1", "art. 1", "h", "b", score)]


class FakeLLM:
    def __init__(self, *replies: str) -> None:
        self.replies, self.calls = list(replies), 0

    def chat(self, model, messages, temperature=0.0, max_tokens=None, schema=None, num_ctx=None):
        self.calls += 1
        return ChatResult(self.replies.pop(0), 10, 5, 1.0)


@pytest.mark.parametrize(("score", "accepted"), [(REJECT_BELOW - 0.01, False), (ACCEPT_FROM, True)])
def test_clear_scores_need_no_model(score, accepted):
    llm = FakeLLM()
    verdict = check_scope("?", hits(score), llm, "m")
    assert (verdict.accepted, verdict.stage, llm.calls) == (accepted, "score", 0)


def test_no_hits_is_a_refusal():
    assert not check_scope("?", [], FakeLLM(), "m").accepted


@pytest.mark.parametrize(
    ("content", "accepted"),
    [('{"odpowiada": true}', True), ('{"odpowiada": false}', False), ('{"temat_py', True)],
)
def test_uncertain_scores_ask_the_model(content, accepted):
    verdict = check_scope("?", hits(REJECT_BELOW), FakeLLM(content), "m")
    assert (verdict.accepted, verdict.stage) == (accepted, "check")


def test_refused_question_is_never_answered():
    llm = FakeLLM('{"odpowiada": false}')
    result = guarded_answer("?", hits(0.75), llm, "m", "questions")
    assert result.refused and result.text == NO_ANSWER and result.cited == [] and llm.calls == 1


def test_accepted_question_is_answered_and_time_adds_up():
    result = guarded_answer(
        "?", hits(0.75), FakeLLM('{"odpowiada": true}', ANSWER), "m", "questions"
    )
    assert result.text == "Tak. [1]" and result.seconds == 2.0


def test_other_search_modes_are_not_guarded():
    llm = FakeLLM(ANSWER)
    assert not guarded_answer("?", hits(0.03), llm, "m", "rrf").refused and llm.calls == 1
