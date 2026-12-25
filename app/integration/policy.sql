-- Teacher grading rules. Kept apart from algebra lessons: a policy is not a maths identity.
CREATE TABLE IF NOT EXISTS teacher_policies (
    id         SERIAL PRIMARY KEY,
    rule_text  TEXT        NOT NULL,
    status     TEXT        NOT NULL DEFAULT 'approved' CHECK (status IN ('approved','superseded')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_policy ON teacher_policies (status)
    WHERE status = 'approved';
