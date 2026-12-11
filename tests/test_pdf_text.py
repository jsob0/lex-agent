from lex_agent.ingest.pdf_text import _line_text


def span(text: str, size: float = 12.0, font: str = "Times", superscript: bool = False) -> dict:
    return {"text": text, "size": size, "font": font, "flags": 1 if superscript else 0}


def test_keeps_inserted_article_number():
    spans = [span("Art. 22"), span("[1c]", 8, superscript=True), span(". § 1. Jeżeli")]
    assert _line_text(spans) == "Art. 22[1c]. § 1. Jeżeli"


def test_drops_footnote_marker():
    spans = [span("Kodeks pracy"), span("1)", 8, superscript=True)]
    assert _line_text(spans) == "Kodeks pracy"


def test_superscript_whitespace_separates_words():
    spans = [
        span("(zawierający art. 295", 10),
        span("[1] ", 6.5, superscript=True),
        span("i", 10),
        span(" ", 6.5, superscript=True),
        span("art. 295", 10),
        span("[2] ", 6.5, superscript=True),
        span("– uchylony) ", 10),
    ]
    assert _line_text(spans) == "(zawierający art. 295[1] i art. 295[2] – uchylony)"


def test_drops_footnote_text_and_page_footer():
    assert _line_text([span("Niniejsza ustawa dokonuje", 10, "TimesNewRomanPSMT")]) == ""
    assert _line_text([span("©Kancelaria Sejmu ", 9, "Times New Roman CE")]) == ""
    assert _line_text([span("2026-11-18 ", 10)]) == ""


def test_normalizes_justified_spacing():
    assert _line_text([span("kierownictwem        oraz  w")]) == "kierownictwem oraz w"


def test_words_of_one_printed_line_are_merged_left_to_right():
    from lex_agent.ingest.pdf_text import _merge_visual_lines, _VisualLine

    lines = [
        _VisualLine(x0=80, y0=100, y1=112, text="3."),
        _VisualLine(x0=60, y0=100, y1=112, text="§"),
        _VisualLine(x0=100, y0=101, y1=113, text="Inwestor ponosi"),
        _VisualLine(x0=60, y0=114, y1=126, text="odpowiedzialność"),
    ]
    assert _merge_visual_lines(lines) == ["§ 3. Inwestor ponosi", "odpowiedzialność"]
