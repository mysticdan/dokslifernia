# Verification

Set `DATABASE_URL` to a disposable PostgreSQL 16+ instance with a user
that can create and drop temporary test databases. SQLx creates isolated
databases for the integration suite and applies the migrations. Keep the
test user away from production data. The Linux parser tests need seccomp
filter loading and the `close_range` syscall.

```sh
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets -- -D warnings
cargo test --locked --workspace
cargo build --locked --workspace
cargo install --locked cargo-audit --version 0.22.1
cargo audit
```

For narrower checks, run `cargo test --locked -p dokslifernia-core` for core
and parser fixtures, or `cargo test --locked -p dokslifernia-server jobs::tests`
for queue fault injection and expiry. Tests in `auth::tests` and
`cases::tests` use the HTTP router and PostgreSQL to verify policy.
Fault injection changes database state in isolated fixture databases.
Current tests cover stale generations and rollback, with no claim about
multi-host partitions, availability or underlying storage durability.

Run the [process fault harness](reliability.md) for real worker, server
and PostgreSQL failures. It creates its own database containers and
persists the observations as JSON Lines.

## Deployment and browser verification

The hosted workflow runs `scripts/deployment-smoke.sh` against a disposable
PostgreSQL service. It applies migrations, provisions a restricted runtime
role, starts the service and authenticated worker, waits for the fixture
index and exercises both HTTP report formats. For a local replay, use an
empty `dokslifernia_test` database and supply its temporary maintenance
`DATABASE_URL`, its Docker container name as `PG_CONTAINER`, and the
published port as `POSTGRES_PORT` if it differs from 5432. Build the workspace
and benchmark example beforehand. Use a fresh database for each run.

Set `VERIFY_BROWSER=1` to exercise login, an HTMX upload and keyboard
navigation with headless Chrome. `CHROME` selects an installed browser
binary, and the test depends on its normal Linux sandbox. The same workflow
sets `VERIFY_RESOURCE_LIMITS=1` when it provisions and can inspect both
cgroups, and uses `VERIFY_ASSETS=10000` for the capacity fixture.

The HTTP benchmark harness submits 21 measured requests and one HTMX request
using a single account. This fits the per-account limit and leaves capacity
for the browser smoke on the same account. Historical measurements with 48
requests predate the per-account limit.
