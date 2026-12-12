CREATE TABLE sources (
 id uuid PRIMARY KEY, label text NOT NULL, source_url text NOT NULL,
 license text NOT NULL CHECK (license IN ('CC0','Public Domain')),
 authorized boolean NOT NULL DEFAULT false
);
CREATE TABLE assets (
 sha256 text PRIMARY KEY CHECK (length(sha256)=64),
 fingerprint bigint NOT NULL, algorithm text NOT NULL, evidence jsonb NOT NULL
);
CREATE TABLE observations (
 source_id uuid REFERENCES sources(id), sha256 text REFERENCES assets(sha256),
 first_observed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(source_id,sha256)
);
CREATE TABLE jobs (
 id uuid PRIMARY KEY, source_id uuid NOT NULL REFERENCES sources(id),
 payload bytea NOT NULL CHECK (octet_length(payload)<=10485760),
 state text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','leased','completed','failed')),
 generation bigint NOT NULL DEFAULT 0, attempts integer NOT NULL DEFAULT 0,
 worker_id uuid, lease_until timestamptz, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX jobs_claim ON jobs(state,created_at);
CREATE TABLE audit_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 actor text NOT NULL, action text NOT NULL, resource_id text, occurred_at timestamptz DEFAULT clock_timestamp()
);
