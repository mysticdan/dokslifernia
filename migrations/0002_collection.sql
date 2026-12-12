ALTER TABLE sources ADD COLUMN rights_url text;
ALTER TABLE sources ADD COLUMN review_reference text;
ALTER TABLE sources ADD COLUMN publication_claim text;
ALTER TABLE jobs ADD COLUMN expected_sha256 text CHECK (expected_sha256 ~ '^[0-9a-f]{64}$');
CREATE UNIQUE INDEX jobs_source_digest ON jobs(source_id, expected_sha256);
CREATE INDEX observations_asset ON observations(sha256, source_id);
