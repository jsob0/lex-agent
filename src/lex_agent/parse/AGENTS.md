# parse

Turns the extracted text of each act (`data/raw/<slug>/text.txt`) into a provision tree with resolved cross-references, written to `data/parsed/<slug>.jsonl`.

## Structure
- `__init__.py` — `parse_corpus()`: parses all acts, extracts references against the ids of the whole corpus, converts text to display notation.
- `tree.py` — line-based state machine: headings → article → §/ust. → point → letter; repealed/omitted ranges; annex split.
- `clean.py` — wording markers (`[current]` kept, `<future>` dropped), line joining and hyphenation.
- `designation.py` — `Number` (parse, order, ASCII/display forms), numbering continuity checks, range expansion.
- `references.py` — reference chains ("art. 36 § 1 pkt 2", "§ 2 i 3"), series, act suffixes, resolution.
- `model.py` — `Provision`, `Ref`, `Heading`; JSONL read/write; `render()` of a provision with its descendants; `marker()` ("Art. 5.", "§ 2.", "3)").
- `report.py` — summary table printed by `lex-agent parse`.

## Flow
`body_lines()` (split annex, strip wording markers, normalize) → `_Builder.feed()` per line → `finish()` joins lines per node → `extract_refs()` (source notation `22[1]`) → `to_display()` (`22¹`).

## Contracts
- One JSON object per provision, in document order (`order`). Ids: `<act>/art-<n>[/par-<n>|/ust-<n>][/pkt-<n>][/lit-<x>]`, numbers in ASCII form (`kp/art-22^1c/par-1`); annex: `<act>/annex-1`.
- `text` is the node's own text; for a unit with points it is the lead-in, and `closing` holds the common closing part after the list ("– chyba że …"). Full text of a unit: `render(provisions, id)`.
- `label` is "art. 22¹ᶜ § 1"; `citation` adds the act name in the genitive ("… Kodeksu pracy").
- `path` (headings) is set on articles only; children inherit it via `parent_id`.
- Repealed/omitted units keep their annotation as `text` ("(uchylony)") and set `status`. Article ranges ("Art. 266–280.", "(zawierający art. 19–21 – uchylony)") are expanded into one record per article.
- `Ref.target` is the referenced id (None for acts outside the corpus); `resolved` says it exists. Pending amendments (`<…>`) are not represented.

## Conventions and pitfalls
- Unit boundaries are accepted only if numbering continues (`follows()`); a wrapped line starting with "2)" or "§ 3." stays text. An article may start at "§ 2." when § 1 is unnumbered (Civil Code art. 263, 535).
- A "– …" line after a point is buffered: the list's closing part if the list ends, otherwise a clause of the last point.
- Chains joined by commas/conjunctions form a series: an act name after the last chain applies to all, and a chain starting lower ("… pkt 1–12 i ust. 2") inherits the higher levels of the previous one.
- `tests/test_parsed_corpus.py` checks that `render()` reproduces every article of the real snapshot character for character; run it after any parser change.
