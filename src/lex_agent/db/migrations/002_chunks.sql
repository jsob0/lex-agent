-- Retrieval chunks (src/lex_agent/chunk) with their embeddings; rebuilt by `lex-agent index`.
--
-- article_id cascades: reloading an act's provisions deletes its chunks, so a stale index
-- cannot point at provisions that no longer exist (index_meta then reports the act as
-- incomplete until `lex-agent index` runs again).
-- No vector index on purpose: ~2k rows scan exactly in about a millisecond, and exact
-- results stay comparable with offline experiments. Add HNSW when the corpus grows.
CREATE TABLE chunks (
    id            text PRIMARY KEY,
    act           text NOT NULL,
    article_id    text NOT NULL REFERENCES provisions (id) ON DELETE CASCADE,
    provision_ids text[] NOT NULL,
    ord           integer NOT NULL,  -- document order within the act
    label         text NOT NULL,
    citation      text NOT NULL,
    header        text NOT NULL,
    body          text NOT NULL,
    embedding     vector(1024) NOT NULL  -- bge-m3; another model needs a new migration
);

CREATE INDEX chunks_act_ord ON chunks (act, ord);

-- How each act's chunks were built, so search can refuse an index that does not match the
-- current settings (a different embedding model makes every similarity meaningless).
CREATE TABLE index_meta (
    act         text PRIMARY KEY,
    embed_model text NOT NULL,
    strategy    text NOT NULL,
    max_chars   integer NOT NULL,
    chunks      integer NOT NULL,
    built_at    timestamptz NOT NULL DEFAULT now()
);
