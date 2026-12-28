import json
from dataclasses import replace
from pathlib import Path

from lex_agent.chunk import chunk_act
from lex_agent.doc2query import DEFAULT_SET, QUESTIONS_DIR, chunk_hash, load_questions
from lex_agent.parse import read_jsonl

ROOT = Path(__file__).parent.parent
PARSED = ROOT / "data" / "parsed"


def _chunks():
    return chunk_act(read_jsonl(PARSED / "upk.jsonl"), "split", 1500)


def test_questions_attach_by_hash_and_drop_when_text_changed(tmp_path):
    chunks = _chunks()[:3]
    rows = [
        {"chunk": c.id, "hash": chunk_hash(c), "questions": [f"q{i}"]} for i, c in enumerate(chunks)
    ]
    rows.append({"chunk": "kp/art-1", "hash": "x", "questions": ["other act"]})
    (tmp_path / "s.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

    changed = [chunks[0], replace(chunks[1], body=chunks[1].body + " zmiana"), chunks[2]]
    qs = load_questions(changed, "s", tmp_path)
    assert qs.questions == {chunks[0].id: ["q0"], chunks[2].id: ["q2"]}
    assert qs.stale == [chunks[1].id]
    assert qs.missing(changed) == [chunks[1].id]


def test_committed_set_covers_the_current_chunks():
    """Regenerate or refresh data/questions/ when this fails after a chunker/parser change."""
    for act in ("kp", "kc", "upk"):
        chunks = chunk_act(read_jsonl(PARSED / f"{act}.jsonl"), "split", 1500)
        qs = load_questions(chunks, DEFAULT_SET, ROOT / QUESTIONS_DIR)
        assert qs.missing(chunks) == [], act
