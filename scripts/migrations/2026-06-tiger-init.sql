-- PRism Idempotent Schema Migration
-- Single Postgres-compatible data spine: Memory Lane, Time Lane, Rollups Lane, Truth Lane

-- Extensions
CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS vectorscale CASCADE;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================================
-- 1. MEMORY LANE (code_chunks & repo_file_index)
-- ============================================================================
CREATE TABLE IF NOT EXISTS code_chunks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    repo            TEXT NOT NULL,
    path            TEXT NOT NULL,
    chunk_index     INTEGER NOT NULL,
    language        TEXT,
    symbol_name     TEXT,
    content         TEXT NOT NULL,
    content_tsv     TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    embedding       VECTOR(768) NOT NULL,
    metadata        JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_code_chunks_repo_path_idx
    ON code_chunks (repo, path, chunk_index);

CREATE INDEX IF NOT EXISTS idx_code_chunks_fts
    ON code_chunks USING GIN (content_tsv);

CREATE INDEX IF NOT EXISTS idx_code_chunks_embedding_diskann
    ON code_chunks USING diskann (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS repo_file_index (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    repo            TEXT NOT NULL,
    path            TEXT NOT NULL,
    file_hash       TEXT NOT NULL,
    last_indexed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (repo, path)
);

-- ============================================================================
-- 2. TIME LANE (agent_events hypertable)
-- ============================================================================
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

SELECT create_hypertable(
    'agent_events',
    by_range('ts', INTERVAL '1 day'),
    if_not_exists => TRUE
);

CREATE INDEX IF NOT EXISTS idx_agent_events_review_ts
    ON agent_events (review_id, ts DESC);

CREATE INDEX IF NOT EXISTS idx_agent_events_agent_ts
    ON agent_events (agent, ts DESC);

-- ============================================================================
-- 3. ROLLUPS LANE (Continuous Aggregates)
-- ============================================================================
CREATE MATERIALIZED VIEW IF NOT EXISTS agent_health_1m
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 minute', ts) AS bucket,
    agent,
    COUNT(*) FILTER (WHERE event_type = 'llm.call') AS llm_calls,
    COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
    COALESCE(percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms), 0.0) AS p95_ms,
    CASE
        WHEN COUNT(*) = 0 THEN 0.0
        ELSE COUNT(*) FILTER (WHERE outcome IN ('error', 'rejected', 'timeout'))::DOUBLE PRECISION / COUNT(*)::DOUBLE PRECISION
    END AS rejection_rate
FROM agent_events
GROUP BY bucket, agent
WITH NO DATA;

SELECT add_continuous_aggregate_policy(
    'agent_health_1m',
    start_offset => INTERVAL '1 hour',
    end_offset => INTERVAL '1 minute',
    schedule_interval => INTERVAL '1 minute',
    if_not_exists => TRUE
);

CREATE MATERIALIZED VIEW IF NOT EXISTS pr_cost_hourly
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 hour', ts) AS bucket,
    review_id,
    COALESCE(SUM(cost_usd), 0.0) AS total_cost_usd,
    COUNT(DISTINCT agent) AS agents_used,
    COALESCE(MAX(confidence), 0.0) AS max_confidence
FROM agent_events
GROUP BY bucket, review_id
WITH NO DATA;

SELECT add_continuous_aggregate_policy(
    'pr_cost_hourly',
    start_offset => INTERVAL '6 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '15 minutes',
    if_not_exists => TRUE
);

-- ============================================================================
-- 4. TRUTH LANE (Relational Tables)
-- ============================================================================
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

CREATE INDEX IF NOT EXISTS idx_finding_records_review_id
    ON finding_records (review_id);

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
