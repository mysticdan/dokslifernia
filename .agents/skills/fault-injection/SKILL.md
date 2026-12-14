---
name: fault-injection
description: "Run controlled local reliability tests for process failure, lost exchanges, retries, recovery and resource limits."
---

# Fault Injection

Read docs/reliability.md, docs/testing.md and scripts/reliability-smoke.py. Reuse the harness.

1. Confirm disposable local resources, test credentials, loopback and parser sandbox. Never test shared or production systems or weaken isolation.
2. Define invariant, initial state, documented fault scenario, expected HTTP/DB state, recovery bound and observation method. Use existing deterministic barriers/polling instead of arbitrary sleeps.
3. Select relevant documented cases: worker death/lease takeover, lost claim/finish reply, stale or revoked completion, deletion, concurrent admission, exhausted attempts/redrive, coordinator or persisted DB restart.
4. Verify observations, generations, attempts, payload and audit counts; HTTP success alone is insufficient. Retain scrubbed logs/JSONL in fresh paths. Teardown only owned resources.
5. For full process harness build cargo build --locked --workspace and cargo build --locked -p dokslifernia-server --example benchmark; run documented python3 scripts/reliability-smoke.py. For narrow work use targeted SQLx tests.

REPORT scenario, revision, environment, commands, results, recovery intervals and blockers. Distinguish simulated SQL, real local faults, loopback relay and actual multi-host evidence. No unsupported HA/storage-loss claims.
