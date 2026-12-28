"""Hypothetical questions per chunk (doc2query), stored as frozen data in `data/questions/`.

Each row of `<set>.jsonl` is `{"chunk": id, "hash": ..., "questions": [...]}`. The hash is
taken from the chunk text the questions were generated from: when the chunker or the parsed
text changes, the questions of changed chunks no longer describe them and are dropped (the
chunk then falls back to its text vector) instead of being silently attached.
"""

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from lex_agent.chunk import Chunk

QUESTIONS_DIR = Path("data/questions")
DEFAULT_SET = "claude-sonnet-5-5"


def chunk_hash(chunk: Chunk) -> str:
    return hashlib.sha256(chunk.text.encode("utf-8")).hexdigest()[:16]


@dataclass
class QuestionSet:
    name: str
    questions: dict[str, list[str]]  # chunk id -> questions
    stale: list[str] = field(default_factory=list)  # chunk ids whose text changed

    def missing(self, chunks: list[Chunk]) -> list[str]:
        """Ids of chunks without questions (new, changed or never generated)."""
        return [c.id for c in chunks if not self.questions.get(c.id)]


def load_questions(
    chunks: list[Chunk], name: str = DEFAULT_SET, root: Path = QUESTIONS_DIR
) -> QuestionSet:
    """Questions of the given chunks whose text still matches the generated hash."""
    current = {c.id: chunk_hash(c) for c in chunks}
    questions: dict[str, list[str]] = {}
    stale = []
    with (root / f"{name}.jsonl").open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["chunk"] not in current:
                continue
            if row["hash"] != current[row["chunk"]]:
                stale.append(row["chunk"])
                continue
            questions[row["chunk"]] = row["questions"]
    return QuestionSet(name, questions, stale)
