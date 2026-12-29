# eval

Runs `eval/dataset.jsonl` through retrieval and the answer step and writes Markdown reports. Dataset format and rules: `eval/README.md`.

## Structure
- `dataset.py` — `Question`, `load_dataset()`, `validate()` (expected ids must be present in some chunk).
- `metrics.py` — `first_hit()`, per-question rows (`RetrievalRow`, `GuardRow`, `AnswerRow`) and aggregates: `retrieval_metrics()`, `guard_metrics()`, `answer_metrics()`, `score_separation()`, `by_group()`. Pure.
- `run.py` — `run_retrieval()`, `run_guard()`, `run_answers()`: database + embedding + chat model.
- `multi.py` — questions that need several provisions (`eval/multi.jsonl`): `run_multi()` per system (`rag-5`, `rag-10`, `agent`), `multi_metrics()`.
- `report.py` — Markdown reports and per-question JSON.
- `cli.py` — `eval`, `eval-guard`, `eval-multi` and `eval-answers` commands.

## Contracts
- A hit = a retrieved chunk whose `provision_ids` (with ancestors) contain any expected id; rank is 1-based, `None` when absent from the retrieved list (top 10 for retrieval, top 5 = the context for answers).
- Retrieval metrics count in-scope questions only; out-of-scope ones feed `score_separation()` and, for answers, `refused_out_of_scope`.
- `cited_expected` = a source cited by the model contains an expected provision (citation correctness); `cited_expected_when_retrieved` restricts it to questions whose provision was in the context, isolating the answer step from retrieval.
- Default is the `dev` split; `--test` adds `test`. `--search` picks the search mode; the report name defaults to it.

## Conventions and pitfalls
- The run refuses to start when the index does not match the settings (`require_index()`) or the dataset is invalid.
- `results/*.md` are committed as the measurement history; `results/*.json` are gitignored.
