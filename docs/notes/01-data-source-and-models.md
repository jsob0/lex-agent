# Data source and local model smoke test

Date: 2026-12-11

## Data source: which text from the ELI API

| Variant | What it is | Verdict |
| --- | --- | --- |
| `text.html` of the base act (e.g. `DU/1974/141`) | The **original** text (the 1974 Labour Code, still with "załogi pracownicze") | Rejected |
| Announcement with the consolidated text (e.g. `DU/2026/1245`), type `T` | Official consolidated text (*tekst jednolity*), **PDF only**; includes the announcement preamble and transitional provisions; misses amendments after the announcement date | Rejected |
| Base act, type `U` (`…Lj.pdf`) | ISAP **unified** text (*tekst ujednolicony*): current, "prepared on the basis of" the latest consolidated text + later amendments | **Chosen** |

All three acts have a type `U` text. The unified text is not an official source, so the README and the disclaimer must say so.

Fetched snapshot:

| Act | ELI | Pages | Prepared on the basis of |
| --- | --- | --- | --- |
| Labour Code (Kodeks pracy) | DU/1974/141 | 178 | t.j. Dz. U. 2026 poz. 1245 |
| Civil Code (Kodeks cywilny) | DU/1964/93 | 243 | t.j. Dz. U. 2026 poz. 795 |
| Consumer Rights Act (ustawa o prawach konsumenta) | DU/2014/827 | 48 | t.j. Dz. U. 2026 poz. 1244, 1353 |

## PDF extraction – findings

- The PDFs are Word exports with a good text layer. Spans are classified by font and size (details in `src/lex_agent/ingest/pdf_text.py`).
- **Superscript numbering is written explicitly in brackets**: `Art. 22[1c]` = art. 22¹ᶜ. No need to infer it from glyph positions.
- Footnote markers (`14)`) are superscripts without brackets, and footnote bodies use the `TimesNewRomanPS*` font. Both are dropped.
- Repeal annotations are 10 pt like footnotes, but in a different font: "(zawierający art. 397–404 – uchylony)". Kept.
- Margin notes (10 pt bold) describe **amendments that take effect in the future**: "Dodany art. 7ac wejdzie w życie z dn. 27.09.2027 r.". Saved to `margin_notes.txt`.
- Numbering is continuous; every gap is a repealed provision or a range ("Art. 266–280.", "Art. 44–50. (pominięte)").

## Pitfalls for the structure parser

1. **Versioning inside the Consumer Rights Act text**: `[old wording]` and `<new wording>` for amendments taking effect on 27.09.2027 (e.g. `<Art. 7ac. …`, `Art. 8. <1.> …`). The parser must pick the wording in force today and not confuse it with `[1c]` in numbering.
2. A point number is sometimes on its own line (`1)` with the text on the next line) – a side effect of Word tabs.
3. Words hyphenated at line ends ("okreś-/lony") need to be joined.
4. Article ranges and "(uchylony)" / "(pominięty)" annotations – either skip them or index them as short records, so that `get_article("kp", "20")` returns "repealed" rather than "not found".

## Model smoke test (`make smoke`)

Hardware: Ryzen AI 7 PRO 350, iGPU (Ollama: "100% GPU"), 27 GB RAM.

**`bge-m3` embeddings**: 531 articles (Labour Code + Consumer Rights Act, whole articles, naive split) in 40 s. On 6 colloquial questions **recall@5 = 4/6**. Misses:
- "Ile dni urlopu wypoczynkowego mi przysługuje?" (how many days of annual leave) → art. 154 at rank 8 (above it: art. 167², 167³ – other leave provisions),
- "Szef nie płaci za nadgodziny" (my boss doesn't pay overtime) → art. 151¹ at rank 6 (above it: 151⁴, 151⁵, 151²).

Takeaway: Polish semantics work, but neighbouring provisions from the same chapter compete with each other. Hybrid search (BM25 with Polish lemmatization) and a reranker should help here.

**LLMs** (context = the expected article, 4 questions):

| Model | tok/s | Notes |
| --- | --- | --- |
| `qwen3.5:4b` | 14–19 | Keeps answers short, but **invents provision designations** ("art. 36 § 1 ust. 1", a non-existent "art. 36 § 5" about positions handling property), inflection errors ("Twój wynagrodzenie") |
| Bielik 4.5B v3 Q8 | 8–12 | Better Polish, ignores the length limit (markdown, advice like "report it to the labour inspectorate"), cites "art. 1511" instead of 151¹, and attributed art. 27 of the Consumer Rights Act to the **Civil Code** |

Takeaways for the RAG pipeline and the agent:
- Both Bielik errors come from the context format: no act name in the chunk and the `151[1]` notation, which the model flattens. **Every chunk in the context needs a header with the act name and the canonical designation** (e.g. "Kodeks pracy, art. 151¹ § 1").
- A post-answer citation validator is needed: every cited provision must exist in the database and (ideally) in the retrieved context. This is also the "citation correctness" eval metric.
- Ollama's default context is 4096 tokens. RAG with several articles needs `num_ctx`.
- No winner yet. The eval harness, not 4 questions, will decide the model.
