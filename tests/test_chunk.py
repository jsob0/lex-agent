from lex_agent.acts import ACTS_BY_SLUG
from lex_agent.chunk import chunk_act
from lex_agent.parse.tree import build_tree

CODE_TEXT = """\
DZIAŁ PIERWSZY
Przepisy ogólne
Rozdział I
Przepisy wstępne
Art. 1. Krótki artykuł.
Art. 2. § 1. Pracodawca jest obowiązany:
1) pierwszy obowiązek opisany dość długim zdaniem;
2) drugi obowiązek opisany dość długim zdaniem;
3) trzeci obowiązek opisany dość długim zdaniem
– chyba że ustawa stanowi inaczej.
§ 2. (uchylony)
§ 3. Przepis § 1 stosuje się odpowiednio.
Art. 3. (uchylony)
Art. 4. Treść bez oznaczenia paragrafu, czyli paragraf pierwszy.
§ 2. Drugi paragraf.
"""

STATUTE_TEXT = """\
Rozdział 1
Przepisy ogólne
Art. 1. 1. Ustęp pierwszy.
2. Ustęp drugi.
Art. 2. (uchylony)
WZÓR FORMULARZA ODSTĄPIENIA
– Adresat [wpisać nazwę]
"""


def _code():
    return build_tree(ACTS_BY_SLUG["kp"], CODE_TEXT).provisions


def _in_force_ids(provisions):
    dropped = {p.id for p in provisions if p.status != "in_force" or p.kind == "annex"}
    return {
        p.id
        for p in provisions
        if p.id not in dropped and not any(p.id.startswith(d + "/") for d in dropped)
    }


def test_article_strategy_one_chunk_per_in_force_article():
    chunks = chunk_act(_code(), "article")
    assert [c.id for c in chunks] == ["kp/art-1", "kp/art-2", "kp/art-4"]
    art2 = chunks[1]
    assert "uchylony" not in art2.body
    assert "kp/art-2/par-2" not in art2.provision_ids
    assert art2.body.endswith("§ 3. Przepis § 1 stosuje się odpowiednio.")


def test_header_names_act_and_chapters():
    chunk = chunk_act(_code(), "article")[0]
    assert chunk.citation == "art. 1 Kodeksu pracy"
    assert chunk.header.splitlines() == [
        "art. 1 Kodeksu pracy",
        "Dział PIERWSZY. Przepisy ogólne > Rozdział I. Przepisy wstępne",
    ]
    assert chunk.text == f"{chunk.header}\n{chunk.body}"


def test_split_keeps_short_articles_whole():
    assert [c.id for c in chunk_act(_code(), "split")] == ["kp/art-1", "kp/art-2", "kp/art-4"]


def test_split_long_list_repeats_lead_and_keeps_closing_last():
    chunks = [c for c in chunk_act(_code(), "split", max_chars=140) if c.article_id == "kp/art-2"]
    assert [c.label for c in chunks] == [
        "art. 2 § 1 pkt 1",
        "art. 2 § 1 pkt 2",
        "art. 2 § 1 pkt 3",
        "art. 2 § 3",
    ]
    for c in chunks[:3]:
        assert c.body.startswith("Art. 2.\n§ 1. Pracodawca jest obowiązany:\n")
        assert {"kp/art-2", "kp/art-2/par-1"} <= set(c.provision_ids)
    assert "chyba że" in chunks[2].body
    assert "chyba że" not in chunks[0].body
    assert all(len(c.body) <= 140 for c in chunks)


def test_split_packs_siblings_into_ranges():
    chunks = [c for c in chunk_act(_code(), "split", max_chars=200) if c.article_id == "kp/art-2"]
    assert [c.label for c in chunks] == ["art. 2 § 1 pkt 1–2", "art. 2 § 1 pkt 3", "art. 2 § 3"]
    assert chunks[0].id == "kp/art-2/par-1/pkt-1"


def test_split_unnumbered_first_paragraph():
    chunks = [c for c in chunk_act(_code(), "split", max_chars=60) if c.article_id == "kp/art-4"]
    assert [c.id for c in chunks] == ["kp/art-4#0", "kp/art-4/par-2"]
    assert chunks[0].body == "Art. 4.\nTreść bez oznaczenia paragrafu, czyli paragraf pierwszy."


def test_split_covers_all_in_force_units_with_unique_stable_ids():
    provisions = _code()
    for max_chars in (60, 140, 200, 250, 1500):
        chunks = chunk_act(provisions, "split", max_chars=max_chars)
        covered = {pid for c in chunks for pid in c.provision_ids}
        assert covered == _in_force_ids(provisions)
        ids = [c.id for c in chunks]
        assert len(ids) == len(set(ids))
        assert ids == [c.id for c in chunk_act(provisions, "split", max_chars=max_chars)]


def test_statute_skips_annex_and_repealed():
    provisions = build_tree(ACTS_BY_SLUG["upk"], STATUTE_TEXT).provisions
    assert any(p.kind == "annex" for p in provisions)
    chunks = chunk_act(provisions, "split", max_chars=30)
    assert [c.label for c in chunks] == ["art. 1 ust. 1", "art. 1 ust. 2"]
    assert chunks[0].citation == "art. 1 ust. 1 ustawy o prawach konsumenta"
