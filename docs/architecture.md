# Architecture

```mermaid
flowchart LR
  Browser -->|HTML and JSON, session plus CSRF| Server[Axum server]
  Server -->|SQLx| DB[(PostgreSQL)]
  Worker -->|scoped bearer credential| Server
  Server -->|bounded stdin and stdout| QueryParser[Linux parser]
  Worker -->|bounded stdin and stdout| WorkerParser[Linux parser]
  Curator -->|reviewed manifest, separate DB login| DB
```

The server owns the database API and renders Askama reports with local HTMX.
It authenticates and authorizes each request. Private query bytes are passed
to the sandboxed parser, then released. The server searches the authorized
collection using a SHA-256 exact match and Hamming distance over compatible,
orientation-normalized pHash values. Results are ranked by asset and capped
before source observations are added. PostgreSQL 16 handles the initial index
without a separate vector database. C2PA status and EXIF claims have separate
meanings from visual similarity.

Workers receive the queued bytes over the internal interface and produce
evidence in a separate parser process. The server owns persistence, leases and
fencing. A source identifier represents a reviewed source record and can have
multiple observations. No public remote fetching or internet crawler is built
into the engine.

| Table | Responsibility |
| --- | --- |
| `sources` | Reviewed origin, rights claim and optional source publication claim |
| `assets` | Exact digest, versioned fingerprint and derived evidence |
| `observations` | Unique source and asset association with first observation timestamp |
| `jobs` | Durable pending bytes, ownership, generation, retry and terminal state |
| `workers` | Hashed machine credentials, expiration, revocation and last API contact |
| `accounts`, `sessions` | Password hashes, role, clearance and server-side credentials |
| `cases`, `case_members` | Owner, sensitivity, private notes and viewer/editor relationships |
| `audit_events` | Actor, action and timestamp with optional resource identifiers |

Refer to the numbered SQL migrations for constraints and indexes and to
[distributed guarantees](distributed.md), [authorization](authorization.md)
and the [threat model](threat-model.md) for failure and security semantics.

Near matching requires the current fingerprint algorithm, at least 16 set
bits, and an explicit boolean `low_information=false` on the query and
the indexed candidate. A low-information image, including an image with a
normalized luminance span of at most eight levels, uses exact SHA-256 search.
Legacy evidence with a missing or malformed classification remains
exact-only until the original bytes are [reprocessed](datasets.md).

The current PostgreSQL Hamming scan remains appropriate for the measured
10,000-image fixture. Production profiling at a larger index must show
a search bottleneck before adding an index or new storage engine.
