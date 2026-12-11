"""Extract references to other provisions ("art. 36 § 1 pkt 2", "§ 2 i 3", "ust. 4").

A reference is a chain of unit markers, each followed by a list of numbers. Chains
joined by a comma or a conjunction form a series, and an act name after the last chain
("… Kodeksu cywilnego", "… ustawy z dnia …") applies to the whole series. Chains without
"art." are relative to the provision they occur in.
"""

import re
from dataclasses import dataclass
from itertools import product

from lex_agent.parse.designation import (
    NUMBER_PATTERN,
    Number,
    expand_letter_range,
    expand_range,
)
from lex_agent.parse.model import Provision, Ref

_SEP = r"(?:\s*[–-]\s*|,\s*|\s+(?:i|oraz|lub|albo)\s+)"
_NUM_LIST = rf"{NUMBER_PATTERN}(?:{_SEP}{NUMBER_PATTERN})*"
# Single letters that are Polish prepositions/conjunctions are never list items after the
# first one ("lit. a i w art. 5").
_LETTER = r"(?:[a-z](?<![wzoi]))"
_LETTER_LIST = rf"[a-z](?:{_SEP}{_LETTER}(?![\w]))*"
_CHAIN = re.compile(
    rf"(?<![\w§])(?:"
    rf"(?:[Aa]rt\.\s*(?P<art>{_NUM_LIST}))"
    rf"|(?:§\s*(?P<par0>{_NUM_LIST}))"
    rf"|(?:ust\.\s*(?P<ust0>{_NUM_LIST}))"
    rf"|(?:pkt\s*(?P<pkt0>{_NUM_LIST}))"
    rf"|(?:lit\.\s*(?P<lit0>{_LETTER_LIST}))"
    rf")"
    rf"(?:\s*§\s*(?P<par>{_NUM_LIST}))?"
    rf"(?:\s*ust\.\s*(?P<ust>{_NUM_LIST}))?"
    rf"(?:\s*pkt\s*(?P<pkt>{_NUM_LIST}))?"
    rf"(?:\s*lit\.\s*(?P<lit>{_LETTER_LIST}))?"
)
_SERIES_GAP = re.compile(r"^(?:,\s*|\s+(?:i|oraz|lub|albo)\s+|\s+)$")
_ITEM_SPLIT = re.compile(r",\s*|\s+(?:i|oraz|lub|albo)\s+")
_RANGE_SPLIT = re.compile(r"\s*[–-]\s*")

# What follows a reference decides which act it points to.
_ACT_SUFFIXES: tuple[tuple[re.Pattern, str | None], ...] = (
    (re.compile(r"^Kodeksu pracy"), "kp"),
    (re.compile(r"^Kodeksu cywilnego"), "kc"),
    (re.compile(r"^ustawy z dnia 26 czerwca 1974 r\. [–-] Kodeks pracy"), "kp"),
    (re.compile(r"^ustawy z dnia 23 kwietnia 1964 r\. [–-] Kodeks cywilny"), "kc"),
    (re.compile(r"^ustawy z dnia 30 maja 2014 r\. o prawach konsumenta"), "upk"),
    (re.compile(r"^ustawy o prawach konsumenta"), "upk"),
    (re.compile(r"^(?:niniejszej ustawy|kodeksu\b|niniejszego kodeksu)"), "self"),
    (
        re.compile(
            r"^(?:ustaw[yaie]|rozporządze|dyrektyw|Kodeksu|kodeksu postępowania|Konstytucji"
            r"|Prawa|Traktatu|tej ustawy|tego rozporządzenia|k\.p\.c\.|Ordynacji|Karty)"
        ),
        None,
    ),
)


@dataclass
class _Chain:
    start: int
    end: int
    raw: str
    levels: list[tuple[str, list[str]]]  # (kind, numbers) from outermost to innermost
    relative: bool


def _numbers(spec: str) -> list[str]:
    out: list[str] = []
    for item in _ITEM_SPLIT.split(spec):
        start, *rest = _RANGE_SPLIT.split(item)
        if rest:
            expanded = expand_range(Number.parse(start), Number.parse(rest[-1]))
            if expanded is not None:
                out += [n.ascii for n in expanded]
                continue
            out += [Number.parse(start).ascii, Number.parse(rest[-1]).ascii]
        else:
            out.append(Number.parse(start).ascii)
    return out


def _letters(spec: str) -> list[str]:
    out: list[str] = []
    for item in _ITEM_SPLIT.split(spec):
        start, *rest = _RANGE_SPLIT.split(item)
        if rest:
            out += expand_letter_range(start, rest[-1]) or [start, rest[-1]]
        else:
            out.append(start)
    return out


