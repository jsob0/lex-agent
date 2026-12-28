# doc2query

Hypothetical layperson questions per retrieval chunk. Search matches a colloquial query against them ("szef nie płaci za nadgodziny") instead of only against the statutory text, closing the vocabulary gap between people and the law.

## Structure
- `__init__.py` — `load_questions(chunks, name)` → `QuestionSet` (questions by chunk id, stale ids, `missing()`); `chunk_hash()`.

## Contracts
- Data: `data/questions/<name>.jsonl`, one row per chunk: `{"chunk": id, "hash": sha256(chunk.text)[:16], "questions": [...]}`. Default set `DEFAULT_SET`; its name is stored in `index_meta.question_set`.
- A row whose hash differs from the current chunk text is stale and ignored; that chunk ranks by its text only. `tests/test_doc2query.py` fails when the committed set no longer covers the current chunks.
- Questions are a ranking aid only: never shown to the answering model or the user as law.

## Conventions and pitfalls
- Generator quality decides the gain (measured: a weak local model barely helps or hurts recall@1); measure every new set with `make eval` before switching `DEFAULT_SET`.
- Nothing derived from eval questions may go into the generation prompt (leakage).
