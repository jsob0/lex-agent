"""Unit tests for prompt building, answers and citation checks (no database, no models)."""

import json

from lex_agent.llm.ollama import ChatResult
from lex_agent.rag.answer import NO_ANSWER, answer, build_messages, render
from lex_agent.rag.citations import check_citations, cited, figures, unsourced_articles
from lex_agent.rag.search import Hit, alternate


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


def reply(*sentences: tuple[str, list[int]], refused: bool = False) -> str:
    return json.dumps(
        {"odmowa": refused, "zdania": [{"tekst": s, "zrodla": z} for s, z in sentences]}
    )


class FakeLLM:
    def __init__(self, content: str, truncated: bool = False) -> None:
        self.content, self.truncated = content, truncated
        self.schema: dict | None = None

    def chat(self, model, messages, temperature=0.0, max_tokens=None, schema=None, num_ctx=None):
        self.schema = schema
        return ChatResult(self.content, 10, 5, 0.1, truncated=self.truncated)


def test_context_blocks_are_numbered_from_one():
    messages = build_messages("Ile mam urlopu?", [hit(152), hit(154)])
    user = messages[-1]["content"]
    assert "[1] art. 152 Kodeksu pracy\nArt. 152. Treść 152." in user
    assert "[2] art. 154 Kodeksu pracy" in user
    assert user.endswith("Pytanie: Ile mam urlopu?")


def test_examples_are_valid_replies():
    for message in build_messages("?", [hit(1)]):
        if message["role"] == "assistant":
            json.loads(message["content"])


def test_schema_limits_sources_to_the_context():
    llm = FakeLLM(reply(("Tak.", [1])))
    answer("pytanie", [hit(1), hit(2), hit(3)], llm, "m")
    sources = llm.schema["properties"]["zdania"]["items"]["properties"]["zrodla"]
    assert sources["items"]["enum"] == [1, 2, 3]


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


def test_render_joins_sentences_with_markers():
    text, refused = render(json.loads(reply(("Masz 26 dni.", [1, 1]), ("Płatne.", [2, 1]))))
    assert (text, refused) == ("Masz 26 dni. [1] Płatne. [2][1]", False)


def test_answer_maps_markers_to_sources():
    result = answer("pytanie", [hit(1), hit(2)], FakeLLM(reply(("Odpowiedź.", [2]))), "m")
    assert result.cited == [2]
    assert [h.citation for h in result.cited_sources] == ["art. 2 Kodeksu pracy"]
    assert not result.refused and result.problems == []


def test_refusal_flag_or_no_sentences_is_a_refusal():
    for content in (reply(refused=True), reply(("Coś.", [1]), refused=True), reply()):
        result = answer("pizza?", [hit(1)], FakeLLM(content), "m")
        assert result.refused and result.text == NO_ANSWER and result.problems == []


def test_cut_reply_is_reported():
    result = answer("pytanie", [hit(1)], FakeLLM('{"odmowa": false, "zda', truncated=True), "m")
    assert result.problems[:2] == ["cut at 512 tokens", "reply is not valid JSON"]


def test_figures_must_come_from_the_cited_source():
    bodies = ["nic", "w ciągu sześciu miesięcy", "80 % wynagrodzenia"]
    assert figures("Masz 6 miesięcy. [2] Dostaniesz 80%. [3]", bodies) == (2, [])
    assert figures("Masz 6 miesięcy. [1]", bodies) == (1, ["6: cited [1], found in [2]"])
    assert figures("Masz 9 dni. [1] Zgodnie z art. 80 nic. [1]", bodies) == (0, [])


def test_named_articles_must_be_in_the_sources():
    sources = ["art. 154¹ Kodeksu pracy\nArt. 154¹. Zob. art. 45, 47 i 50 oraz art. 22[1]."]
    assert unsourced_articles("Art. 154¹ i art. 47 oraz art. 154^1.", sources) == []
    assert unsourced_articles("Zgodnie z art. 154 § 1 i art. 151².", sources) == ["154", "151²"]
    result = answer("?", [hit(1)], FakeLLM(reply(("Tak, art. 99 k.p.", [1]))), "m")
    assert result.problems == ["art. 99 is not in the sources"]


def test_rankings_alternate_without_repeats():
    hits = alternate([hit(1), hit(2), hit(3)], [hit(2), hit(4), hit(1)])
    assert [h.id for h in hits] == [hit(n).id for n in (1, 2, 4, 3)]
