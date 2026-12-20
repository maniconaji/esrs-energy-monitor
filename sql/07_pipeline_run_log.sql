-- 07_pipeline_run_log.sql
-- Audit table recording every ETL step execution for lineage and troubleshooting.

CREATE TABLE IF NOT EXISTS staging.pipeline_run_log (
    log_id      BIGSERIAL PRIMARY KEY,
    run_id      UUID NOT NULL,
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    step_name   VARCHAR(64) NOT NULL,
    rows_loaded INTEGER,
    status      VARCHAR(16) NOT NULL
);