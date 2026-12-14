---
name: distributed-correctness
description: "Review PostgreSQL queue and worker invariants: transactions, leases, retries, recovery and concurrent administration."
---

# Distributed Correctness

Read docs/distributed.md and docs/reliability.md; inspect relevant jobs, collection, worker, migrations and runtime grants. Derive invariants from code/schema; report inconsistencies.

- Acknowledgment: durable job/payload commit before success; no acknowledgment on rollback or blocked capacity. State durability assumptions.
- Claim: atomic authorized assignment, identity serialization, lost reply recovery without extra assignment; verify lock ordering/isolation.
- Lease: DB clock, owner, credential, generation, deadline, expected digest; distinguish renewal cap from initial lease. Stale or revoked assignments cannot mutate newer state.
- Completion: index, observation, audit and job state atomic; accepted replay acknowledges without duplicate writes; stale/foreign generations cannot mutate.
- Recovery: bounded attempts/backoff, terminal state, redrive generation/digest, concurrent import/refresh/redrive/delete, no source resurrection.
- Trust: worker computation remains trusted; credentials and input digest are not correctness proof. No exactly-once, HA or multi-primary claims.

Use existing local PostgreSQL jobs/collection tests, explicit barriers where concurrency requires them, and fault-injection only for authorized disposable process/transport tests.

REPORT invariant, precondition, commit point, expected/observed state, coverage, safety vs liveness and assumptions.
