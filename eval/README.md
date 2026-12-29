# Eval set

`dataset.jsonl` — 139 questions about Polish law with the provisions that answer them. It measures retrieval (is the right provision found?) and the answer step (is it cited?).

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

Counts: 103 in scope (kp 51, kc 36, upk 16 — roughly by how often people ask) and 36 out of scope (24 dev, 12 test): tax, social security, family, criminal and administrative law, two non-legal questions, and near misses that share vocabulary with the acts (amount of the minimum wage, collective redundancies, a cancelled package holiday); 38 fact, 57 rule, 8 definition.

## Multi-provision questions

`multi.jsonl` — 19 questions (13 dev, 6 test; kp 11, kc 6, upk 2) in the same format, whose answer needs **every** expected provision ("how much compensation, and by when do I sue?"). They are kept apart from `dataset.jsonl`, where any expected provision is a hit, so its results stay comparable over time. Drafted with an LLM from the text of the provisions; the wording was reviewed by hand and kept.

## Legal-term queries

`legal.jsonl` — the same 139 questions (`l001` = `q001`, same expected provisions and splits) rewritten in legal terms ("bezpodstawne wzbogacenie, obowiązek zwrotu korzyści"), the way LLM clients of the MCP server tend to search. It tests retrieval only. Written by an LLM that knows the statutes, so it flatters search by statute text and is close to a worst case for search by generated questions. A polite rewrite without legal terms behaved like the everyday set and is not kept.

## How it was made

1. Questions and expected provisions were drafted with an LLM while reading the statutes, then every expected id was checked against the parsed text.
2. Questions q001–q108 were rewritten by hand into colloquial Polish ("dyscyplinarka", "L4", "zakupy z neta", typos and all). The formal first draft scored noticeably higher (dev MRR ~0.05 better), so the colloquial set is the main one: real users do not write like statutes.
3. Split: within each act every third question is `test`, the rest `dev` (69 / 33 in scope, before q139).
4. Out-of-scope questions q109–q138 were added later, drafted with an LLM in the same colloquial style; the wording was reviewed by hand and kept; that no act answers them was judged by the LLM, with a keyword search for the near misses.
5. q139 was added on `dev` from a miss seen while using the MCP server. It was picked because search fails on it, so it lowers the scores a little; reports dated up to 2026-12-29 do not include it.

Known limits: one annotator; most questions have a single expected provision even where the law spreads the answer over several (e.g. limitation periods in kc art. 117–125), which understates some results; the set is small — on `test` one question is 3 percentage points.

## Rules

- Decisions (chunking, prompts, models, fusion weights) are made on `dev`. `test` is only for confirming a decision: `--test` adds it to the report.
- Nothing derived from these questions may go into prompts, glossaries or generated training data (that would leak the answers into the system).
- `make test` checks that every expected id is in force and present in some chunk.

## Commands

- `make eval` — retrieval on `dev`: recall@1/5/10, MRR, context size, by type and act, out-of-scope score separation, list of misses. Seconds.
- `make eval-guard` — the scope guard on `dev`: false refusals and out-of-scope refusals. About a minute (the model is called only for uncertain scores).
- `make eval-multi` — plain RAG (top 5, top 10) against the agent on the `dev` part of `multi.jsonl`. Minutes.
- `make eval-answers` — the answer model on `dev` (top 5 chunks as context): citation correctness, validity, refusals. Minutes (one local LLM call per question).
- `uv run lex-agent eval [--set everyday|legal] [--search text|questions|mixed|rrf] [--name <name>] [--test]` — the same for the legal-term set, another search mode or report name (default: `questions`).

Reports go to `results/<kind>-<name>.md` (committed, the history of measurements); per-question JSON next to them is not committed.
