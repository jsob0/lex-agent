"""Structure parser: extracted act text -> provision tree with references."""

from dataclasses import dataclass
from pathlib import Path

from lex_agent.acts import ACTS, Act
from lex_agent.parse.designation import to_display
from lex_agent.parse.model import Provision, read_jsonl, render, write_jsonl
from lex_agent.parse.references import extract_refs
from lex_agent.parse.tree import build_tree

__all__ = ["CorpusParse", "Provision", "parse_corpus", "read_jsonl", "render", "write_jsonl"]


@dataclass
class CorpusParse:
    provisions: dict[str, list[Provision]]
    warnings: dict[str, list[str]]


def parse_corpus(raw_dir: Path, acts: tuple[Act, ...] = ACTS) -> CorpusParse:
    """Parse all acts together, so cross-act references can be resolved."""
    provisions: dict[str, list[Provision]] = {}
    warnings: dict[str, list[str]] = {}
    for act in acts:
        result = build_tree(act, (raw_dir / act.slug / "text.txt").read_text(encoding="utf-8"))
        provisions[act.slug], warnings[act.slug] = result.provisions, result.warnings
    known_ids = {p.id for items in provisions.values() for p in items}
    for items in provisions.values():
        extract_refs(items, known_ids)
        for p in items:
            p.text, p.closing = to_display(p.text), to_display(p.closing)
            for ref in p.refs:
                ref.raw = to_display(ref.raw)
    return CorpusParse(provisions, warnings)
