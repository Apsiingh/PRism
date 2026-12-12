-- PRism Plain-PostgreSQL Compatible Schema Migration
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS agent_events (
    ts              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    review_id       TEXT NOT NULL,
    agent           TEXT NOT NULL,
    span_id         TEXT NOT NULL,
    parent_span     TEXT,
    event_type      TEXT NOT NULL,
    model           TEXT,
    tokens_in       INTEGER NOT NULL DEFAULT 0,
    tokens_out      INTEGER NOT NULL DEFAULT 0,
    cost_usd        DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    latency_ms      DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    outcome         TEXT,
    confidence      DOUBLE PRECISION,
    payload         JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_agent_events_review_ts ON agent_events (review_id, ts DESC);
CREATE INDEX IF NOT EXISTS idx_agent_events_agent_ts ON agent_events (agent, ts DESC);

CREATE TABLE IF NOT EXISTS pr_review_records (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id           TEXT NOT NULL UNIQUE,
    repo                TEXT NOT NULL,
    pr_number           INTEGER NOT NULL,
    head_sha            TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'pending',
    overall_confidence  DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    total_cost_usd      DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    summary             TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS finding_records (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id       TEXT NOT NULL REFERENCES pr_review_records(review_id) ON DELETE CASCADE,
    agent_type      TEXT NOT NULL,
    severity        TEXT NOT NULL,
    category        TEXT NOT NULL,
    summary         TEXT NOT NULL,
    file_path       TEXT NOT NULL,
    line_start      INTEGER NOT NULL,
    line_end        INTEGER NOT NULL,
    suggestion      TEXT NOT NULL DEFAULT '',
    confidence      DOUBLE PRECISION NOT NULL,
    rationale       TEXT NOT NULL DEFAULT '',
    agent_agreement INTEGER NOT NULL DEFAULT 1,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_finding_records_review_id ON finding_records (review_id);

CREATE TABLE IF NOT EXISTS hitl_reviews (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id       TEXT NOT NULL UNIQUE REFERENCES pr_review_records(review_id) ON DELETE CASCADE,
    reason          TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending',
    reviewer        TEXT,
    decision_notes  TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS hitl_feedback (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id       TEXT NOT NULL REFERENCES pr_review_records(review_id) ON DELETE CASCADE,
    finding_id      UUID REFERENCES finding_records(id) ON DELETE SET NULL,
    action          TEXT NOT NULL,
    comment         TEXT,
    reviewer        TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS idempotency_keys (
    delivery_id     TEXT PRIMARY KEY,
    event_type      TEXT NOT NULL,
    received_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
