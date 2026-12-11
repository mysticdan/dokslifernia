# Dokslifernia implementation plan

## Status
Experimental implementation with a verified local workflow and a 1,000-image reviewed external benchmark. See [implementation status](docs/implementation-status.md) and [benchmark results](docs/benchmarks.md) for remaining acceptance gates.

## Milestones
- [x] Phase 0: compile workspace and validate image decoder, C2PA SDK compatibility and resource use.
- [x] Phase 1: SHA-256, versioned pHash, EXIF allowlist, fixture tests, orientation handling.
- [ ] Phase 2: authorized CC0/public-domain non-person collection adapter and manifest import; deduplication and source deletion. Verified 1,000 external assets. The 10,000 external asset gate remains open.
- [x] Phase 3: official c2pa Rust SDK; report valid/trusted/invalid/not-present/indeterminate separately; disable remote manifest fetching; test trust policy, binding and signatures.
- [x] Phase 4: Askama templates, local HTMX assets, readable report sections and JSON export. Hosted checks cover three viewport widths, accessible names and keyboard navigation.
- [x] Phase 5: authenticated worker protocol, durable jobs, atomic claims, lease renewal API, generation fencing, bounded retry with jitter, last-contact tracking, transaction-level idempotency and fault tests.
- [x] Phase 6 (verified in local and hosted private tests): admin sessions (Argon2id, secure cookies, CSRF, revocation), fixed RBAC (operator/admin), ownership and resource policies; machine credentials scoped to assigned jobs; audit and rate limits. Workers must not have unrestricted DB credentials in production. Run parser in separate resource-limited process; enforce hard deadlines, egress restrictions, CSP, TLS. No public deployment before these gates.
- [ ] Phase 7: reproducible dataset manifests, search and resource benchmarks, local deployment and hosted CI checks are verified. A 10,000-image external benchmark and deployment-specific edge validation remain open. A public demo requires approval.
- [ ] Phase 8 (optional): private cases, user registration, ABAC sensitivity policies and ReBAC case memberships; negative authorization tests; no global admin read access to private cases.
- [ ] Phase 9 (research): SSCD copy detection, ANN only if measured need, signed reports, independent verification, attestation.

## Correctness pass

Administrative redrive, bounded provenance diagnostics, session-family
revocation, scoped admissions and exact-only handling of low-information
images are covered in the [independent review](docs/implementation-status.md#independent-correctness-review).
The linear search remains within the verified budget. The [anonymous demo
decision](docs/authorization.md#anonymous-demo-decision) preserves authenticated
live investigations.

## Targeted maintainability audit

Legacy perceptual records require explicit classification. The maintenance
workflow reprocesses original authorized files through the existing queue.
Busy processing slots preserve rate budgets, and database readiness has its
own probe. See the [audit findings](docs/implementation-status.md#targeted-maintainability-audit)
and [measurements](docs/benchmarks.md#maintainability-audit). The external
10,000-image gate remains open.

## Distributed failure verification

The [reliability matrix](docs/reliability.md) records process crashes,
storage recovery, lost requests and responses, lease expiry, and
concurrent administrative operations. The [synthetic acceptance mode](docs/benchmarks.md#synthetic-acceptance-mode)
checks fixture recall, observed false matches and latency in hosted CI.
Production multi-host behavior and the external dataset gate remain open.

## Acceptance criteria
Exact-match Recall@1 100% on fixtures; near-duplicate Recall@10 >=90% for resize/recompression and <=1% false matches on held-out negatives. See the benchmarks for measured samples and their limits. Search p95 <=250 ms excluding decode; full query p95 <=3s. No lost acknowledged jobs or stale accepted commits in failure tests. 10,000 authorized nonbiometric images. Measure CPU/RAM/latency and report failures. JS <=50KB compressed, CSS <=20KB compressed. All authorization tests deny by default.

## References
- https://spec.c2pa.org/
- https://opensource.contentauthenticity.org/docs/rust-sdk/
- https://arxiv.org/abs/2202.10261
- https://www.postgresql.org/docs/current/sql-select.html
- https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- https://www.si.edu/openaccess
- https://api.artic.edu/docs/
