"""One-shot answer: retrieved chunks → numbered context → one LLM call → checked citations."""

import json
from dataclasses import dataclass, field
from typing import Protocol

from lex_agent.llm.ollama import ChatResult
from lex_agent.rag.citations import check_citations, cited, unsourced_articles
from lex_agent.rag.search import Hit

# Polish, like the questions and the law. The disclaimer is added by code (DISCLAIMER),
# not asked of the model: it must appear every time, word for word.
# v1 (rules only): Bielik cited in free text "(art. 36 Kodeksu pracy)", used markdown in 93%
# of answers and answered out-of-scope questions from its own knowledge. v2 adds strict
# format rules and two worked examples (an answer and a refusal) as chat turns, which small
# models imitate far more reliably than they follow rules. The examples use kc art. 25-28,
# which no eval question expects (no leakage). Measured: shorter answers, but even fewer [n]
# markers (it kept writing "art. 154 Kodeksu pracy"). v3 constrains the output to a JSON
# schema (Ollama `format`): a refusal flag plus sentences, each with source numbers limited
# to the blocks given. The model cannot skip sources; code renders the text.
# v4 puts the source numbers before the sentence. Written after it, they were often just the
# sentence's position (1, 2, 3...). Fewer figures are credited to a wrong source on multi-part
# questions (10/28 -> 3/22); no gain on ordinary ones. The model partly copies the numbers of
# the worked example (with [2], [2] it overused [2]), so the example cites two different
# blocks, neither in order nor always the same.
PROMPT_VERSION = "v4-source-first"

SYSTEM_PROMPT = """\
Odpowiadasz na pytania o polskie prawo. Jedynym źródłem wiedzy są przepisy podane \
w wiadomości, ponumerowane [1], [2] itd. Nie odpowiadasz z własnej wiedzy, nawet jeśli ją masz.

Odpowiadasz w JSON:
- "odmowa": true, jeśli żaden z podanych przepisów nie odpowiada na pytanie; wtedy "zdania" \
jest pustą listą.
- "zdania": od 1 do 4 krótkich zdań odpowiedzi, prostym językiem; przy każdym w "zrodla" \
numery przepisów, na których się opiera."""

_EXAMPLE_CONTEXT = """\
Przepisy:

[1] art. 28 Kodeksu cywilnego
Art. 28. Można mieć tylko jedno miejsce zamieszkania.

[2] art. 25 Kodeksu cywilnego
Art. 25. Miejscem zamieszkania osoby fizycznej jest miejscowość, w której osoba ta przebywa \
z zamiarem stałego pobytu.

[3] art. 26 Kodeksu cywilnego
Art. 26. § 1. Miejscem zamieszkania dziecka pozostającego pod władzą rodzicielską jest \
miejsce zamieszkania rodziców albo tego z rodziców, któremu wyłącznie przysługuje władza \
rodzicielska lub któremu zostało powierzone wykonywanie władzy rodzicielskiej.
§ 2. Jeżeli władza rodzicielska przysługuje na równi obojgu rodzicom mającym osobne \
miejsce zamieszkania, miejsce zamieszkania dziecka jest u tego z rodziców, u którego \
dziecko stale przebywa. Jeżeli dziecko nie przebywa stale u żadnego z rodziców, jego \
miejsce zamieszkania określa sąd opiekuńczy.

[4] art. 27 Kodeksu cywilnego
Art. 27. Miejscem zamieszkania osoby pozostającej pod opieką jest miejsce zamieszkania opiekuna.

Pytanie: """

NO_ANSWER = "Nie znalazłem przepisu, który odpowiada na to pytanie."
DISCLAIMER = "To nie jest porada prawna."
# Safety cap, not a length target: good answers take 70–300 tokens; a repetition loop
# would otherwise run until the HTTP timeout.
MAX_ANSWER_TOKENS = 512
MAX_SENTENCES = 4


