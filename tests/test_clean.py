from lex_agent.parse.clean import join_lines, strip_wording_markers, vocabulary


def test_future_wording_is_dropped_and_current_kept():
    text = "[5) stare brzmienie;]\n<5) nowe brzmienie;>\n<6a) nowy punkt;>\n7) bez zmian;"
    assert strip_wording_markers(text) == "5) stare brzmienie;\n\n\n7) bez zmian;"


def test_inline_markers_and_nested_numbering():
    assert (
        strip_wording_markers("o [i\ntreści]\n<warunkach\ngwarancji> umowy")
        == "o i\ntreści\n umowy"
    )
    assert strip_wording_markers("[Art. 22[1]. Treść.]") == "Art. 22[1]. Treść."
    assert strip_wording_markers("Art. 8. <1.> Najpóźniej") == "Art. 8.  Najpóźniej"
    assert strip_wording_markers("§ 1[1]. Treść") == "§ 1[1]. Treść"


def test_word_break_is_joined():
    vocab = vocabulary("określonym stanowisku")
    assert join_lines(["na okreś-", "lonym stanowisku"], vocab) == "na określonym stanowisku"


def test_repeated_hyphen_keeps_compound():
    assert (
        join_lines(["interes społeczno-", "-gospodarczy."], set())
        == "interes społeczno-gospodarczy."
    )


def test_compound_recognised_from_vocabulary():
    vocab = vocabulary("zajęć rewalidacyjno-wychowawczych")
    assert join_lines(["rewalidacyjno-", "wychowawczych"], vocab) == "rewalidacyjno-wychowawczych"


def test_compound_adjective_without_other_occurrences():
    vocab = vocabulary("zajęcia wychowawczych")
    assert join_lines(["rewalidacyjno-", "wychowawczych"], vocab) == "rewalidacyjno-wychowawczych"


def test_lines_are_joined_with_single_spaces():
    assert join_lines(["Art. 1.  Kodeks", "", "  pracy"], set()) == "Art. 1. Kodeks pracy"
