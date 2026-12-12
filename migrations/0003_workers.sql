CREATE TABLE workers (
    id uuid PRIMARY KEY,
    token_hash text NOT NULL UNIQUE CHECK (token_hash ~ '^[0-9a-f]{64}$'),
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    last_seen_at timestamptz
);

ALTER TABLE jobs ADD COLUMN retry_at timestamptz NOT NULL DEFAULT clock_timestamp();
ALTER TABLE jobs ADD COLUMN claimed_at timestamptz;
ALTER TABLE jobs ADD COLUMN finished_generation bigint;
CREATE INDEX jobs_active_worker ON jobs(worker_id) WHERE state='leased';
CREATE INDEX jobs_ready ON jobs(retry_at, created_at, id) WHERE state IN ('pending','leased');