def answer_schema(n_sources: int) -> dict:
    """JSON schema of the reply; source numbers can only point at the given blocks."""
    return {
        "type": "object",
        "properties": {
            # refusal first: the model decides whether it can answer before writing anything
            "odmowa": {"type": "boolean"},
            "zdania": {
                "type": "array",
                "maxItems": MAX_SENTENCES,
                "items": {
                    "type": "object",
                    "properties": {
                        # order matters: source first, then the sentence (see v4 above)
                        "zrodla": {
                            "type": "array",
                            "minItems": 1,
                            "items": {"type": "integer", "enum": list(range(1, n_sources + 1))},
                        },
                        "tekst": {"type": "string"},
                    },
                    "required": ["zrodla", "tekst"],
                },
            },
        },
        "required": ["odmowa", "zdania"],
    }


def render(reply: dict) -> tuple[str, bool]:
    """(answer text with [n] markers, refused) from a parsed JSON reply."""
    sentences = reply.get("zdania") or []
    if reply.get("odmowa") or not sentences:
        return NO_ANSWER, True
    parts = []
    for s in sentences:
        markers = "".join(f"[{n}]" for n in dict.fromkeys(s.get("zrodla") or []))
        parts.append(f"{s.get('tekst', '').strip()} {markers}".strip())
    return " ".join(parts), False


class ChatModel(Protocol):
    def chat(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.0,
        max_tokens: int | None = None,
        schema: dict | None = None,
        num_ctx: int | None = None,
    ) -> ChatResult: ...


@dataclass
class Answer:
    question: str
    text: str
    sources: list[Hit]
    cited: list[int]  # 1-based indexes into `sources`
    refused: bool  # the model said the provisions do not answer the question
    problems: list[str] = field(default_factory=list)
    model: str = ""
    seconds: float = 0.0
    output_tokens: int = 0

    @property
    def cited_sources(self) -> list[Hit]:
        return [self.sources[n - 1] for n in self.cited if 1 <= n <= len(self.sources)]


def _examples() -> list[dict]:
    answer_reply = {
        "odmowa": False,
        "zdania": [
            {
                "zrodla": [3],
                "tekst": "Jeśli oboje rodzice mają władzę rodzicielską i mieszkają osobno, dziecko "
                "mieszka prawnie u tego rodzica, u którego stale przebywa.",
            },
            {
                "zrodla": [1],
                "tekst": "Można mieć tylko jedno miejsce zamieszkania.",
            },
        ],
    }
    refusal = {"odmowa": True, "zdania": []}
    return [
        {
            "role": "user",
            "content": _EXAMPLE_CONTEXT + "rodzice mieszkają osobno, gdzie mieszka dziecko? "
            "może mieć dwa miejsca zamieszkania?",
        },
        {"role": "assistant", "content": json.dumps(answer_reply, ensure_ascii=False)},
        {"role": "user", "content": _EXAMPLE_CONTEXT + "ile wynosi mandat za jazdę bez biletu?"},
        {"role": "assistant", "content": json.dumps(refusal, ensure_ascii=False)},
    ]


def build_messages(question: str, hits: list[Hit]) -> list[dict]:
    blocks = "\n\n".join(f"[{i}] {hit.text}" for i, hit in enumerate(hits, start=1))
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        *_examples(),
        {"role": "user", "content": f"Przepisy:\n\n{blocks}\n\nPytanie: {question}"},
    ]


def answer(
    question: str, hits: list[Hit], llm: ChatModel, model: str, num_ctx: int | None = None
) -> Answer:
    """Answer from the given hits only; citations are checked, never silently fixed."""
    result = llm.chat(
        model,
        build_messages(question, hits),
        temperature=0.0,
        max_tokens=MAX_ANSWER_TOKENS,
        schema=answer_schema(len(hits)),
        num_ctx=num_ctx,
    )
    problems = [f"cut at {MAX_ANSWER_TOKENS} tokens"] if result.truncated else []
    try:
        text, refused = render(json.loads(result.content))
    except (json.JSONDecodeError, AttributeError):  # cut mid-JSON, or not an object
        text, refused = result.content.strip(), False
        problems.append("reply is not valid JSON")
    if not refused:
        problems += check_citations(text, len(hits))
        problems += [
            f"art. {n} is not in the sources"
            for n in unsourced_articles(text, [h.text for h in hits])
        ]
    return Answer(
        question=question,
        text=text,
        sources=hits,
        cited=cited(text),
        refused=refused,
        problems=problems,
        model=model,
        seconds=result.seconds,
        output_tokens=result.output_tokens,
    )
