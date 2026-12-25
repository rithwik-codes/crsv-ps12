CREATE TABLE lessons (
    id            SERIAL PRIMARY KEY,
    topic_tags    TEXT[]  NOT NULL CHECK (cardinality(topic_tags) > 0),
    rule_text     TEXT    NOT NULL,
    rule_from     TEXT    NOT NULL,
    rule_to       TEXT    NOT NULL,
    example       JSONB   NOT NULL,
    source        JSONB   NOT NULL,
    status        TEXT    NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending','approved','rejected','retired')),
    reject_reason TEXT,
    times_used    INT     NOT NULL DEFAULT 0 CHECK (times_used >= 0),
    times_helped  INT     NOT NULL DEFAULT 0
                  CHECK (times_helped BETWEEN 0 AND times_used),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    origin        TEXT NOT NULL DEFAULT 'manual' CHECK (origin IN ('manual','offline','live')),
    verified_at   TIMESTAMPTZ,
    retired_at    TIMESTAMPTZ
);

CREATE INDEX lessons_tags_idx ON lessons USING GIN (topic_tags);

-- Agent B must only ever read from this view
CREATE VIEW approved_lessons AS
SELECT *, (times_helped + 1.0) / (times_used + 2.0) AS confidence
FROM lessons
WHERE status = 'approved';
