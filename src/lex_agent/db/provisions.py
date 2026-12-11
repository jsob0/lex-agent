"""Load the parsed provision trees into the `provisions` table."""

import json
from dataclasses import asdict

import psycopg

from lex_agent.parse.model import Provision

_COLUMNS = (
    "id, act, kind, number, label, citation, parent_id, ord, text, closing, status, path, refs"
)


def load_provisions(conn: psycopg.Connection, act: str, provisions: list[Provision]) -> int:
    """Replace all provisions of one act in a single transaction; returns the row count.

    Rows are inserted in document order, so a parent always precedes its children and the
    `parent_id` foreign key holds row by row.
    """
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("DELETE FROM provisions WHERE act = %s", (act,))
        with cur.copy(f"COPY provisions ({_COLUMNS}) FROM STDIN") as copy:
            for p in provisions:
                copy.write_row(
                    (
                        p.id,
                        p.act,
                        p.kind,
                        p.number,
                        p.label,
                        p.citation,
                        p.parent_id,
                        p.order,
                        p.text,
                        p.closing,
                        p.status,
                        json.dumps([asdict(h) for h in p.path], ensure_ascii=False),
                        json.dumps([asdict(r) for r in p.refs], ensure_ascii=False),
                    )
                )
    return len(provisions)
