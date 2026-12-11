-- Provision tree from data/parsed/*.jsonl (format: src/lex_agent/parse/AGENTS.md).
CREATE TABLE provisions (
    id        text PRIMARY KEY,
    act       text NOT NULL,
    kind      text NOT NULL,
    number    text NOT NULL,
    label     text NOT NULL,
    citation  text NOT NULL,
    parent_id text REFERENCES provisions (id),
    ord       integer NOT NULL,
    text      text NOT NULL,
    closing   text NOT NULL,
    status    text NOT NULL,
    path      jsonb NOT NULL,
    refs      jsonb NOT NULL
);

CREATE INDEX provisions_act_ord ON provisions (act, ord);
CREATE INDEX provisions_parent ON provisions (parent_id);
