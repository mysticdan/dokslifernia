---
name: distributed-correctness
description: "Review worker protocol, PostgreSQL transactions, queue semantics, leases, fencing, retries, recovery and concurrent administrative operations."
---

# Distributed Correctness

Read docs/distributed.md and docs/reliability.md, then inspect crates/server/src/jobs.rs, collection.rs, crates/worker/src/main.rs, migrations and deploy/runtime-grants.sql as relevant. Derive invariants from actual code and schema; resolve inconsistencies explicitly.

## Review boundaries
- Acknowledgment: durable job and payload commit before success; no acknowledgment on rollback or blocked capacity. Identify the PostgreSQL durability assumptions.
- Claim: atomically assign one authorized job, serialize claims by identity, recover a lost claim reply without a second assignment. Inspect lock ordering and transaction isolation, not just SKIP LOCKED.
- Lease: database clock, owner, credential status, generation, deadline and expected digest; stale results and revoked actors cannot mutate a newer assignment. Distinguish initial lease from renewal cap.
- Finish: index, observation, audit and job state commit atomically. A replay of accepted completion acknowledges without repeating writes; a foreign or stale generation cannot commit.
- Recovery: bounded attempts and backoff, terminal state, redrive generation and original digest, admission under concurrent import/refresh/redrive/delete, source deletion without resurrection.
- Trust: worker output is trusted computation, not proven by credential or input digest. No exactly-once execution, multi-primary or HA claims from a single PostgreSQL primary.

Construct an invariant table with operation, precondition, linearization/commit point, failure schedule, observable state and test coverage. For ambiguous lock schedules use two transaction/session actors and explicit barriers. Test jobs and collection modules with disposable PostgreSQL. Use fault-injection for real process or transport failures. Report safety separately from liveness and environmental assumptions.
