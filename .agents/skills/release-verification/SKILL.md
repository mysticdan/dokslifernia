---
name: release-verification
description: "Verify release gates and exact-revision build, test, audit, benchmark and Git publication evidence."
---

# Release Verification

Read AGENTS.md, PLAN.md, testing, implementation-status, benchmarks and .github/workflows/verify.yml. Pin release scope and revision; distinguish experimental MVP from deployment.

- Inspect status/diff; preserve user changes. No secrets/data/build artifacts. Follow authorized fast-forward Git workflow.
- For actual release run fresh cargo fmt --all -- --check; cargo clippy --locked --workspace --all-targets -- -D warnings; cargo test --locked --workspace with disposable PostgreSQL; cargo build --locked --workspace. Record toolchain, environment, exit codes/scope. For non-release handoff run applicable checks only; never mark skipped gates PASS.
- Inspect lockfile and documented cargo-audit results; distinguish vulnerabilities, unmaintained warnings and unavailable checks. No unreviewed tools or lockfile changes just to pass.
- Run applicable reliability, deployment/browser, resource and benchmark gates. Check hosted CI by exact SHA; prior runs are historical. Never disable isolation or substitute synthetic data for external acceptance.
- Compare PLAN.md exact/near recall, false matches, latency, approved corpus, durability, authorization and frontend budgets. Preserve open gates. Review public boundary, worker trust, offline C2PA and privacy limits.

REPORT PASS/FAIL/BLOCKED/NOT RUN per gate, commands/artifacts, revision, environment and risks. Mandatory failed/unverified gates block readiness claims. Verify remote ref/PR when publishing. No release or public exposure without separate authorization.
