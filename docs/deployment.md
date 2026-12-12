# Local development and deployment

Requirements are Linux x86-64 (kernel 5.9 or newer with seccomp and
`close_range`), a C build toolchain for the SDK's OpenSSL dependency,
PostgreSQL 16 or later, and the pinned Rust toolchain. Use up to four jobs
for builds on four-thread development hardware.

For a disposable local development database, generate a random hex password
and start the pinned PostgreSQL image. Keep the credentials in your shell.

```sh
export DOKSLIFERNIA_DEV_DB_PASSWORD="$(openssl rand -hex 24)"
docker compose -f deploy/compose.dev.yaml up -d --wait
export DATABASE_URL="postgresql://postgres:${DOKSLIFERNIA_DEV_DB_PASSWORD}@127.0.0.1:55432/dokslifernia"
cargo build --locked --workspace
target/debug/dokslifernia-server migrate
```

For a separate runtime login, create a PostgreSQL role with no superuser,
replication, database creation, role creation or inherited grants. Use
`psql -v app_role=ROLE -f deploy/runtime-grants.sql` as the schema owner
after migrations. Use the runtime URL for serving, and reserve the owner
URL for migrations, collection maintenance and bootstrap. Do not grant the
worker a PostgreSQL role. Reapply the grants script to existing runtime
roles to narrow worker updates to last-seen and revocation timestamps.
Keep PostgreSQL on loopback or on the server's
private network. Use a verified TLS database connection for remote access.

Create the first human account from the maintenance shell by piping a
password from a secret manager or interactive prompt. The CLI consumes one
line on stdin. Select `operator` or `admin`, and clearance `0` or `1`.

```sh
read -rs DOKSLIFERNIA_FIRST_PASSWORD
printf '%s\n' "$DOKSLIFERNIA_FIRST_PASSWORD" |
  target/debug/dokslifernia-server create-account analyst operator 0
unset DOKSLIFERNIA_FIRST_PASSWORD
target/debug/dokslifernia-server create-worker
```

Store the emitted worker token securely. Run `target/debug/dokslifernia-server`
with the runtime database URL. In a separate worker shell with no
`DATABASE_URL`, provide `DOKSLIFERNIA_WORKER_TOKEN` from secure storage and
set `DOKSLIFERNIA_INTERNAL_URL=http://127.0.0.1:3000`. Run
`target/debug/dokslifernia-worker`. The browser origin is
`http://127.0.0.1:3000` for development. Use the numeric loopback address
consistently so the origin and session cookie match.

The three production binaries come from
`cargo build --release --locked --workspace`. Install them together so
the server and worker can locate the parser, or set an absolute
`DOKSLIFERNIA_PARSER`. Give each process a dedicated unprivileged service
account. Supply an approved PEM bundle via `DOKSLIFERNIA_TRUST_ANCHORS` on
both the server and the workers if you want to validate trust. Keep the
bundle versioned, review its policy separately and use the same trust
anchors across instances.

For remote use, place an HTTPS reverse proxy on the same host as the
loopback server. Set `DOKSLIFERNIA_ORIGIN=https://your-authorized-host`,
and set the worker URL to a TLS endpoint with a trusted certificate.
For a private internal CA, provision its certificate bundle to workers with
`DOKSLIFERNIA_WORKER_CA`. Hostname and certificate verification stay enabled.
Forward requests only to the loopback listener, restrict
`/internal/v1/*` to authorized worker networks at the edge, cap upload size
at the application limit of 10 MiB plus multipart overhead, and enforce
connection and per-client limits. Remove request bodies, cookies,
authorization and CSRF headers from logs. Keep service, worker, and
database credentials separate. The TLS edge, disaster recovery and public
deployment require environment-specific validation.

The application uses the socket peer for login limits. All clients reaching
it through one proxy connection address share the 18-attempts-per-minute peer
budget. The edge must use its verified client address for its own limits.
Investigation clients must send multipart data within the five-second
application deadline after authorization. Validate upload buffering and
deadlines with the intended private ingress before relying on them.

Back up PostgreSQL and test restores with a new database before relying on
them. Treat backups as sensitive and apply a retention policy. Stop the worker
before the server when possible so its active assignment can finish. After
restart verify `/health`, `/ready`, an authenticated investigation and worker
progress. `/health` checks process liveness without a database query.
`/ready` checks a pooled PostgreSQL round trip within one second and returns
HTTP 503 if it fails. Apply migrations before startup and use the authenticated
smoke test to check the application schema and parser path.

## Diagnose queue and request failures

Use `/ready` to distinguish PostgreSQL reachability from process liveness.
With a maintenance database login, check pending age, leases eligible for
reclaim and terminal failures without selecting payloads or worker identities.

```sql
BEGIN READ ONLY;
SET LOCAL statement_timeout = '3s';
SELECT count(*) FILTER (WHERE state = 'pending') AS pending,
       statement_timestamp() - min(created_at)
         FILTER (WHERE state = 'pending') AS oldest_pending_age,
       count(*) FILTER (WHERE state = 'leased') AS leased,
       count(*) FILTER (WHERE state = 'leased' AND retry_at <= statement_timestamp()
                         AND lease_until <= statement_timestamp()) AS expired_retry_due,
       count(*) FILTER (WHERE state = 'failed') AS failed
FROM jobs;
COMMIT;
```

If `/ready` succeeds while pending age rises, check that a provisioned worker
is polling and inspect its structured claim and completion warnings. HTTP 429
signals admission backpressure. `408 upload timed out` distinguishes a body
deadline from the outer request deadline. A parser resource or process failure
returns 503 without logging query contents. A maintenance audit query can count
`job.lease_exhausted` events over the incident window. The serving role
can append events only. Database owners retain the ability to alter records.

## Session and audit retention

Successful sign-in already removes up to 64 rows whose absolute lifetime has
ended. Rotation shares the original eight-hour expiration across a family.
Idle and revoked sessions stop authorizing requests, and their rows can stay
until absolute expiry. For a persistent private deployment with a backlog,
use a maintenance database login in a quiet window. Run one small transaction
at a time and review the row count before repeating. Session cleanup preserves
live families and leaves the independent `audit_events` history available.

```sql
BEGIN;
SET LOCAL lock_timeout = '1s';
SET LOCAL statement_timeout = '5s';
WITH expired AS (
    SELECT token_hash
    FROM sessions
    WHERE expires_at <= statement_timestamp()
    ORDER BY expires_at
    LIMIT 64
    FOR UPDATE SKIP LOCKED
)
DELETE FROM sessions
USING expired
WHERE sessions.token_hash = expired.token_hash;
COMMIT;
```

Dispose of fixture databases and their audit history after the local demo.
For a persistent private deployment, document an audit retention window
before use. Ninety days is an initial operating default. Extend it for
incident response, legal holds or applicable obligations. Restrict access to
audit rows and backups to designated maintenance personnel. Before
maintenance pruning, confirm the cutoff and record the time range and counts
through the deployment's change log. Keep events needed for incident or
administrative history and account for backup lifetimes separately. The
runtime role can append events. Audit review and pruning require a separate
maintenance role.
