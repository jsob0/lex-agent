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
            for block in page.get_text("dict", sort=True)["blocks"]:
                note_parts: list[str] = []
                for line in block.get("lines", []):
                    spans = line["spans"]
                    if any(_is_margin_note(s) for s in spans):
                        note_parts.append("".join(s["text"] for s in spans))
                    elif text := _line_text(spans):
                        lines.append(text)
                if note := _normalize(" ".join(note_parts)):
                    notes.append(f"p. {page.number + 1}: {note}")
    return ExtractedText(
        text="\n".join(lines) + "\n", margin_notes=notes, pages=pages, lines=len(lines)
    )
