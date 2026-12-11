"""Provision tree records and their JSONL serialization."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

Kind = Literal["article", "paragraph", "section", "point", "letter", "annex"]
Status = Literal["in_force", "repealed", "omitted"]
RefScope = Literal["internal", "cross_act", "external"]

# Polish unit markers used in labels, keyed by kind.
UNIT_PREFIX: dict[str, str] = {
    "article": "art.",
    "paragraph": "§",
    "section": "ust.",
    "point": "pkt",
    "letter": "lit.",
}
ID_PREFIX: dict[str, str] = {
    "article": "art",
    "paragraph": "par",
    "section": "ust",
    "point": "pkt",
    "letter": "lit",
    "annex": "annex",
}


@dataclass
class Ref:
    """A reference to another provision found in a provision's text.

    `target` is the id the reference points to (None for acts outside the corpus);
    `resolved` says whether that id exists in the parsed corpus.
    """

    raw: str
    scope: RefScope
    target: str | None = None
    resolved: bool = False


@dataclass
class Heading:
    kind: str
    number: str
    title: str | None


@dataclass
class Provision:
    """One node of an act: an article or one of its sub-units.

    `text` is the node's own text only. For a unit that enumerates points, `text` is the
    lead-in sentence and `closing` is the common closing part after the list
    ("– chyba że …"); the points are separate child nodes. `path` (the chapter/section
    headings) is set on articles only; children inherit it via `parent_id`. Repealed and
    omitted units keep their annotation ("(uchylony)") as `text`.
    """

    id: str
    act: str
    kind: Kind
    number: str
    label: str
    citation: str
    parent_id: str | None
    order: int
    text: str = ""
    closing: str = ""
    status: Status = "in_force"
    path: list[Heading] = field(default_factory=list)
    refs: list[Ref] = field(default_factory=list)


def write_jsonl(provisions: list[Provision], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for p in provisions:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[Provision]:
    provisions = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            data = json.loads(line)
            data["path"] = [Heading(**h) for h in data["path"]]
            data["refs"] = [Ref(**r) for r in data["refs"]]
            provisions.append(Provision(**data))
    return provisions


def render(provisions: list[Provision], root_id: str) -> str:
    """Full text of a provision with all its descendants, one unit per line.

    Uses display numbering ("§ 1¹.", "5ga)"), i.e. the form shown to users and models.
    """
    children: dict[str | None, list[Provision]] = {}
    by_id = {}
    for p in provisions:
        children.setdefault(p.parent_id, []).append(p)
        by_id[p.id] = p
    lines: list[str] = []
    _render_node(by_id[root_id], children, lines)
    return "\n".join(lines)


def _marker(p: Provision) -> str:
    if p.kind == "article":
        return f"Art. {p.label.removeprefix('art. ')}."
    if p.kind == "paragraph":
        return f"§ {p.label.rsplit('§ ', 1)[1]}."
    if p.kind == "section":
        return f"{p.label.rsplit('ust. ', 1)[1]}."
    if p.kind == "point":
        return f"{p.label.rsplit('pkt ', 1)[1]})"
    if p.kind == "letter":
        return f"{p.label.rsplit('lit. ', 1)[1]})"
    return ""


def _render_node(p: Provision, children: dict, lines: list[str]) -> None:
    first = " ".join(part for part in (_marker(p), p.text) if part)
    kids = children.get(p.id, [])
    if p.kind == "article" and kids and not p.text:
        # "Art. 22. § 1. …" – the first sub-unit continues the article line.
        head, *rest = kids
        sub: list[str] = []
        _render_node(head, children, sub)
        lines.append(f"{first} {sub[0]}")
        lines.extend(sub[1:])
        kids = rest
    else:
        lines.append(first)
    for kid in kids:
        _render_node(kid, children, lines)
    if p.closing:
        lines.append(f"– {p.closing}")
