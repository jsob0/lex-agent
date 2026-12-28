# Eval set

`dataset.jsonl` — 108 questions about Polish law with the provisions that answer them. It measures retrieval (is the right provision found?) and the answer step (is it cited?).

## Format

One JSON object per line:

| field | meaning |
|---|---|
| `id` | `q001`… |
| `question` | the question in Polish, as a layperson would type it |
| `expected` | provision ids that answer it (`kp/art-154/par-1`); a retrieved chunk is a hit when it contains any of them; `[]` when out of scope |
| `type` | `fact` (a number or a date), `rule` (conditions, rights, obligations), `definition`, `out_of_scope` |
| `act` | act of the expected provisions (`kp`, `kc`, `upk`), `none` when out of scope |
| `split` | `dev` or `test` |

Counts: 102 in scope (kp 50, kc 36, upk 16 — roughly by how often people ask) and 6 out of scope (drunk driving, founding a company, inheritance tax, divorce, unemployment benefit, reporting a theft); 38 fact, 56 rule, 8 definition.

## How it was made

1. Questions and expected provisions were drafted with an LLM while reading the statutes, then every expected id was checked against the parsed text.
2. All questions were rewritten by hand into colloquial Polish ("dyscyplinarka", "L4", "zakupy z neta", typos and all). The formal first draft scored noticeably higher (dev MRR ~0.05 better), so the colloquial set is the main one: real users do not write like statutes.
3. Split: within each act every third question is `test`, the rest `dev` (69 / 33 in scope).

Known limits: one annotator; most questions have a single expected provision even where the law spreads the answer over several (e.g. limitation periods in kc art. 117–125), which understates some results; the set is small — on `test` one question is 3 percentage points.

## Rules

- Decisions (chunking, prompts, models, fusion weights) are made on `dev`. `test` is only for confirming a decision: `--test` adds it to the report.
- Nothing derived from these questions may go into prompts, glossaries or generated training data (that would leak the answers into the system).
- `make test` checks that every expected id is in force and present in some chunk.

## Commands

- `make eval` — retrieval on `dev`: recall@1/5/10, MRR, context size, by type and act, out-of-scope score separation, list of misses. Seconds.
- `make eval-answers` — the answer model on `dev` (top 5 chunks as context): citation correctness, validity, refusals. Minutes (one local LLM call per question).
- `uv run lex-agent eval [--search text|questions|rrf] [--name <name>] [--test]` — the same for another search mode or report name (default: `questions`).

Reports go to `results/<kind>-<name>.md` (committed, the history of measurements); per-question JSON next to them is not committed.
