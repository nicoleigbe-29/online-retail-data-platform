-- Track the last successful load time for each source table

CREATE TABLE IF NOT EXISTS etl.watermarks (
    table_name TEXT PRIMARY KEY,
    last_loaded_at TIMESTAMPTZ
);

-- Record each ETL pipeline run

CREATE TABLE IF NOT EXISTS etl.run_log (
    run_id UUID PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL,
    message TEXT
);