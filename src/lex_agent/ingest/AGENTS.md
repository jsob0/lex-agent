# ingest

Fetches the texts of the acts from the Sejm ELI API and stores raw data in `data/raw/<slug>/`.

## Structure
- `eli.py` — ELI API client; picks the type `U` text (ISAP unified text) of the base act.
- `pdf_text.py` — PDF text extraction (PyMuPDF): spans classified by font/size; PyMuPDF lines on one printed line are merged.
- `fetch.py` — `fetch_act()` (download + extract) and `extract_act()` (re-extract from the stored PDF, keeping the snapshot).

## Contracts
`data/raw/<slug>/`:
- `source.pdf` — the original PDF (sha256 in `meta.json`),
- `text.txt` — body of the act line by line, without footnotes and page footers; line breaks and hyphenation as in the PDF,
- `margin_notes.txt` — margin notes (`p. N: …`), mostly amendments taking effect in the future,
- `meta.json` — ELI, title, status, source, fetch time.

Superscript numbering is written as in the PDF: `Art. 22[1c]` = art. 22¹ᶜ, `§ 1[1]` = § 1¹.

## Conventions and pitfalls
- Why `U` rather than HTML or the consolidated text from the announcement: `docs/notes/01-data-source-and-models.md`.
- The font heuristics are tuned to the 2026 Chancellery of the Sejm PDFs; after `make fetch` or `make extract`, check that line counts and numbering continuity still hold.
- The Consumer Rights Act contains `[old]` / `<new>` wording markers for future amendments; extraction keeps them and `parse/clean.py` resolves them.
