# chunk

Splits the parsed provision trees into retrieval chunks: the unit that gets one embedding and that search returns.

## Structure
- `__init__.py` — `Chunk`, `chunk_act(provisions, strategy, max_chars)`; strategies `article` and `split` (default, threshold 1500 characters of body).
- `report.py` — size table per act and strategy, printed by `lex-agent chunk`.

## Contracts
- Only in-force units are chunked; a repealed/omitted unit drops its whole subtree. The annex (Consumer Rights Act withdrawal form) is skipped.
- `article`: exactly one chunk per in-force article. `split`: articles up to `max_chars` stay whole; longer ones are split along the tree (§/ust. → points → letters), consecutive siblings packed greedily up to the threshold.
- In a split list the parent's lead-in ("… obejmuje:") is repeated in every chunk; the closing ("– chyba że …") goes to the last one, but its length is reserved in every chunk's budget.
- `id`: the article id for a whole article, else the id of the chunk's first unit (`<article>#0` when that is an unnumbered § 1). Stable for the same data, strategy and threshold.
- `provision_ids`: every unit whose text is in the chunk, including ancestors repeated as context — the set used to check that a cited provision was in the model's context.
- `text` = `header` (citation with the act name in the genitive, chapter path) + `body` (display notation, as `render()`).

## Conventions and pitfalls
- A single unit longer than the budget (a leaf, or a lead-in plus closing) stays whole, so a chunk can exceed `max_chars`; the report counts them.
- The threshold applies to `body`; the embedded `text` is longer by the header.
- Chunk ids change when the threshold or strategy changes: store the strategy with the index.
