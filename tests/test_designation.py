from lex_agent.parse.designation import (
    Number,
    expand_letter_range,
    expand_range,
    follows,
    letter_follows,
    to_display,
)


def test_parse_and_forms():
    n = Number.parse("22[1c]")
    assert (n.base, n.sup_num, n.sup_letters) == (22, 1, "c")
    assert n.ascii == "22^1c"
    assert n.display == "22¹ᶜ"
    assert Number.parse("5ga").ascii == "5ga"
    assert Number.parse("67[17]").display == "67¹⁷"
    assert Number.from_ascii("22^1c") == n


def test_order():
    numbers = ["23", "22[1a]", "22", "22[1]", "22[2]"]
    assert sorted(numbers, key=Number.parse) == ["22", "22[1]", "22[1a]", "22[2]", "23"]


def test_follows():
    assert follows(None, Number.parse("1"))
    assert not follows(None, Number.parse("2"))
    assert follows(Number.parse("1"), Number.parse("1[1]"))
    assert follows(Number.parse("1[2]"), Number.parse("2"))
    assert follows(Number.parse("5"), Number.parse("5ga"))
    assert not follows(Number.parse("3"), Number.parse("1123"))
    assert not follows(Number.parse("3"), Number.parse("2"))


def test_letter_follows():
    assert letter_follows(None, "a")
    assert letter_follows("a", "b")
    assert not letter_follows(None, "w")
    assert not letter_follows("a", "w")


def test_expand_range():
    def expand(a, b):
        return [n.ascii for n in expand_range(Number.parse(a), Number.parse(b))]

    assert expand("266", "269") == ["266", "267", "268", "269"]
    assert expand("67[1]", "67[3]") == ["67^1", "67^2", "67^3"]
    assert expand("288", "290[1]") == ["288", "289", "290", "290^1"]
    assert expand_range(Number.parse("22[1a]"), Number.parse("22[1c]")) is None
    assert expand_letter_range("a", "c") == ["a", "b", "c"]


def test_to_display_only_converts_numbering():
    assert to_display("art. 22[1] § 1[2] i art. 5") == "art. 22¹ § 1² i art. 5"
    assert to_display("[w tym miejscu]") == "[w tym miejscu]"
