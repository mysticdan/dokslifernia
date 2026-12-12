# Distributed reliability verification

The checked-in harness runs 17 scenarios. See [release verification](RELEASE_VERIFICATION.md)
for current results, including parser parent-death and uncommitted completion.
The 15-scenario matrix below records an earlier run.

## Invariants

| Boundary | Condition the tests enforce |
| --- | --- |
| Submission acknowledgment | After the import CLI reports success, a PostgreSQL crash and restart on the same volume preserve the job identifier, state and payload size. Importing the same digest is idempotent, and a worker can finish it. |
| Ownership and fencing | A different credential cannot complete a leased assignment. A completion arriving after expiration cannot change the result. A generation that predates redrive remains fenced even when the current assignment uses the original worker identity. |
| Completion replay | A response dropped after the completion transaction commits can be retried with the same identity and generation. The database still has one observation, one claim and one completion audit event. |
| Unfinished completion | A disposable PostgreSQL trigger blocks the completion audit insert within the transaction. Killing the coordinator there leaves the lease and index unchanged. A retry under the same lease commits one observation and one completion event. |
| Parser lifetime | The harness pauses the worker's parser after its seccomp filter is visible in `/proc`. Killing the worker makes the parser pidfd readable before lease recovery on a new worker. |
| Exhaustion and redrive | Three expired claims produce a terminal failure with an empty payload and an exhaustion event. Redrive uses the original bytes and recorded digest, keeps the job ID, increments the generation and preserves its audit history. |
| Admission | Concurrent import, refresh and redrive compete for the slot freed by source deletion. The queue holds at most 256 active jobs and 128 MiB of active payload. At the byte limit an import waits for capacity before it can acknowledge submission. |
| Deletion | Deleting the source removes its jobs and observations and the unshared asset. A delayed result from a formerly authorized generation receives HTTP 409 and cannot recreate them. |

## Reproduce locally

Build on x86-64 Linux with the normal parser sandbox, procfs, pidfd support
and a working Docker daemon. The harness uses the pinned PostgreSQL image
from the development Compose configuration. It creates disposable
containers and named volumes, publishes random loopback-only database
ports, and provisions separate runtime and worker credentials.
Each worker uses the real production binary and parser. Per-worker
loopback relays control when a request is forwarded or when a reply is
withheld. The script removes its processes, containers and volumes on
exit. Use a new path for each results file.

```sh
cargo build --locked --workspace
cargo build --locked -p dokslifernia-server --example benchmark
python3 scripts/reliability-smoke.py /tmp/dokslifernia-reliability.jsonl
```

Each JSON line records a scenario outcome and elapsed seconds. Fault,
link restoration and recovery timestamps are relative to the start of
that scenario. Job snapshots include attempts, generation, observation
count, claim and completion audit counts, state and payload bytes.
Related HTTP status codes and requeue history are recorded where tested.
GitHub Actions archives the JSON Lines file with the benchmark results.

## Historical local reliability matrix

All 15 scenarios passed on the Cloud executor on 2026-12-11 with the
coordinator and worker from baseline `b59d5c6`. The harness ran for about
four minutes. Times below are from that run. The recovery interval starts
at the injected fault, or at the start of the scenario for contention.
Job counts are shown as attempts / generation / observations.

| Fault or exercise | Fault at (s) | Recovery interval (s) | Final outcome and invariant |
| --- | ---: | ---: | --- |
| Worker SIGKILL and lease takeover | 0.43 | 22.50 | Completed 2 / 2 / 1. Foreign and stale results each received HTTP 409. |
| Coordinator SIGKILL while completion was held | 0.18 | 1.17 | Completed 1 / 1 / 1 after coordinator restart, with the original lease. |
| PostgreSQL SIGKILL and restart on the same volume | 0.21 | 2.65 | Readiness returned HTTP 503 during the outage. The previously acknowledged job survived and completed 1 / 1 / 1. |
| Worker, coordinator and database killed together | 0.19 | 21.47 | Persisted lease recovered and completed 2 / 2 / 1. |
| Claim reply lost after commit | 0.13 | 9.12 | Both upstream claims returned HTTP 200 with the same job and generation. Completed 1 / 1 / 1 with one claim audit event. |
| Completion reply lost after commit | 0.15 | 8.12 | Both upstream finishes returned HTTP 204. Completed 1 / 1 / 1 with one completion audit event. |
| Delayed claim, dropped finish and late retry | 0.18 | 22.50 | The retry reached the coordinator about 21.04 seconds after the claim and received HTTP 409. A replacement completed 2 / 2 / 1. |
| Temporary worker link partition | 0.14 | 5.40 | The relay dropped the link until 4.57 seconds into the scenario. The same worker completed 1 / 1 / 1 after reconnection. |
| Credential revoked during assignment | 0.13 | 21.68 | The revoked credential received HTTP 401. An independent identity completed 2 / 2 / 1. |
| Exhausted leases and administrative redrive | 0.37 | 102.45 | The row reached failed 3 / 3 / 0 at 102.42 seconds into the scenario. Redrive preserved the audit sequence and finished 1 / 5 / 1. The old generation received HTTP 409 even with the current owner credential. |
| Concurrent workers | — | 0.83 | Two independent identities claimed different jobs before either finished. Each of six jobs completed 1 / 1 / 1. |
| Graceful worker and coordinator shutdown | 0.67 | 1.46 | The worker drained its active job and exited cleanly. The next job remained pending through coordinator restart. Both completed 1 / 1 / 1. |
| Logical backup restored to a fresh instance | 0.37 | 12.39 | The 33,248-byte backup preserved 18 existing observations, audit history and the pending submission. The restored job completed 1 / 1 / 1. |
| Concurrent import, refresh, redrive and source deletion | 2.29 | 1.26 | Only one contender filled the freed slot at 256 active jobs. After releasing capacity, the three admissions completed 1 / 1 / 1, 1 / 3 / 1 and 1 / 5 / 1. Delayed completion for the deleted source received HTTP 409 and left zero observations and no asset. |
| Queue at exactly 128 MiB | 1.65 | 1.61 | Submission stayed unacknowledged with 13 active jobs totaling 134,217,728 bytes. After space was freed it entered pending 0 / 0 / 0. |

In the expiry test the relay held the first successful claim response
for seven seconds, withheld the first finish request and delayed the
worker's retry another six seconds. The second worker succeeded within
the three-claim budget. In the exhaustion test the first harness wait of
100 seconds ended before the sole worker returned to polling. A 125-second
test bound captured the terminal transition after the third lease. The
worker can receive the same active lease between failed finish pairs,
so transport failures can delay polling beyond the lease deadline.

## Scope of the tests

The deployment uses real processes on one Linux host. Relay faults act on
separate worker HTTP links at the application layer. The original Cloud
run rejected `unshare -Urn true` because `/proc/self/uid_map` was read-only, so
worker network namespaces and packet-level partitions were untested.
The restore uses a second PostgreSQL container and a fresh volume on the
same host. A logical backup restores a point-in-time view and can include
records deleted after the backup. The tests do not cover disk loss,
power failure, replication or failover, cross-host TLS partitions, or
production restore and cutover procedures. The
[security audit](SECURITY_AUDIT.md) records the later parser-lifetime and
unfinished-completion results.

The lease and timeout settings are unchanged. Recovery depends on a
healthy poller and a remaining attempt. Expiry alone does not write the
terminal state. A poller must return to the claim API to reap the job.
