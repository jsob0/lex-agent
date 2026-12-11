"""Text clean-up before structure parsing: wording markers, line joining, hyphenation."""

import re
from collections.abc import Iterable

_INSERTED_NUMBER = re.compile(r"\[[0-9a-z]+\]")
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
_SPACES = re.compile(r"\s+")


def strip_wording_markers(text: str) -> str:
    """Resolve ISAP wording markers to the wording in force today.

    In unified texts, `[old]` is the current wording that a pending amendment will
    replace, and `<new>` is the wording that takes effect in the future. Markers can span
    lines and nest inserted numbering (`[Art. 22[1]. …]`), so this is a scanner rather
    than a regex. A `[` right after a digit or letter followed by `[0-9a-z]+]` is
    inserted numbering (`22[1c]`, `§ 1[1]`) and is kept.
    """
    out: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "[":
            m = _INSERTED_NUMBER.match(text, i)
            if m and i > 0 and text[i - 1].isalnum():
                out.append(m.group())
                i = m.end()
            else:
                i += 1  # opening of an "[old]" marker: keep its content, drop the bracket
        elif ch == "]":
            i += 1
        elif ch == "<":
            end = text.find(">", i)
            if end < 0:
                raise ValueError(f"unclosed '<' wording marker at offset {i}")
            i = end + 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def vocabulary(text: str) -> set[str]:
    """Lower-cased word forms, including hyphenated compounds."""
    return {w.lower() for w in _WORD.findall(text)}


def join_lines(lines: Iterable[str], vocab: set[str]) -> str:
    """Join wrapped lines of one unit into a single paragraph.

    A line ending with "-" is a word break, except when the hyphen belongs to a compound:
    Polish typography repeats the hyphen on the next line ("społeczno-/-gospodarczy"),
    and an unrepeated compound ("rewalidacyjno-/wychowawczych") is recognised by the
    hyphenated form occurring elsewhere in the act while the joined form does not.
    """
    result = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if not result:
            result = line
        elif result.endswith("-") and line.startswith("-"):
            result += line[1:]
        elif (
            result.endswith("-") and len(result) > 1 and result[-2].isalpha() and line[0].islower()
        ):
            result = result[:-1] + _join_word_break(_last_word(result[:-1]), line, vocab)
        else:
            result += " " + line
    return _SPACES.sub(" ", result).strip()


def _last_word(text: str) -> str:
    m = re.search(r"[^\W\d_]+$", text)
    return m.group() if m else ""


def _join_word_break(head: str, line: str, vocab: set[str]) -> str:
    tail_match = re.match(r"[^\W\d_]+", line)
    tail = tail_match.group() if tail_match else ""
    joined = (head + tail).lower()
    hyphenated = f"{head}-{tail}".lower()
    if hyphenated in vocab and joined not in vocab:
        return "-" + line
    # Neither form seen elsewhere: a compound adjective ("rewalidacyjno-wychowawczych")
    # has a head ending in -o and a tail that is a word on its own.
    if joined not in vocab and head.endswith("o") and len(head) >= 6 and tail.lower() in vocab:
        return "-" + line
    return line
