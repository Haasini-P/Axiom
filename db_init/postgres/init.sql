-- ============================================================
-- AXIOM PostgreSQL Init Script
-- TimescaleDB + pgvector extensions
-- ============================================================

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- ============================================================
-- TimescaleDB: Tag Telemetry Hypertable
-- Stores real-time SCADA/sensor readings
-- ============================================================
CREATE TABLE IF NOT EXISTS tag_telemetry (
    time        TIMESTAMPTZ    NOT NULL,
    tag_id      VARCHAR(50)    NOT NULL,
    val         DOUBLE PRECISION,
    unit        VARCHAR(20)    DEFAULT '',
    status_code INT            DEFAULT 0,
    quality     VARCHAR(10)    DEFAULT 'GOOD'
);

SELECT create_hypertable('tag_telemetry', 'time', if_not_exists => TRUE);

CREATE INDEX idx_telemetry_tag ON tag_telemetry (tag_id, time DESC);

-- ============================================================
-- pgvector: Document Chunk Vectors
-- Stores embeddings for semantic similarity search
-- ============================================================
CREATE TABLE IF NOT EXISTS document_vectors (
    id          SERIAL PRIMARY KEY,
    doc_id      VARCHAR(64)    NOT NULL,
    chunk_index INT            NOT NULL,
    chunk_text  TEXT           NOT NULL,
    embedding   vector(384),
    metadata    JSONB          DEFAULT '{}',
    created_at  TIMESTAMPTZ    DEFAULT NOW()
);

CREATE INDEX idx_docvec_doc_id ON document_vectors (doc_id);
CREATE INDEX idx_docvec_embedding ON document_vectors
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);

-- ============================================================
-- Ingestion Log: Track document processing status
-- ============================================================
CREATE TABLE IF NOT EXISTS ingestion_log (
    id              SERIAL PRIMARY KEY,
    doc_id          VARCHAR(64)    UNIQUE NOT NULL,
    filename        VARCHAR(512)   NOT NULL,
    file_hash       VARCHAR(128)   NOT NULL,
    file_size_bytes BIGINT         DEFAULT 0,
    doc_type        VARCHAR(50)    DEFAULT 'unknown',
    status          VARCHAR(20)    DEFAULT 'pending',  -- pending, processing, completed, failed
    entities_found  INT            DEFAULT 0,
    graph_nodes_created INT        DEFAULT 0,
    error_message   TEXT,
    created_at      TIMESTAMPTZ    DEFAULT NOW(),
    completed_at    TIMESTAMPTZ
);

CREATE INDEX idx_ingestion_status ON ingestion_log (status);
CREATE INDEX idx_ingestion_hash ON ingestion_log (file_hash);

-- ============================================================
-- Contradiction Log: Detected knowledge conflicts
-- ============================================================
CREATE TABLE IF NOT EXISTS contradiction_log (
    id              SERIAL PRIMARY KEY,
    doc_id_a        VARCHAR(64)    NOT NULL,
    doc_id_b        VARCHAR(64)    NOT NULL,
    field_name      VARCHAR(100)   NOT NULL,
    value_a         TEXT,
    value_b         TEXT,
    severity        VARCHAR(20)    DEFAULT 'medium',  -- low, medium, high, critical
    resolved        BOOLEAN        DEFAULT FALSE,
    detected_at     TIMESTAMPTZ    DEFAULT NOW()
);

-- ============================================================
-- Audit Log: Immutable query & decision history
-- ============================================================
CREATE TABLE IF NOT EXISTS audit_log (
    id              SERIAL PRIMARY KEY,
    event_type      VARCHAR(50)    NOT NULL,   -- query, ingestion, debate, override
    user_id         VARCHAR(64),
    query_text      TEXT,
    response_summary TEXT,
    confidence_score DOUBLE PRECISION,
    agent_opinions  JSONB,
    debate_transcript JSONB,
    physics_gate_result JSONB,
    created_at      TIMESTAMPTZ    DEFAULT NOW()
);

CREATE INDEX idx_audit_event ON audit_log (event_type, created_at DESC);
