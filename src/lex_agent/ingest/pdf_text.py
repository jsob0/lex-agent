"""Text extraction from Chancellery of the Sejm PDFs (ISAP unified text, type "U").

Spans are classified by font and size (verified on the Labour Code, Civil Code and
Consumer Rights Act):
- >= 11 pt: body of the act,
- 10 pt "Times": in-body annotations ("(zawierający art. 397–404 – uchylony)", the withdrawal
  form template) and the legal-status date in the page footer (a date-only line – dropped),
- 10 pt "Times,Bold": margin notes ("Dodany § 3 … wejdzie w życie z dn. …") – collected
  separately, since they describe future amendments,
- < 11 pt "TimesNewRomanPS*": footnotes at the bottom of the page – dropped,
- 9 pt "Times New Roman CE": the "©Kancelaria Sejmu s. N/M" footer – dropped,
- superscript: inserted numbering in brackets ("[1c]" in "Art. 22[1c]") – kept;
  footnote marker ("14)") – dropped.
"""

import re
from dataclasses import dataclass

import pymupdf

BODY_MIN_SIZE = 11.0
ANNOTATION_MIN_SIZE = 9.5
_SUPERSCRIPT_FLAG = 1
_INSERTED_NUMBER = re.compile(r"^\[[0-9a-z]+\]$")
_FOOTER_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SPACES = re.compile(r"[ \t ]+")


@dataclass(frozen=True)
class ExtractedText:
    text: str
    margin_notes: list[str]
    pages: int
    lines: int


def _normalize(text: str) -> str:
    return _SPACES.sub(" ", text).strip()


def _is_body(span: dict) -> bool:
    if span["size"] >= BODY_MIN_SIZE:
        return True
    return span["font"] == "Times" and span["size"] >= ANNOTATION_MIN_SIZE


def _is_margin_note(span: dict) -> bool:
    return span["font"] == "Times,Bold" and ANNOTATION_MIN_SIZE <= span["size"] < BODY_MIN_SIZE


def _line_text(spans: list[dict]) -> str:
    parts: list[str] = []
    has_body = False
    for span in spans:
        text = span["text"]
        if span["flags"] & _SUPERSCRIPT_FLAG:
            # Whitespace set in the superscript font still separates words ("295[1] i").
            if not text.strip() or _INSERTED_NUMBER.match(text.strip()):
                parts.append(text)
        elif _is_body(span):
            parts.append(text)
            has_body = has_body or bool(text.strip())
    line = _normalize("".join(parts)) if has_body else ""
    return "" if _FOOTER_DATE.match(line) else line


@dataclass
class _VisualLine:
    x0: float
    y0: float
    y1: float
    text: str


def _same_visual_line(a: _VisualLine, b: _VisualLine) -> bool:
    overlap = min(a.y1, b.y1) - max(a.y0, b.y0)
    return overlap > 0.5 * min(a.y1 - a.y0, b.y1 - b.y0)


def _merge_visual_lines(lines: list[_VisualLine]) -> list[str]:
    """Merge PyMuPDF lines that sit on one printed line.

    In fully justified lines with wide gaps PyMuPDF emits every word as its own line
    ("§", "3.", "Inwestor", …), and a point number set off by a tab ("1)") is a separate
    line too. Lines are grouped by vertical overlap and joined left to right.
    """
    groups: list[list[_VisualLine]] = []
    for line in lines:
        if groups and _same_visual_line(groups[-1][0], line):
            groups[-1].append(line)
        else:
            groups.append([line])
    return [" ".join(part.text for part in sorted(g, key=lambda p: p.x0)) for g in groups]


def extract_text(pdf_bytes: bytes) -> ExtractedText:
    """Return the body of the act line by line, plus the margin notes.

    Line breaks and end-of-line hyphenation ("okreś-/lony") are kept as in the PDF;
    joining them is the structure parser's job.
    """
    lines: list[str] = []
    notes: list[str] = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        pages = doc.page_count
        for page in doc:
            page_lines: list[_VisualLine] = []
            for block in page.get_text("dict", sort=True)["blocks"]:
                note_parts: list[str] = []
                for line in block.get("lines", []):
                    spans = line["spans"]
                    if any(_is_margin_note(s) for s in spans):
                        note_parts.append("".join(s["text"] for s in spans))
                    elif text := _line_text(spans):
                        x0, y0, _, y1 = line["bbox"]
                        page_lines.append(_VisualLine(x0, y0, y1, text))
                if note := _normalize(" ".join(note_parts)):
                    notes.append(f"p. {page.number + 1}: {note}")
            lines.extend(_merge_visual_lines(page_lines))
    return ExtractedText(
        text="\n".join(lines) + "\n", margin_notes=notes, pages=pages, lines=len(lines)
    )
