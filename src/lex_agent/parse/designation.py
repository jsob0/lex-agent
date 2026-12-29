"""Designations of provisions: parsing, ordering, ranges and display forms.

Source notation (from the PDF text layer) writes superscripts in brackets: `22[1c]` is
art. 22¹ᶜ. Ids use an ASCII form with a caret (`22^1c`); labels and text use Unicode
superscripts (`22¹ᶜ`).
"""

import re
from dataclasses import dataclass

_SUPERSCRIPT = str.maketrans(
    "0123456789abcdefghijklmnoprstuvwxyz",
    "⁰¹²³⁴⁵⁶⁷⁸⁹ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ",
)
_SOURCE_NUMBER = re.compile(r"^(\d+)([a-z]*)(?:\[(\d*)([a-z]*)\])?$")
_ASCII_NUMBER = re.compile(r"^(\d+)([a-z]*)(?:\^(\d*)([a-z]*))?$")
_INLINE_SUPERSCRIPT = re.compile(r"(?<=[0-9a-z])\[([0-9a-z]+)\]")

# Matches a number in source notation inside running text.
NUMBER_PATTERN = r"\d+[a-z]*(?:\[[0-9a-z]+\])?"


@dataclass(frozen=True, order=True)
class Number:
    """An article, paragraph, section or point number, e.g. 22¹ᶜ or 5ga.

    Field order defines sort order: 22 < 22a < 22¹ < 22¹ᵃ < 23 (mixing letter suffixes
    and superscripts in one list does not occur in the acts in scope).
    """

    base: int
    sup_num: int = 0
    sup_letters: str = ""
    suffix: str = ""

    @classmethod
    def parse(cls, source: str) -> "Number":
        m = _SOURCE_NUMBER.match(source.strip())
        if not m:
            raise ValueError(f"not a number designation: {source!r}")
        base, suffix, sup_num, sup_letters = m.groups()
        return cls(int(base), int(sup_num or 0), sup_letters or "", suffix)

    @classmethod
    def from_ascii(cls, ascii_form: str) -> "Number":
        m = _ASCII_NUMBER.match(ascii_form)
        if not m:
            raise ValueError(f"not an ASCII number designation: {ascii_form!r}")
        base, suffix, sup_num, sup_letters = m.groups()
        return cls(int(base), int(sup_num or 0), sup_letters or "", suffix)

    @property
    def has_superscript(self) -> bool:
        return bool(self.sup_num or self.sup_letters)

    @property
    def ascii(self) -> str:
        sup = f"^{self.sup_num or ''}{self.sup_letters}" if self.has_superscript else ""
        return f"{self.base}{self.suffix}{sup}"

    @property
    def display(self) -> str:
        sup = f"{self.sup_num or ''}{self.sup_letters}".translate(_SUPERSCRIPT)
        return f"{self.base}{self.suffix}{sup}"


def follows(previous: Number | None, current: Number) -> bool:
    """Whether `current` can be the next sibling after `previous` in a numbered list.

    Guards against wrapped lines that happen to start with "2)" or "§ 3." being taken
    for new units: numbering must increase and the base may grow by at most one.
    """
    if previous is None:
        return current.base == 1 and not current.has_superscript and not current.suffix
    return current > previous and current.base <= previous.base + 1


def letter_follows(previous: str | None, current: str) -> bool:
    if previous is None:
        return current == "a"
    return current > previous and ord(current[0]) <= ord(previous[0]) + 1


def expand_range(start: Number, end: Number) -> list[Number] | None:
    """Expand "67¹–67⁴" or "284–290¹" into single numbers; None if not expressible."""
    if start.suffix or end.suffix or start.sup_letters or end.sup_letters or end < start:
        return None
    if start.base == end.base:
        return [Number(start.base, n) for n in range(start.sup_num, end.sup_num + 1)]
    if start.has_superscript:
        return None
    numbers = [Number(n) for n in range(start.base, end.base + 1)]
    numbers += [Number(end.base, n) for n in range(1, end.sup_num + 1)]
    return numbers


def expand_letter_range(start: str, end: str) -> list[str] | None:
    if len(start) != 1 or len(end) != 1 or end < start:
        return None
    return [chr(c) for c in range(ord(start), ord(end) + 1)]


def to_display(text: str) -> str:
    """Replace source superscript notation in running text: "art. 22[1] § 1" -> "art. 22¹ § 1"."""
    return _INLINE_SUPERSCRIPT.sub(lambda m: m.group(1).translate(_SUPERSCRIPT), text)


_TO_ASCII = {chr(display): chr(code) for code, display in _SUPERSCRIPT.items()}
SUPERSCRIPTS = "".join(_TO_ASCII)


def to_ascii_number(display: str) -> str:
    """ASCII form used in ids from a display number: "22¹ᶜ" -> "22^1c" (ASCII input is kept)."""
    base = display.rstrip(SUPERSCRIPTS)
    sup = "".join(_TO_ASCII[c] for c in display[len(base) :])
    return f"{base}^{sup}" if sup else base
