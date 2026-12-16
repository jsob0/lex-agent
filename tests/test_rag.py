"""Unit tests for prompt building, answers and citation checks (no database, no models)."""

from lex_agent.llm.ollama import ChatResult
from lex_agent.rag.answer import NO_ANSWER, answer, build_messages
from lex_agent.rag.citations import check_citations, cited
from lex_agent.rag.search import Hit


def hit(n: int) -> Hit:
    return Hit(
        id=f"kp/art-{n}",
        act="kp",
        article_id=f"kp/art-{n}",
        provision_ids=(f"kp/art-{n}",),
        label=f"art. {n}",
        citation=f"art. {n} Kodeksu pracy",
        header=f"art. {n} Kodeksu pracy",
        body=f"Art. {n}. Treść {n}.",
        score=0.5,
    )


class FakeLLM:
    def __init__(self, reply: str, truncated: bool = False) -> None:
        self.reply, self.truncated = reply, truncated
        self.messages: list[dict] = []

    def chat(self, model, messages, temperature=0.0, max_tokens=None) -> ChatResult:
        self.messages = messages
        return ChatResult(self.reply, 10, 5, 0.1, truncated=self.truncated)


def test_context_blocks_are_numbered_from_one():
    messages = build_messages("Ile mam urlopu?", [hit(152), hit(154)])
    user = messages[1]["content"]
    assert "[1] art. 152 Kodeksu pracy\nArt. 152. Treść 152." in user
    assert "[2] art. 154 Kodeksu pracy" in user
    assert user.endswith("Pytanie: Ile mam urlopu?")
    assert NO_ANSWER in messages[0]["content"]


def test_cited_handles_lists_and_repeats():
    assert cited("A [2]. B [1, 3]. C [2][4]; D [3;5].") == [2, 1, 3, 4, 5]
    assert cited("bez źródeł") == []


def test_valid_answer_has_no_problems():
    assert check_citations("Masz 20 dni urlopu [1].\n\nPo 10 latach 26 dni [1][2].", 2) == []


def test_citation_problems():
    assert check_citations("Masz 20 dni urlopu.", 5) == ["no citation"]
    assert check_citations("Tak [7].", 5) == ["[7] is not a source (1–5)"]
    problems = check_citations("Tak [1].\n\nA to zdanie bez źródła.", 5)
    assert problems == ["paragraph without citation: 'A to zdanie bez źródła.'"]


def test_answer_maps_markers_to_sources():
    result = answer("pytanie", [hit(1), hit(2)], FakeLLM("Odpowiedź [2]."), "m")
    assert result.cited == [2]
    assert [h.citation for h in result.cited_sources] == ["art. 2 Kodeksu pracy"]
    assert not result.refused and result.problems == []


def test_refusal_is_not_checked_for_citations():
    result = answer("pytanie", [hit(1)], FakeLLM(NO_ANSWER), "m")
    assert result.refused and result.problems == [] and result.cited == []


def test_refusal_wrapped_in_prose_is_still_a_refusal():
    result = answer("pizza?", [hit(1)], FakeLLM(f"Przepisy nie dotyczą pizzy.\n\n{NO_ANSWER}"), "m")
    assert result.refused and result.problems == []


def test_truncated_answer_is_reported():
    result = answer("pytanie", [hit(1)], FakeLLM("Tak [1] i tak dalej", truncated=True), "m")
    assert result.problems == ["cut at 512 tokens"]
