---
name: release-verification
description: "Verify a release candidate against PLAN.md, actual commit, fresh build/test/audit/benchmark evidence and remote Git publication."
---

# Release Verification

Read AGENTS.md, PLAN.md, docs/testing.md, docs/implementation-status.md, docs/benchmarks.md and .github/workflows/verify.yml. Identify exact revision and requested release scope; distinguish experimental MVP from public deployment.

## Gates
- Inspect status and diff; preserve existing changes, no secrets/data/build artifacts; use designated development branch and normal fast-forward publication only when authorized.
- Fresh cargo fmt --all -- --check; cargo clippy --locked --workspace --all-targets -- -D warnings; cargo test --locked --workspace with disposable PostgreSQL; cargo build --locked --workspace. Record toolchain, environment, exit codes and test scope.
- Inspect Cargo.lock and RustSec results using the documented cargo-audit version if available; distinguish vulnerabilities, unmaintained warnings and unavailable online checks. Do not install unreviewed tools or change lockfile just to pass.
- Use documented reliability, deployment/browser, resource and benchmark checks as relevant to release scope. Verify hosted Actions by exact head SHA; old runs are historical. Never disable seccomp/browser isolation or substitute synthetic data for the external dataset gate.
- Compare all PLAN.md gates with measured results: exact/near recall, observed false matches, latency, authorized external collection size, durability, deny-by-default and frontend budgets. Keep open gates open unless newly demonstrated.
- Review public deployment boundary, worker trust, offline C2PA limits and privacy claims. Public exposure or release publishing requires separate authorization.

Report a gate table with PASS/FAIL/BLOCKED/NOT RUN, command or artifact URL, revision, environment and remaining risk. Mandatory unverified or failed gates prevent claiming full release readiness. Verify remote ref/PR and intended commit if publication is requested; never claim a local commit is pushed.
