# ADR 0001. PostgreSQL authority and isolated parsing

**Status** Accepted for the experimental architecture.

Use one PostgreSQL primary and one API server. Durable claims, generation
fencing, audit and index writes are transactionally coordinated with the same
database. A separate queue would introduce a second durable state and
reconciliation. PostgreSQL Hamming distance is simple to check, while the
linear near-match scan may become the bottleneck at larger index sizes.
Evaluate it before adding a vector index.

Use an authenticated worker API. This avoids grants to untrusted worker
hosts and centralizes lease ownership. The resulting trade-off is that the
API also carries indexing payloads and remains a throughput boundary.

Run native media and C2PA parsing as a supervised one-shot Linux subprocess.
A process boundary provides effective completion deadlines and permits a
syscall allowlist. An in-process blocking task can outlive request
cancellation and shares the application's filesystem, network and memory.
The subprocess adds startup cost and a Linux dependency. Verify the latency
impact in the end-to-end benchmark.
