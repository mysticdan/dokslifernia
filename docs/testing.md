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
