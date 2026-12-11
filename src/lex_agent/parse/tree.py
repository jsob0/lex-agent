"""Build the provision tree of one act from its extracted text (`data/raw/<slug>/text.txt`).

The input has one PDF line per line, so unit boundaries are recognised by line-initial
markers ("Art. N.", "§ N.", "N.", "N)", "a)") and validated by numbering continuity.
Text stays in source notation (`22[1]`) here; display conversion happens after
reference extraction.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

from lex_agent.acts import Act
from lex_agent.parse.clean import join_lines, strip_wording_markers, vocabulary
from lex_agent.parse.designation import (
    NUMBER_PATTERN as N,
)
from lex_agent.parse.designation import (
    Number,
    expand_range,
    follows,
    letter_follows,
)
from lex_agent.parse.model import Heading, Provision

_HEADING = re.compile(
    r"^(KSIĘGA|TYTUŁ|DZIAŁ|Rozdział|Oddział) "
    r"([A-ZĄĆĘŁŃÓŚŹŻ]+|[IVXLC]+[a-z]*|\d+[a-z]*)$"
)
_ARTICLE = re.compile(rf"^Art\. ({N})(?:–({N}))?\.(?: (.*))?$")
_PARAGRAPH = re.compile(rf"^§ ({N})\.(?: (.*))?$")
_SECTION = re.compile(rf"^({N})\.(?: (.*))?$")
_POINT = re.compile(rf"^({N})\)(?: (.*))?$")
_LETTER = re.compile(r"^([a-z]{1,2})\)(?: (.*))?$")
_CLOSING = re.compile(r"^– (.*)$")
_REPEALED_RANGE_NOTE = re.compile(r"^\(zawierający art\. (.+) – uchylon[yae]\)$")
_OTHER_NOTE = re.compile(r"^\(oznaczenie .*\)$")
_ANNEX_TITLE = re.compile(r"^[A-ZĄĆĘŁŃÓŚŹŻ ]{10,}$")
_REPEALED = re.compile(r"^\(uchylon[yaei]\)$")
_OMITTED = re.compile(r"^\(pominię(?:ty|ta|te)\)$")
_SPACES = re.compile(r"\s+")


@dataclass
class _Node:
    provision: Provision
    lines: list[str] = field(default_factory=list)
    closing_lines: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    provisions: list[Provision]
    warnings: list[str]


def split_annex(lines: list[str]) -> tuple[list[str], list[str]]:
    """Split off a trailing annex (e.g. the withdrawal form template in the Consumer Rights
    Act). Its text is a form, not provisions, and contains literal square brackets that must
    not be read as wording markers."""
    # Book titles in the Civil Code are upper-case too, so only a title after the last
    # article starts an annex.
    last_article = max((i for i, line in enumerate(lines) if _ARTICLE.match(line)), default=-1)
    for i in range(last_article + 1, len(lines)):
        if _ANNEX_TITLE.match(lines[i]) and not _HEADING.match(lines[i]):
            return lines[:i], lines[i:]
    return lines, []


def body_lines(text: str) -> tuple[list[str], list[str]]:
    """Clean the extracted text: returns (body lines, annex lines)."""
    body, annex = split_annex(text.splitlines())
    cleaned = strip_wording_markers("\n".join(body))
    normalized = (_SPACES.sub(" ", line).strip() for line in cleaned.splitlines())
    return [line for line in normalized if line], annex


class _Builder:
    def __init__(self, act: Act, vocab: set[str]) -> None:
        self.act = act
        self.vocab = vocab
        self.nodes: list[_Node] = []
        self.warnings: list[str] = []
        self.headings: list[tuple[int, Heading]] = []
        self.title_lines: list[str] | None = None
        self.article: _Node | None = None
        self.sub: _Node | None = None
        self.point: _Node | None = None
        self.letter: _Node | None = None
        # A "– …" line after a point is buffered: it is the closing part of the whole list
        # if the list ends there, or a clause of the last point if another point follows.
        self.closing: list[str] | None = None
        self.closing_after: _Node | None = None
        self.last_article: Number | None = None
        self.last_sub: Number | None = None
        self.last_point: Number | None = None
        self.last_letter: str | None = None

    # -- structure ---------------------------------------------------------------

    def feed(self, line: str) -> None:
        if m := _HEADING.match(line):
            self._finish_title()
            self._push_heading(m.group(1), m.group(2))
            return
        if m := _REPEALED_RANGE_NOTE.match(line):
            self._finish_title()
            self._repealed_range_note(m.group(1))
            return
        if _OTHER_NOTE.match(line):
            return
        if self.title_lines is not None and not _ARTICLE.match(line):
            self.title_lines.append(line)
            return
        self._finish_title()
        if (m := _ARTICLE.match(line)) and self._article_follows(m.group(1)):
            self._article(m.group(1), m.group(2), m.group(3))
            return
        if self.article is None:
            if self.last_article is not None:
                self.warnings.append(f"dropped line outside any article: {line[:60]!r}")
            return  # preamble before the first heading or article
        self._body(line)

    def _push_heading(self, keyword: str, number: str) -> None:
        level = ("KSIĘGA", "TYTUŁ", "DZIAŁ", "Rozdział", "Oddział").index(keyword)
        while self.headings and self.headings[-1][0] >= level:
            self.headings.pop()
        self.headings.append((level, Heading(kind=keyword.lower(), number=number, title=None)))
        self.title_lines = []
        self._close_article()

    def _finish_title(self) -> None:
        if self.title_lines and self.headings:
            self.headings[-1][1].title = " ".join(self.title_lines)
        self.title_lines = None

    def _article_follows(self, number: str) -> bool:
        current = Number.parse(number)
        if self.last_article is None or current > self.last_article:
            return True
        self.warnings.append(f"out-of-order article {number} kept as text")
        return False

    def _close_article(self) -> None:
        self._flush_closing(ends_list=True)
        self.article = self.sub = self.point = self.letter = None

    def _article(self, number: str, range_end: str | None, rest: str | None) -> None:
        self._close_article()
        if range_end:
            numbers = expand_range(Number.parse(number), Number.parse(range_end))
            if numbers is None:
                raise ValueError(
                    f"{self.act.slug}: cannot expand article range {number}–{range_end}"
                )
            for n in numbers:
                self._new_article(n).lines.append(rest or "(uchylony)")
            return
        self.article = self._new_article(Number.parse(number))
        self.last_sub = self.last_point = None
        if rest:
            self._body(rest)

    def _repealed_range_note(self, spec: str) -> None:
        self._close_article()
        for item in re.split(r",? i art\. |, art\. |, ", spec):
            start, _, end = item.partition("–")
            numbers = (
                expand_range(Number.parse(start), Number.parse(end))
                if end
                else [Number.parse(start)]
            )
            if numbers is None:
                raise ValueError(f"{self.act.slug}: cannot expand repealed range {item!r}")
            for n in numbers:
                self._new_article(n).lines.append("(uchylony)")

    def _new_article(self, number: Number) -> _Node:
        label = f"art. {number.display}"
        node = self._add(
            id=f"{self.act.slug}/art-{number.ascii}",
            kind="article",
            number=number.ascii,
            label=label,
            parent=None,
            path=[Heading(h.kind, h.number, h.title) for _, h in self.headings],
        )
        self.last_article = number
        return node

    # -- article body --------------------------------------------------------------

    def _body(self, line: str) -> None:
        assert self.article is not None
        sub_pattern = _PARAGRAPH if self.act.subdivision == "paragraph" else _SECTION
        if (m := sub_pattern.match(line)) and self._sub_follows(n := Number.parse(m.group(1))):
            self._new_sub(n, m.group(2))
        elif (m := _POINT.match(line)) and follows(self.last_point, n := Number.parse(m.group(1))):
            self._new_point(n, m.group(2))
        elif (
            self.point
            and (m := _LETTER.match(line))
            and letter_follows(self.last_letter, m.group(1))
        ):
            self._new_letter(m.group(1), m.group(2))
        elif self.point and (m := _CLOSING.match(line)):
            self._flush_closing(ends_list=False)
            self.closing_after = self.letter or self.point
            self.closing = [m.group(1)]
        elif self.closing is not None:
            self.closing.append(line)
        else:
            (self.letter or self.point or self.sub or self.article).lines.append(line)

    def _sub_follows(self, number: Number) -> bool:
        if follows(self.last_sub, number):
            return True
        # Unnumbered § 1: when the other paragraphs were repealed, the unified text prints
        # "Art. 535. Przez umowę …" followed by "§ 2. (uchylony)" (Civil Code art. 263, 535).
        assert self.article is not None
        return self.last_sub is None and number == Number(2) and bool(self.article.lines)

    def _new_sub(self, number: Number, rest: str | None) -> None:
        self._flush_closing(ends_list=True)
        assert self.article is not None
        marker = "§" if self.act.subdivision == "paragraph" else "ust."
        prefix = "par" if self.act.subdivision == "paragraph" else "ust"
        self.sub = self._add(
            id=f"{self.article.provision.id}/{prefix}-{number.ascii}",
            kind=self.act.subdivision,
            number=number.ascii,
            label=f"{self.article.provision.label} {marker} {number.display}",
            parent=self.article,
        )
        self.point = self.letter = None
        self.last_sub, self.last_point = number, None
        if rest:
            self.sub.lines.append(rest)

    def _flush_closing(self, *, ends_list: bool) -> None:
        if self.closing is None or self.closing_after is None:
            return
        if ends_list:
            container = self.sub or self.article
            assert container is not None
            container.closing_lines.extend(self.closing)
        else:
            self.closing_after.lines.extend(["– " + self.closing[0], *self.closing[1:]])
        self.closing = self.closing_after = None

    def _new_point(self, number: Number, rest: str | None) -> None:
        self._flush_closing(ends_list=False)
        container = self.sub or self.article
        assert container is not None
        self.point = self._add(
            id=f"{container.provision.id}/pkt-{number.ascii}",
            kind="point",
            number=number.ascii,
            label=f"{container.provision.label} pkt {number.display}",
            parent=container,
        )
        self.letter = None
        self.last_point, self.last_letter = number, None
        if rest:
            self.point.lines.append(rest)

    def _new_letter(self, letter: str, rest: str | None) -> None:
        self._flush_closing(ends_list=False)
        assert self.point is not None
        self.letter = self._add(
            id=f"{self.point.provision.id}/lit-{letter}",
            kind="letter",
            number=letter,
            label=f"{self.point.provision.label} lit. {letter}",
            parent=self.point,
        )
        self.last_letter = letter
        if rest:
            self.letter.lines.append(rest)

    def _add(self, *, id, kind, number, label, parent, path=None) -> _Node:
        provision = Provision(
            id=id,
            act=self.act.slug,
            kind=kind,
            number=number,
            label=label,
            citation=f"{label} {self.act.name_genitive}",
            parent_id=parent.provision.id if parent else None,
            order=len(self.nodes),
            path=path or [],
        )
        node = _Node(provision)
        self.nodes.append(node)
        return node

    # -- output ----------------------------------------------------------------------

    def finish(self, annex: list[str]) -> ParseResult:
        self._finish_title()
        self._flush_closing(ends_list=True)
        provisions = []
        for node in self.nodes:
            p = node.provision
            p.text = join_lines(node.lines, self.vocab)
            p.closing = join_lines(node.closing_lines, self.vocab)
            if _REPEALED.match(p.text):
                p.status = "repealed"
            elif _OMITTED.match(p.text):
                p.status = "omitted"
            provisions.append(p)
        if annex:
            provisions.append(
                Provision(
                    id=f"{self.act.slug}/annex-1",
                    act=self.act.slug,
                    kind="annex",
                    number="1",
                    label="załącznik",
                    citation=f"załącznik do {self.act.name_genitive}",
                    parent_id=None,
                    order=len(provisions),
                    text="\n".join(annex),
                )
            )
        duplicates = [i for i, n in Counter(p.id for p in provisions).items() if n > 1]
        if duplicates:
            raise ValueError(f"{self.act.slug}: duplicate provision ids: {sorted(duplicates)[:5]}")
        return ParseResult(provisions, self.warnings)


def build_tree(act: Act, text: str) -> ParseResult:
    lines, annex = body_lines(text)
    builder = _Builder(act, vocabulary("\n".join(lines)))
    for line in lines:
        builder.feed(line)
    return builder.finish(annex)
