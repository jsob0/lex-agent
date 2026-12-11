"""Invariants and known cases on the real snapshot in data/raw/."""

import re
from functools import cache
from pathlib import Path

import pytest

from lex_agent.acts import ACTS, ACTS_BY_SLUG
from lex_agent.parse import parse_corpus, render
from lex_agent.parse import tree as t
from lex_agent.parse.clean import join_lines, vocabulary
from lex_agent.parse.designation import Number, to_display

RAW = Path(__file__).parent.parent / "data" / "raw"


@cache
def corpus():
    return parse_corpus(RAW)


@cache
def by_id(slug: str):
    return {p.id: p for p in corpus().provisions[slug]}


def _source_articles(slug: str) -> dict[str, str]:
    """Cleaned source text of every single (non-range) article, keyed by id."""
    lines, _ = t.body_lines((RAW / slug / "text.txt").read_text(encoding="utf-8"))
    vocab = vocabulary("\n".join(lines))
    segments: dict[str, list[str]] = {}
    current = None
    for line in lines:
        m = t._ARTICLE.match(line)
        if m and not m.group(2):
            current = f"{slug}/art-{Number.parse(m.group(1)).ascii}"
            segments[current] = [line]
        elif m or t._HEADING.match(line) or t._REPEALED_RANGE_NOTE.match(line):
            current = None
        elif current:
            segments[current].append(line)
    return {k: to_display(join_lines(v, vocab)) for k, v in segments.items()}


@pytest.mark.parametrize("slug", [a.slug for a in ACTS])
def test_tree_reproduces_every_article(slug):
    provisions = corpus().provisions[slug]
    mismatched = [
        article_id
        for article_id, source in _source_articles(slug).items()
        if re.sub(r"\s+", " ", render(provisions, article_id)) != source
    ]
    assert mismatched == []


@pytest.mark.parametrize("slug", [a.slug for a in ACTS])
def test_structure_invariants(slug):
    provisions = corpus().provisions[slug]
    assert corpus().warnings[slug] == []
    articles = [Number.from_ascii(p.number) for p in provisions if p.kind == "article"]
    assert articles == sorted(articles) and len(set(articles)) == len(articles)
    for p in provisions:
        if p.kind != "annex":
            assert p.text or p.closing or _has_children(slug, p.id), p.id


def _has_children(slug: str, provision_id: str) -> bool:
    return any(p.parent_id == provision_id for p in corpus().provisions[slug])


@pytest.mark.parametrize("slug", [a.slug for a in ACTS])
def test_references_mostly_resolve(slug):
    refs = [r for p in corpus().provisions[slug] for r in p.refs if r.scope != "external"]
    assert sum(r.resolved for r in refs) / len(refs) > 0.99


def test_labour_code_cases():
    kp = by_id("kp")
    assert kp["kp/art-22^1c/par-1"].citation == "art. 22¹ᶜ § 1 Kodeksu pracy"
    assert "kontrolę trzeźwości" in kp["kp/art-22^1c/par-1"].text
    assert kp["kp/art-36/par-1/pkt-3"].text.startswith("3 miesiące")
    assert "kp/art-151^1/par-1/pkt-1/lit-c" in kp
    assert all(kp[f"kp/art-{n}"].status == "repealed" for n in range(266, 281))
    assert all(kp[f"kp/art-67^{n}"].status == "repealed" for n in range(1, 5))
    assert kp["kp/art-18^3b/par-1"].closing.startswith("chyba że pracodawca udowodni")


def test_civil_code_cases():
    kc = by_id("kc")
    assert all(kc[f"kc/art-{n}"].status == "repealed" for n in range(397, 405))
    assert "kc/art-860/par-3" not in kc  # added by an amendment in force from 2028
    assert kc["kc/art-535"].text.startswith("Przez umowę sprzedaży")
    assert [h.title for h in kc["kc/art-535"].path] == [
        "ZOBOWIĄZANIA",
        "Sprzedaż",
        "Przepisy ogólne",
    ]
    assert "kc/art-647^1/par-6" in kc


def test_consumer_rights_act_cases():
    upk = by_id("upk")
    assert "upk/art-2/pkt-5ga" not in upk
    assert "upk/art-7ac" not in upk
    assert "upk/art-8/pkt-6a" not in upk
    assert upk["upk/art-8/pkt-6"].text == "treści usług posprzedażnych i gwarancji;"
    assert upk["upk/art-27"].citation == "art. 27 ustawy o prawach konsumenta"
    assert all(upk[f"upk/art-{n}"].status == "omitted" for n in range(44, 51))
    assert upk["upk/annex-1"].text.startswith("WZÓR FORMULARZA")


def test_registry_and_corpus_agree():
    assert set(corpus().provisions) == set(ACTS_BY_SLUG)
