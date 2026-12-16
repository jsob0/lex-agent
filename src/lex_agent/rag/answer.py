"""One-shot answer: retrieved chunks → numbered context → one LLM call → checked citations."""

from dataclasses import dataclass, field
from typing import Protocol

from lex_agent.llm.ollama import ChatResult
from lex_agent.rag.citations import check_citations, cited
from lex_agent.rag.search import Hit

# Polish, like the questions and the law. The disclaimer is added by code (DISCLAIMER),
# not asked of the model: it must appear every time, word for word.
SYSTEM_PROMPT = """\
Jesteś asystentem, który odpowiada na pytania o polskie prawo wyłącznie na podstawie \
przepisów podanych w wiadomości.

Zasady:
- Korzystaj tylko z podanych przepisów. Nie dodawaj wiedzy spoza nich.
- Po każdym zdaniu, które opiera się na przepisie, wstaw numer tego przepisu w nawiasie \
kwadratowym, np. [1] albo [2][3].
- Jeśli podane przepisy nie odpowiadają na pytanie, napisz tylko: {no_answer}
- Pisz po polsku, prostym językiem, krótko: najwyżej kilka zdań.
- Nie dodawaj zastrzeżeń ani porad, których nie ma w przepisach."""

NO_ANSWER = "Nie znalazłem przepisu, który odpowiada na to pytanie."
DISCLAIMER = "To nie jest porada prawna."
# Safety cap, not a length target: good answers take 70–300 tokens; a repetition loop
# would otherwise run until the HTTP timeout.
MAX_ANSWER_TOKENS = 512


class ChatModel(Protocol):
    def chat(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.0,
        max_tokens: int | None = None,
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


def build_messages(question: str, hits: list[Hit]) -> list[dict]:
    blocks = "\n\n".join(f"[{i}] {hit.text}" for i, hit in enumerate(hits, start=1))
    return [
        {"role": "system", "content": SYSTEM_PROMPT.format(no_answer=NO_ANSWER)},
        {"role": "user", "content": f"Przepisy:\n\n{blocks}\n\nPytanie: {question}"},
    ]


def answer(question: str, hits: list[Hit], llm: ChatModel, model: str) -> Answer:
    """Answer from the given hits only; citations are checked, never silently fixed."""
    result = llm.chat(
        model, build_messages(question, hits), temperature=0.0, max_tokens=MAX_ANSWER_TOKENS
    )
    text = result.content.strip()
    # Small models wrap the refusal in extra prose, so look for it anywhere; an answer that
    # also cites sources is treated as an answer, not a refusal.
    refused = NO_ANSWER in text and not cited(text)
    return Answer(
        question=question,
        text=text,
        sources=hits,
        cited=cited(text),
        refused=refused,
        problems=([f"cut at {MAX_ANSWER_TOKENS} tokens"] if result.truncated else [])
        + ([] if refused else check_citations(text, len(hits))),
        model=model,
        seconds=result.seconds,
        output_tokens=result.output_tokens,
    )
