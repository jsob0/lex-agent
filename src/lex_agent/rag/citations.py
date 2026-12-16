"""Source markers in model answers: extraction and validity checks (pure functions).

The model cites context blocks as `[1]`, `[2]`; lists like `[1, 3]` are accepted too.
Validity here means "points at a block the model was given" — whether it is the *right*
provision is measured by the eval, not checked here.
"""

import re

_MARKER = re.compile(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]")


def cited(text: str) -> list[int]:
    """Block numbers cited in the text, in order of first use, without duplicates."""
    numbers = (int(n) for m in _MARKER.finditer(text) for n in re.split(r"[,;]", m.group(1)))
    return list(dict.fromkeys(numbers))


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
