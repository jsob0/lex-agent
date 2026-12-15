"""Split provision trees into retrieval chunks (the unit that gets one embedding).

Strategies:
- `article`: one chunk per in-force article, with its full in-force text.
- `split`: articles up to `max_chars` stay whole; longer ones are split along the
  structure (§/ust., then points, then letters), never inside a unit's text.

Only in-force units are chunked: repealed/omitted units (and everything below them) are
dropped. The annex is skipped too: the Consumer Rights Act annex is the model withdrawal
form, a template rather than a rule, and art. 30 that prescribes it is indexed anyway.

Every chunk text starts with a header (citation and chapter path), so a passage that
never names its act or topic ("urlop przysługuje w wymiarze …") still embeds near
questions about it, and the model sees which act each passage comes from.
"""

from dataclasses import dataclass
from typing import Literal

from lex_agent.acts import ACTS_BY_SLUG
from lex_agent.parse.model import Heading, Provision, marker, render

Strategy = Literal["article", "split"]
STRATEGIES: tuple[Strategy, ...] = ("article", "split")
DEFAULT_MAX_CHARS = 1500

# Children of these kinds enumerate the parent's lead-in ("… obejmuje:"), so the lead-in
# is repeated in every part of a split list; § and ust. are self-contained units.
_LIST_KINDS = {"point", "letter"}


@dataclass(frozen=True)
class Chunk:
    """A retrieval unit.

    `id` is stable for the same data and strategy: the article id for a whole article,
    otherwise the id of the first unit in the chunk. `provision_ids` lists every unit whose
    text appears in the chunk, including ancestors repeated as context (lead-ins).
    `body` is the legal text; `text` = header + body is what gets embedded.
    """

    id: str
    act: str
    article_id: str
    provision_ids: tuple[str, ...]
    label: str
    citation: str
    header: str
    body: str

    @property
    def text(self) -> str:
        return f"{self.header}\n{self.body}"


@dataclass
class _Piece:
    lines: list[str]
    ids: list[str]
    units: list[Provision]


class _Tree:
    def __init__(self, provisions: list[Provision]) -> None:
        self.provisions = _in_force(provisions)
        self.children: dict[str | None, list[Provision]] = {}
        for p in self.provisions:
            self.children.setdefault(p.parent_id, []).append(p)
        for kids in self.children.values():
            kids.sort(key=lambda p: p.order)

    def render(self, p: Provision) -> str:
        return render(self.provisions, p.id)

    def subtree_ids(self, p: Provision) -> list[str]:
        ids = [p.id]
        for kid in self.children.get(p.id, []):
            ids.extend(self.subtree_ids(kid))
        return ids


def _in_force(provisions: list[Provision]) -> list[Provision]:
    """Drop non-in-force units and their descendants (input is in document order)."""
    kept: set[str] = set()
    result = []
    for p in provisions:
        if p.status != "in_force" or p.kind == "annex":
            continue
        if p.parent_id is not None and p.parent_id not in kept:
            continue
        kept.add(p.id)
        result.append(p)
    return result


def chunk_act(
    provisions: list[Provision],
    strategy: Strategy = "split",
    max_chars: int = DEFAULT_MAX_CHARS,
) -> list[Chunk]:
    """Chunks of one act's provisions, in document order."""
    tree = _Tree(provisions)
    chunks: list[Chunk] = []
    for article in tree.children.get(None, []):
        if strategy == "article":
            pieces = [_whole(tree, article)]
        else:
            pieces = _split(tree, article, max_chars)
        chunks.extend(_to_chunk(article, piece, i, len(pieces)) for i, piece in enumerate(pieces))
    return chunks


def _whole(tree: _Tree, p: Provision) -> _Piece:
    return _Piece(lines=[tree.render(p)], ids=tree.subtree_ids(p), units=[p])


def _split(tree: _Tree, node: Provision, max_chars: int) -> list[_Piece]:
    """Pieces of `node`: whole if short enough or a leaf, otherwise grouped children.

    Consecutive whole children are packed greedily up to `max_chars`; a child that had to
    be split itself keeps its own pieces. The node's lead-in is repeated in every piece,
    its closing ("– chyba że …") goes to the last one.
    """
    kids = tree.children.get(node.id, [])
    if not kids or len(tree.render(node)) <= max_chars:
        return [_whole(tree, node)]

    if kids[0].kind in _LIST_KINDS:
        lead = " ".join(part for part in (marker(node), node.text) if part)
        units: list[Provision | None] = list(kids)
    else:
        # § / ust. children: the article line is just "Art. 5."; text of its own is the
        # unnumbered § 1 (Civil Code art. 263), kept as a unit of its own (None).
        lead = marker(node)
        units = ([None] if node.text else []) + list(kids)

    # Room left for children: the lead-in goes into every piece; the closing is reserved
    # everywhere too, as the last piece is only known after packing.
    closing = f"– {node.closing}" if node.closing else ""
    budget = max_chars - len(lead) - 1 - (len(closing) + 1 if closing else 0)
    groups: list[_Piece] = []
    open_group: _Piece | None = None
    for unit in units:
        if unit is None:
            sub = [_Piece(lines=[node.text], ids=[], units=[node])]
        else:
            sub = _split(tree, unit, budget)
        if len(sub) > 1:
            groups.extend(sub)
            open_group = None
            continue
        piece = sub[0]
        size = len("\n".join(piece.lines))
        if open_group is not None and _size(open_group) + 1 + size <= budget:
            open_group.lines.extend(piece.lines)
            open_group.ids.extend(piece.ids)
            open_group.units.extend(piece.units)
        else:
            open_group = _Piece(
                lines=list(piece.lines), ids=list(piece.ids), units=list(piece.units)
            )
            groups.append(open_group)

    for group in groups:
        group.lines.insert(0, lead)
        group.ids.insert(0, node.id)
    if closing:
        groups[-1].lines.append(closing)
    return groups


def _size(piece: _Piece) -> int:
    return len("\n".join(piece.lines))


def _to_chunk(article: Provision, piece: _Piece, index: int, total: int) -> Chunk:
    act = ACTS_BY_SLUG[article.act]
    if total == 1:
        chunk_id, label = article.id, article.label
    else:
        first, last = piece.units[0], piece.units[-1]
        chunk_id = first.id if first is not article else f"{article.id}#0"
        label = first.label if first is last else f"{first.label}–{last.label.rsplit(' ', 1)[1]}"
    citation = f"{label} {act.name_genitive}"
    header = citation if not article.path else f"{citation}\n{_path(article.path)}"
    return Chunk(
        id=chunk_id,
        act=article.act,
        article_id=article.id,
        provision_ids=tuple(dict.fromkeys(piece.ids)),
        label=label,
        citation=citation,
        header=header,
        body="\n".join(piece.lines),
    )


def _path(path: list[Heading]) -> str:
    parts = []
    for h in path:
        head = f"{h.kind.capitalize()} {h.number}".strip()
        parts.append(f"{head}. {h.title}" if h.title else head)
    return " > ".join(parts)
