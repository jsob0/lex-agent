"""Agent, planning and tools' parsing (no database, no models)."""

import json

from lex_agent.agent import run_agent
from lex_agent.agent.plan import plan
from lex_agent.agent.tools import Tools
from lex_agent.eval.dataset import Question
from lex_agent.eval.multi import MultiRow, covered, multi_metrics
from lex_agent.eval.report import multi_report
from lex_agent.llm.ollama import ChatResult
from lex_agent.parse.designation import Number, to_ascii_number
from lex_agent.rag.search import Hit


def hit(n: int, score: float = 0.9) -> Hit:
    pid = f"kp/art-{n}"
    return Hit(pid, "kp", pid, (pid,), f"art. {n}", f"art. {n} KP", f"art. {n} KP", "treść", score)


class FakeTools:
    def __init__(self, results: dict[str, list[Hit]]) -> None:
        self.results = results

    def search_law(self, query, k):
        return self.results.get(query, [])[:k]


class FakeLLM:
    def __init__(self, *replies: dict | str) -> None:
        self.replies, self.schemas = list(replies), []

    def chat(self, model, messages, temperature=0.0, max_tokens=None, schema=None, num_ctx=None):
        self.schemas.append(schema)
        reply = self.replies.pop(0)
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return ChatResult(text, 10, 5, 1.0)


def test_out_of_scope_question_is_refused_before_planning():
    llm = FakeLLM()
    result, steps = run_agent("pogoda?", FakeTools({"pogoda?": [hit(1, 0.4)]}), llm, "m")
    assert result.refused and steps == [] and llm.schemas == []


def test_unusable_plan_falls_back_to_the_question():
    assert plan("pytanie", FakeLLM('{"pyt'), "m", 8192)[0] == ["pytanie"]
    assert plan("pytanie", FakeLLM({"pytania": [" "]}), "m", 8192)[0] == ["pytanie"]


def test_article_numbers_as_models_write_them():
    seen = []
    tools = Tools(None, None)
    tools._chunks = lambda where, value: seen.append(value) or []
    for number in ("36", "art. 47¹", "47^1", "22¹ᶜ", "art. 5ga § 1"):
        tools.get_article("kp", number)
    assert seen == [f"kp/art-{n}" for n in ("36", "47^1", "47^1", "22^1c", "5ga")]
    assert tools.get_article("kp", "brak") == [] and tools.get_article("kk", "148") == []
    assert to_ascii_number(Number.from_ascii("182^1a").display) == "182^1a"


def test_multi_metrics_require_every_provision():
    q = Question("m1", "?", ("kp/art-1", "kp/art-2"), "rule", "kp", "dev")
    assert covered(q.expected, [hit(1), hit(3)]) == ("kp/art-1",)
    full, half = q.expected, q.expected[:1]
    rows = [
        MultiRow(q, "agent", full, half, 2, 10, False, (), 1.0, ""),
        MultiRow(q, "agent", half, (), 2, 10, False, (), 1.0, ""),
    ]
    m = multi_metrics(rows)
    assert (m["context_share"], m["context_complete"]) == (0.75, 0.5)
    assert (m["cited_share"], m["cited_complete"]) == (0.25, 0.0)
    assert "| m1 | 1 / 2 / 2 |" in multi_report("t", rows[:1], {}, ["dev"])


def test_parts_are_answered_separately_and_renumbered():
    tools = FakeTools({"?": [hit(9)], "a": [hit(1), hit(2)], "b": [hit(2), hit(3)], "c": [hit(4)]})

    def says(text, n):
        return {"odmowa": False, "zdania": [{"tekst": text, "zrodla": [n]}]}

    refusal = {"odmowa": True, "zdania": []}
    llm = FakeLLM({"pytania": ["a", "b", "c"]}, says("A.", 2), says("B.", 2), refusal)
    result, steps = run_agent("?", tools, llm, "m")
    assert result.text.startswith("A. [2]\n\nB. [3]\n\nc: ")
    assert [h.id for h in result.cited_sources] == ["kp/art-2", "kp/art-3"]
    assert not result.refused and result.seconds == 4.0
    assert [s.argument for s in steps] == ["a | b | c", "a", "b", "c"]
