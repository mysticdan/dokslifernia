CREATE TABLE accounts (
    id uuid PRIMARY KEY,
    username text NOT NULL UNIQUE CHECK (username ~ '^[a-z0-9][a-z0-9_.-]{2,63}$'),
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('operator','admin')),
    clearance smallint NOT NULL DEFAULT 0 CHECK (clearance IN (0,1)),
    disabled_at timestamptz
);

CREATE TABLE sessions (
    token_hash text PRIMARY KEY CHECK (token_hash ~ '^[0-9a-f]{64}$'),
    account_id uuid NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    csrf_token text NOT NULL CHECK (csrf_token ~ '^[0-9a-f]{64}$'),
    expires_at timestamptz NOT NULL,
    idle_until timestamptz NOT NULL,
    revoked_at timestamptz
);

CREATE INDEX sessions_account ON sessions(account_id);
CREATE INDEX sessions_expiry ON sessions(expires_at);
