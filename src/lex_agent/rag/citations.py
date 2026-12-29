"""Source markers in model answers: extraction and validity checks (pure functions).

The model cites context blocks as `[1]`, `[2]`; lists like `[1, 3]` are accepted too.
Validity here means "points at a block the model was given" — whether it is the *right*
provision is measured by the eval, not checked here.
"""

import re

from lex_agent.parse.designation import SUPERSCRIPTS, to_ascii_number

_MARKER = re.compile(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]")


def cited(text: str) -> list[int]:
    """Block numbers cited in the text, in order of first use, without duplicates."""
    numbers = (int(n) for m in _MARKER.finditer(text) for n in re.split(r"[,;]", m.group(1)))
    return list(dict.fromkeys(numbers))


def renumber(text: str, numbers: list[int]) -> str:
    """Replace each marker `[n]` with `numbers[n - 1]`; numbers out of range are dropped."""

    def replace(m: re.Match) -> str:
        old = (int(n) for n in re.split(r"[,;]", m.group(1)))
        return "".join(f"[{numbers[n - 1]}]" for n in old if 1 <= n <= len(numbers))

    return _MARKER.sub(replace, text)


def check_citations(text: str, n_sources: int) -> list[str]:
    """Problems with the markers of an answer that is not a refusal (empty = valid).

    - no marker at all
    - a marker outside 1..n_sources
    - a paragraph without any marker (each paragraph should rest on a provision)
    """
    problems = []
    numbers = cited(text)
    if not numbers:
        problems.append("no citation")
    problems += [
        f"[{n}] is not a source (1–{n_sources})" for n in numbers if not 1 <= n <= n_sources
    ]
    for paragraph in (p.strip() for p in text.split("\n\n")):
        if paragraph and numbers and not _MARKER.search(paragraph):
            problems.append(f"paragraph without citation: {paragraph[:60]!r}")
    return problems


_ARTICLE = re.compile(rf"\bart\.\s*(\d+[a-z]*(?:\^[0-9a-z]+|[{SUPERSCRIPTS}]+)?)", re.IGNORECASE)
_NUMBER = re.compile(rf"\d+[a-z]*(?:\^[0-9a-z]+|[{SUPERSCRIPTS}]+)?")


def unsourced_articles(text: str, sources: list[str]) -> list[str]:
    """Articles an answer names ("art. 154") that none of the source texts mentions.

    Any equal number in a source counts as a mention, because lists ("art. 45, 47 i 50") name
    articles without "art."; so it can miss an invented article but should not accuse a real one.
    """
    known = {to_ascii_number(n) for s in sources for n in _NUMBER.findall(s)}
    named = dict.fromkeys(_ARTICLE.findall(text))
    return [n for n in named if to_ascii_number(n) not in known]


# The Civil Code spells numbers out ("sześciu miesięcy"), answers use digits.
_NUMBER_WORDS = {
    1: r"jed(?:en|na|no|nego|nej|nym|ną)|rok|roku",
    2: r"dw(?:a|ie|óch|oma)",
    3: r"trz(?:y|ech|ema)",
    4: r"czter(?:y|ech|ema)",
    5: r"pię(?:ć|ciu)",
    6: r"sześ(?:ć|ciu)",
    7: r"sied(?:em|miu)",
    10: r"dziesię(?:ć|ciu)",
    12: r"dwana(?:ście|stu)",
    14: r"czterna(?:ście|stu)",
    20: r"dwadzieścia|dwudziestu",
    30: r"trzydzieści|trzydziestu",
}
_FIGURE = re.compile(
    r"(?<![\d.,])(\d{1,4})(?= ?(?:%|proc|dni|dzie|godz|mies|lat|rok|tyg|zł|kolejn))"
)
_SENTENCE = re.compile(r"(.*?)((?:\[[\d ,;]+\])+)", re.S)


def figures(text: str, bodies: list[str]) -> tuple[int, list[str]]:
    """(checkable figures, misattributed ones) of an answer with `[n]` markers.

    A figure ("6 miesięcy", "80%") is checkable when some source contains the number, and
    misattributed when none of the sources cited right after its sentence does. A cheap proxy
    for sentence-level citation correctness; it says nothing about sentences without figures.
    """
    checked, wrong = 0, []
    for sentence, markers in _SENTENCE.findall(text):
        numbers = cited(markers)
        for figure in dict.fromkeys(_FIGURE.findall(sentence)):
            holders = [n for n, body in enumerate(bodies, start=1) if _mentions(body, int(figure))]
            if holders:
                checked += 1
                if not set(holders) & set(numbers):
                    wrong.append(f"{figure}: cited {numbers}, found in {holders}")
    return checked, wrong


def _mentions(body: str, figure: int) -> bool:
    words = _NUMBER_WORDS.get(figure)
    pattern = rf"(?<![\d.]){figure}(?!\d)" + (rf"|\b(?:{words})\b" if words else "")
    return re.search(pattern, body, re.IGNORECASE) is not None
