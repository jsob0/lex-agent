# Structure parser

Date: 2026-12-11

The parser turns the extracted text of each act into a tree of provisions (article → § or ust. → point → letter) with chapter headings, statuses and resolved cross-references. Output: `data/parsed/<slug>.jsonl`, one provision per line.

## Results

| Act | Provisions | Articles | §/ust. | Points | Letters | Repealed/omitted |
| --- | --- | --- | --- | --- | --- | --- |
| Labour Code | 2157 | 528 | 999 | 575 | 55 | 150 |
| Civil Code | 2774 | 1304 | 1319 | 147 | 4 | 149 |
| Consumer Rights Act | 446 | 81 | 161 | 173 | 30 | 12 |

| Act | References | Outside the corpus | In the corpus | Resolved |
| --- | --- | --- | --- | --- |
| Labour Code | 1215 | 33 | 1182 | 1181 (99.9%) |
| Civil Code | 253 | 3 | 250 | 250 (100%) |
| Consumer Rights Act | 280 | 18 | 262 | 262 (100%) |

The one unresolved reference is a genuine leftover in the law: art. 304² of the Labour Code refers to "art. 217 § 2", but art. 217 no longer has paragraphs.

**Lossless check**: for every one of the 1853 articles, the text rendered back from the tree equals the cleaned source text character for character (`tests/test_parsed_corpus.py`). Counts of recognised §/ust. units equal the number of matching lines in the cleaned source.

## Decisions

- **Display notation**: superscripts become Unicode in text, labels and citations ("art. 22¹ᶜ § 1"); ids use ASCII (`kp/art-22^1c/par-1`). The smoke test showed that a model flattens `151[1]` into "1511".
- **Future wording is dropped.** ISAP unified texts mark pending amendments: `[current wording]` and `<wording in force from a future date>`. The parser keeps the current wording only. Example: in the Consumer Rights Act, art. 7ac and art. 8 pkt 6a (in force from 27.09.2027) are absent, and art. 8 pkt 6 has its current text.
- **Repealed and omitted units are records**, not gaps: `get_article("kp", "20")` can answer "repealed" instead of "not found". Ranges ("Art. 266–280.", "(zawierający art. 19–21 – uchylony)") are expanded into one record per article.
- **No tiret level.** Lines starting with "– " in these acts are never list items. They are either the common closing part of an enumeration ("– chyba że pracodawca udowodni…", stored as `closing` of the enumerating unit) or a clause of the last point when the list continues after it.
- **Points keep no copy of the lead-in.** The lead-in sentence is the parent's `text`; chunking can prepend it, so the JSONL stays free of duplicated text.
- **References are resolved against the whole corpus**, so cross-act references ("art. 535 Kodeksu cywilnego") get a target too. In practice these acts contain none at article level: the Labour Code refers to "przepisy Kodeksu cywilnego" without article numbers.

## Problems found on the way

1. **Words of justified lines extracted one per line.** In lines with wide justification gaps PyMuPDF returns every word as a separate line ("§", "3.", "Inwestor", …), which hid § 3–6 of art. 647¹ of the Civil Code. Fixed in extraction by merging lines on the same printed line; the word multiset of every act stayed identical. The same fix put point numbers ("1)") on one line with their text.
2. **Unnumbered § 1.** When the other paragraphs were repealed, the unified text prints "Art. 535. Przez umowę sprzedaży…" followed by "§ 2. (uchylony)". The parser accepts "§ 2." as the first paragraph when the article already has text.
3. **Wrapped lines that look like units.** "1123)" at the start of a line is a Journal of Laws position, not point 1123. Every unit boundary must continue the numbering (base number grows by at most one; inserted numbers like 1¹ and 5ga are allowed).
4. **Hyphenation.** Line-end hyphens are rare in the unified texts (43 in total). Polish typography repeats the hyphen of a compound on the next line ("społeczno-/-gospodarczy"); an unrepeated compound ("rewalidacyjno-/wychowawczych") is recognised by the corpus vocabulary or, failing that, by an adjectival head in -o followed by a known word.
5. **References that skip a level or inherit one.** "art. 38 pkt 1" in an article that later gained a second section means art. 38 ust. 1 pkt 1; resolution fills in the missing first sub-unit. In "art. 12 ust. 1 pkt 1–12 i ust. 2", "ust. 2" belongs to art. 12 – without level inheritance it would silently resolve to ust. 2 of the current article, which is worse than not resolving.
6. **The annex is not provisions.** The withdrawal form template at the end of the Consumer Rights Act has literal square brackets ("[w tym miejscu przedsiębiorca powinien wpisać…]"), so it is split off before wording markers are stripped and stored as a single `annex` record.

## Known limitations

- Reference series assume an act name after the last chain applies to the whole series ("art. 33, art. 34 ust. 2 i art. 35 ustawy X"), which is the drafting convention but not guaranteed.
- "tej ustawy" is treated as outside the corpus; it usually points to an act named earlier in the sentence.
- Chunking for retrieval is not part of the parser; it will be built on top of the tree, with granularity decided by the evals.