def _chains(text: str) -> list[_Chain]:
    chains = []
    for m in _CHAIN.finditer(text):
        g = m.groupdict()
        levels: list[tuple[str, list[str]]] = []
        if g["art"]:
            levels.append(("art", _numbers(g["art"])))
        for kind in ("par", "ust", "pkt"):
            spec = g[f"{kind}0"] or g[kind]
            if spec:
                levels.append((kind, _numbers(spec)))
        if spec := g["lit0"] or g["lit"]:
            levels.append(("lit", _letters(spec)))
        raw = m.group().rstrip(" ,")
        chains.append(_Chain(m.start(), m.start() + len(raw), raw, levels, not g["art"]))
    return chains


def _series_act(text: str, chains: list[_Chain], i: int) -> tuple[int, str | None]:
    """Index of the last chain in the series starting at `i`, and the act named after it
    ("self" = the current act, None = an act outside the corpus)."""
    j = i
    while j + 1 < len(chains) and _SERIES_GAP.match(text[chains[j].end : chains[j + 1].start]):
        j += 1
    after = text[chains[j].end :].lstrip()
    for pattern, act in _ACT_SUFFIXES:
        if pattern.match(after):
            return j, act
    return j, "self"


def _relative_base(provision: Provision, first_kind: str, by_id: dict[str, Provision]) -> str:
    """Id prefix a relative chain hangs from: "§ 2" -> article; "pkt 3" -> the paragraph or
    section the provision is in (or the article); "lit. a" -> the current point."""
    article_id = "/".join(provision.id.split("/")[:2])
    if first_kind in ("par", "ust"):
        return article_id
    node: Provision | None = provision
    wanted = ("point",) if first_kind == "lit" else ("paragraph", "section", "article")
    while node is not None and node.kind not in wanted:
        node = by_id.get(node.parent_id) if node.parent_id else None
    return node.id if node else article_id


def _targets(chain: _Chain, act: str, base: str | None) -> list[str]:
    parts = [[f"{kind}-{n}" for n in numbers] for kind, numbers in chain.levels]
    prefix = base if base is not None else act
    return ["/".join([prefix, *combo]) for combo in product(*parts)]


def extract_refs(provisions: list[Provision], known_ids: set[str]) -> None:
    """Fill `refs` of every provision in place (text must be in source notation)."""
    by_id = {p.id: p for p in provisions}
    for p in provisions:
        if p.kind == "annex":
            continue
        refs: list[Ref] = []
        for text in (p.text, p.closing):
            chains = _chains(text)
            i = 0
            while i < len(chains):
                last, act = _series_act(text, chains, i)
                series = _inherit_levels(chains[i : last + 1])
                for chain in series:
                    refs += _chain_refs(chain, act, p, by_id, known_ids)
                i = last + 1
        p.refs = refs


def _chain_refs(
    chain: _Chain, act: str | None, p: Provision, by_id: dict, known_ids: set[str]
) -> list[Ref]:
    if act is None:
        return [Ref(raw=chain.raw, scope="external")]
    target_act = p.act if act == "self" else act
    scope = "internal" if target_act == p.act else "cross_act"
    if chain.relative and scope == "internal":
        base = _relative_base(p, chain.levels[0][0], by_id)
        targets = _targets(chain, target_act, base)
    elif chain.relative:
        return [Ref(raw=chain.raw, scope=scope)]  # "§ 2 Kodeksu cywilnego" – incomplete
    else:
        targets = _targets(chain, target_act, None)
    refs = []
    for target in targets:
        resolved = _resolve(target, known_ids)
        refs.append(Ref(chain.raw, scope, resolved or target, resolved is not None))
    return refs


_LEVEL_RANK = {"art": 0, "par": 1, "ust": 1, "pkt": 2, "lit": 3}


def _inherit_levels(series: list[_Chain]) -> list[_Chain]:
    """In "art. 12 ust. 1 pkt 1–12 i ust. 2" the second chain means art. 12 ust. 2: a chain
    that starts below the previous chain's top level inherits the levels above it."""
    out: list[_Chain] = []
    for chain in series:
        prev = out[-1] if out else None
        rank = _LEVEL_RANK[chain.levels[0][0]]
        if prev is not None and _LEVEL_RANK[prev.levels[0][0]] < rank:
            inherited = [
                (kind, numbers[-1:]) for kind, numbers in prev.levels if _LEVEL_RANK[kind] < rank
            ]
            chain = _Chain(
                chain.start,
                chain.end,
                chain.raw,
                inherited + chain.levels,
                relative=prev.relative,
            )
        out.append(chain)
    return out


def _resolve(target: str, known_ids: set[str]) -> str | None:
    """The target id, or the id with a skipped first sub-unit filled in.

    "art. 38 pkt 1" in an article that later gained a second section means art. 38 ust. 1
    pkt 1; amendments that split an article do not rewrite references to it.
    """
    if target in known_ids:
        return target
    act, article, *rest = target.split("/")
    if rest and not rest[0].startswith(("par-", "ust-")):
        for sub in ("par-1", "ust-1"):
            candidate = "/".join([act, article, sub, *rest])
            if candidate in known_ids:
                return candidate
    return None
