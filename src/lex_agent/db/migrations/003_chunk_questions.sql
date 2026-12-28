-- Hypothetical questions (doc2query): a few layperson questions per chunk, each with its own
-- vector, so a colloquial query can match a question instead of the statutory text.
-- Used for ranking only; the answering model never sees them.
CREATE TABLE chunk_questions (
    chunk_id  text NOT NULL REFERENCES chunks (id) ON DELETE CASCADE,
    ord       integer NOT NULL,
    question  text NOT NULL,
    embedding vector(1024) NOT NULL,  -- same model as chunks.embedding
    PRIMARY KEY (chunk_id, ord)
);

-- Which question set an act was indexed with; existing rows get '' and 0, so search reports
-- them as stale until `lex-agent index` runs again.
ALTER TABLE index_meta
    ADD COLUMN question_set text NOT NULL DEFAULT '',
    ADD COLUMN questions integer NOT NULL DEFAULT 0;
