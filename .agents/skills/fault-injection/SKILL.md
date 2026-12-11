---
name: fault-injection
description: "Design and run isolated failure tests for worker/server/database crashes, delayed or lost HTTP exchanges, retries, recovery and resource exhaustion."
---

# Fault Injection

Read docs/reliability.md, docs/testing.md and scripts/reliability-smoke.py. Reuse the existing harness before writing new infrastructure.
1. Confirm disposable containers, volumes, loopback endpoints, test credentials, parser sandbox and sufficient resources; never inject faults into production or shared databases. Do not relax isolation to run a test.
2. Specify the invariant, initial state, exact fault boundary (before/after commit or response), expected HTTP/database state, bounded recovery condition and observation method.
3. Prefer deterministic barriers or polling for causal state over arbitrary sleeps. Cover worker death and lease takeover, lost claim/finish reply, stale or revoked completion, source deletion, concurrent admission, retry exhaustion/redrive, coordinator restart and persisted database restart as relevant.
4. Inspect database observations, generations, attempts, payload size and audit counts; HTTP success alone is insufficient. Ensure test teardown only removes its own resources. Preserve scrubbed logs and JSONL; use a new output path.
5. Run cargo build --locked --workspace and cargo build --locked -p dokslifernia-server --example benchmark before the full process harness; invoke python3 scripts/reliability-smoke.py with a fresh results path as documented. For narrow work run targeted SQLx tests instead.

Report schedule, revision, environment, commands, results and recovery intervals with units. Distinguish simulated SQL state, real local process faults, loopback relay faults and actual multi-host behavior. Record blocked scenarios, do not infer HA or storage-loss tolerance.
