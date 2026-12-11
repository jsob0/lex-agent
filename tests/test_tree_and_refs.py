from lex_agent.acts import ACTS_BY_SLUG
from lex_agent.parse.model import render
from lex_agent.parse.references import extract_refs
from lex_agent.parse.tree import build_tree

CODE_TEXT = """\
Dz. U. 1974 Nr 24 poz. 141
U S TAWA
Preambuła (uchylona)
DZIAŁ PIERWSZY
Przepisy ogólne
Rozdział I
Przepisy
wstępne
Art. 1. Treść artykułu
pierwszego.
Art. 2. § 1. Pracodawca może:
1) pierwszy punkt;
2) drugi punkt obejmujący:
a) literę a,
b) literę b
– chyba że ustawa stanowi inaczej.
§ 1[1]. Przepis § 1 pkt 2 lit. a stosuje się odpowiednio.
§ 2. (uchylony)
Rozdział II
(zawierający art. 3–5 – uchylony)
Art. 6. Lista:
1) pierwszy, o którym mowa w pkt 2
– jeżeli tak, oraz
2) drugi.
Art. 7. Treść bez oznaczenia paragrafu.
§ 2. (uchylony)
Art. 8–9. (pominięte)
Art. 10. Stosuje się art. 2 § 1 pkt 1 i 2 oraz § 1[1].
Art. 11. Stosuje się art. 535 Kodeksu cywilnego.
Art. 12. Stosuje się art. 5 ustawy z dnia 1 stycznia 2000 r. o czymś.
"""

STATUTE_TEXT = """\
Rozdział 1
Przepisy ogólne
Art. 1. 1. Ustęp pierwszy:
1) punkt;
[2) stare brzmienie;]
<2) nowe brzmienie;>
<2a) dodany punkt;>
2. Ustęp drugi odsyła do art. 1 pkt 2 oraz ust. 1 pkt 1.
Art. 2. (uchylony)
WZÓR FORMULARZA ODSTĄPIENIA
– Adresat [wpisać nazwę]
"""


def _code():
    result = build_tree(ACTS_BY_SLUG["kp"], CODE_TEXT)
    known = {p.id for p in result.provisions} | {"kc/art-535"}
    extract_refs(result.provisions, known)
    return {p.id: p for p in result.provisions}, result


def test_headings_and_preamble():
    by_id, result = _code()
    art1 = by_id["kp/art-1"]
    assert art1.text == "Treść artykułu pierwszego."
    assert [(h.kind, h.number, h.title) for h in art1.path] == [
        ("dział", "PIERWSZY", "Przepisy ogólne"),
        ("rozdział", "I", "Przepisy wstępne"),
    ]
    assert result.warnings == []


def test_units_labels_and_closing():
    by_id, _ = _code()
    assert by_id["kp/art-2/par-1"].text == "Pracodawca może:"
    assert by_id["kp/art-2/par-1"].closing == "chyba że ustawa stanowi inaczej."
    assert by_id["kp/art-2/par-1/pkt-2/lit-b"].text == "literę b"
    assert by_id["kp/art-2/par-1^1"].label == "art. 2 § 1¹"
    assert by_id["kp/art-2/par-1/pkt-2/lit-a"].citation == "art. 2 § 1 pkt 2 lit. a Kodeksu pracy"
    assert by_id["kp/art-2/par-2"].status == "repealed"


def test_dash_clause_inside_a_list_stays_with_its_point():
    by_id, _ = _code()
    assert by_id["kp/art-6/pkt-1"].text.endswith("w pkt 2 – jeżeli tak, oraz")
    assert by_id["kp/art-6"].closing == ""


def test_repealed_and_omitted_ranges():
    by_id, _ = _code()
    assert [by_id[f"kp/art-{n}"].status for n in (3, 4, 5)] == ["repealed"] * 3
    assert by_id["kp/art-3"].path[-1].number == "II"
    assert [by_id[f"kp/art-{n}"].status for n in (8, 9)] == ["omitted"] * 2


def test_unnumbered_first_paragraph():
    by_id, _ = _code()
    assert by_id["kp/art-7"].text == "Treść bez oznaczenia paragrafu."
    assert by_id["kp/art-7/par-2"].status == "repealed"


def test_render_reproduces_article():
    _, result = _code()
    assert render(result.provisions, "kp/art-2").splitlines() == [
        "Art. 2. § 1. Pracodawca może:",
        "1) pierwszy punkt;",
        "2) drugi punkt obejmujący:",
        "a) literę a,",
        "b) literę b",
        "– chyba że ustawa stanowi inaczej.",
        "§ 1¹. Przepis § 1 pkt 2 lit. a stosuje się odpowiednio.",
        "§ 2. (uchylony)",
    ]


def test_relative_references():
    by_id, _ = _code()
    [ref] = by_id["kp/art-2/par-1^1"].refs
    assert (ref.target, ref.scope, ref.resolved) == ("kp/art-2/par-1/pkt-2/lit-a", "internal", True)
    [sibling] = by_id["kp/art-6/pkt-1"].refs
    assert sibling.target == "kp/art-6/pkt-2"


def test_series_inherits_article():
    by_id, _ = _code()
    targets = [r.target for r in by_id["kp/art-10"].refs]
    assert targets == ["kp/art-2/par-1/pkt-1", "kp/art-2/par-1/pkt-2", "kp/art-2/par-1^1"]
    assert all(r.resolved for r in by_id["kp/art-10"].refs)


def test_cross_act_and_external_references():
    by_id, _ = _code()
    [cross] = by_id["kp/art-11"].refs
    assert (cross.scope, cross.target, cross.resolved) == ("cross_act", "kc/art-535", True)
    [external] = by_id["kp/art-12"].refs
    assert (external.scope, external.target) == ("external", None)


def test_statute_sections_wording_markers_and_annex():
    result = build_tree(ACTS_BY_SLUG["upk"], STATUTE_TEXT)
    extract_refs(result.provisions, {p.id for p in result.provisions})
    by_id = {p.id: p for p in result.provisions}
    assert by_id["upk/art-1/ust-1/pkt-2"].text == "stare brzmienie;"
    assert "upk/art-1/ust-1/pkt-2a" not in by_id
    assert by_id["upk/art-2"].status == "repealed"
    # "art. 1 pkt 2" skips the section level; resolution fills in ust. 1.
    assert [r.target for r in by_id["upk/art-1/ust-2"].refs] == [
        "upk/art-1/ust-1/pkt-2",
        "upk/art-1/ust-1/pkt-1",
    ]
    annex = by_id["upk/annex-1"]
    assert annex.text.endswith("[wpisać nazwę]")
