"""The eval set (`eval/dataset.jsonl`): loading and validation against the chunked corpus."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

QuestionType = Literal["fact", "rule", "definition", "out_of_scope"]
TYPES = ("fact", "rule", "definition", "out_of_scope")
SPLITS = ("dev", "test")


@dataclass(frozen=True)
class Question:
    """One eval question.

    `expected` lists provision ids that answer it; a retrieved chunk is a hit when it
    contains any of them. Out-of-scope questions have no expected provisions.
    """

    id: str
    question: str
    expected: tuple[str, ...]
    type: QuestionType
    act: str  # act of the expected provisions, "none" when out of scope
    split: Literal["dev", "test"]

    @property
    def in_scope(self) -> bool:
        return self.type != "out_of_scope"


def load_dataset(path: Path) -> list[Question]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    return [Question(**{**row, "expected": tuple(row["expected"])}) for row in rows]


def validate(questions: list[Question], indexed_ids: set[str]) -> list[str]:
    """Problems with the dataset (empty = valid).

    `indexed_ids` are the provision ids present in some chunk, so an expected id that is
    unknown, repealed or otherwise never retrievable is reported.
    """
    problems = []
    seen: set[str] = set()
    for q in questions:
        if q.id in seen:
            problems.append(f"{q.id}: duplicate id")
        seen.add(q.id)
        if q.type not in TYPES:
            problems.append(f"{q.id}: unknown type {q.type!r}")
        if q.split not in SPLITS:
            problems.append(f"{q.id}: unknown split {q.split!r}")
        if q.in_scope and not q.expected:
            problems.append(f"{q.id}: in scope but no expected provisions")
        if not q.in_scope and q.expected:
            problems.append(f"{q.id}: out of scope but has expected provisions")
        problems += [
            f"{q.id}: {pid} is not in any chunk" for pid in q.expected if pid not in indexed_ids
        ]
    return problems
