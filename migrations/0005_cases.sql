CREATE TABLE cases (
    id uuid PRIMARY KEY,
    owner_id uuid NOT NULL REFERENCES accounts(id),
    title text NOT NULL CHECK (octet_length(title) BETWEEN 1 AND 200),
    notes text NOT NULL DEFAULT '' CHECK (octet_length(notes) <= 8192),
    sensitivity smallint NOT NULL CHECK (sensitivity IN (0,1)),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE case_members (
    case_id uuid NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    account_id uuid NOT NULL REFERENCES accounts(id),
    relationship text NOT NULL CHECK (relationship IN ('viewer','editor')),
    PRIMARY KEY(case_id,account_id)
);
CREATE INDEX case_members_account ON case_members(account_id,case_id);
