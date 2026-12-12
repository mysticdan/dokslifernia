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
python3 scripts/check-cargo-yanks.py Cargo.lock /tmp/crates-io-yanks.json
```

The repository's cargo-audit configuration leaves registry verification to
the sparse-index check. RustSec advisories and maintenance warnings remain
enabled. The registry check reports any yanked versions and fails if it
cannot verify every locked crates.io version and checksum.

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

## Security regressions

Build the workspace and benchmark example, then run the Linux check from
the repository root. Use the chosen build directory for all three binaries.
Python 3.9 or later, readable child procfs status and limits, and OpenSSL
are required.

```sh
python3 scripts/security-regression.py target/debug
```

The check generates PNG and JPEG fixtures with the benchmark example. It
checks the parser's syscall denial self-test, added seccomp filter,
no-new-privileges state, inherited file descriptor closure and five hard
and soft limits. A fixed-seed sample checks bounded decode or clean rejection
with digest binding for successful results. The worker check uses a fresh
disposable CA and loopback server to check trust, origin identity and redirect
handling. Temporary images, keys and certificates are removed on exit.

To smoke-test release binaries through the same deployment assertions, build
both the workspace and the example with `--release` and use a fresh database.

```sh
cargo build --release --locked --workspace
cargo build --release --locked -p dokslifernia-server --example benchmark
VERIFY_BIN_DIR=target/release VERIFY_ASSETS=100 VERIFY_RESULTS_DIR=/tmp/dokslifernia-release-smoke \
  bash scripts/deployment-smoke.sh
```

## Packaged release candidate

[Release candidate](../.github/workflows/release-candidate.yml) runs on
pushes to `feat/dokslifernia-mvp` whose tip commit message contains
`[release-candidate]`. It also accepts a manual run on that ref when the
workflow is available on the default branch. Ordinary pushes still run
`Verify`. Candidate runs build the locked optimized binaries and
benchmark, run the existing security and
reliability checks, and download the package on a separate Ubuntu 24.04
runner for checksum, provenance, runtime grants, browser and 10,000-image
synthetic acceptance. Use the Rust and RustSec jobs from
[Verify](../.github/workflows/verify.yml) at the same head SHA for the
remaining gates. No workflow publishes a GitHub release.

Use the [candidate install guide](../deploy/CANDIDATE_INSTALL.md) for
verification and installation. The benchmark executable is a separate
smoke tool in the Actions artifact, attested alongside the archive. For a
fixture-only local replay, verify the benchmark with the same `gh attestation
verify` arguments as the archive, using `benchmark` as the subject. Then
set `VERIFY_BIN_DIR` to the extracted `bin/`, `VERIFY_BENCHMARK` to the
downloaded executable and `VERIFY_GRANTS_FILE` to the extracted
`deploy/runtime-grants.sql`; keep the other deployment smoke prerequisites.
The script captures the synthetic import and query manifest hashes in
`dataset.sha256`. Inspect exact-SHA job outcomes and the audit, build and
install evidence artifacts even when a gate fails.
