# Dokslifernia implementation plan

## Status
Experimental portfolio MVP candidate with 1,000 reviewed external index images. See [release verification](docs/RELEASE_VERIFICATION.md) for current evidence, gate status and deployment boundaries. Historical milestones and measurements are in [implementation status](docs/implementation-status.md) and [benchmarks](docs/benchmarks.md).

## Next iteration: production readiness

The proposed post-MVP execution sequence, research basis, task-specific acceptance criteria and release gates are in [Production readiness execution plan](docs/PRODUCTION_READINESS_PLAN.md). Existing MVP milestones and evidence below remain unchanged; the new plan does not certify production readiness.

## Milestones
- [x] Phase 0: compile workspace and validate image decoder, C2PA SDK compatibility and resource use.
- [x] Phase 1: SHA-256, versioned pHash, EXIF allowlist, fixture tests, orientation handling.
- [ ] Phase 2: offline adapter and manifest import, deduplication and source deletion are implemented. The 1,000-image reviewed external index is available. Acceptance requires 10,000 authorized non-biometric external images.
- [x] Phase 3: official c2pa Rust SDK; report valid/trusted/invalid/not-present/indeterminate separately; disable remote manifest fetching; test trust policy, binding and signatures.
- [x] Phase 4: Askama templates, local HTMX assets, readable report sections and JSON export. Hosted checks cover three viewport widths, accessible names and keyboard navigation.
- [x] Phase 5: authenticated worker protocol, durable jobs, atomic claims, lease renewal API, generation fencing, bounded retry with jitter, last-contact tracking, transaction-level idempotency and fault tests.
- [x] Phase 6 implementation: provisioned human sessions, fixed operator/admin roles, ownership and resource policies, scoped machine credentials, audit, rate limits, a resource-limited parser and CSP. Workers use the internal API. Remote TLS, proxy policies and operational restore require validation in the intended environment.
- [ ] Phase 7 acceptance: manifests, benchmark tooling and deployment checks are implemented. The 10,000 synthetic fixture gate, external dataset gate and deployment gates have separate evidence in the release record. Public deployment requires approval.
- [x] Phase 8 MVP case API: private notes, clearance and case membership, with deny-by-default tests including unrelated admins.
- [ ] Phase 8 follow-up (optional): self-registration and a case UI are outside the release scope.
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

- Exact-match Recall@1 is 100% on fixtures.
- Near-duplicate Recall@10 is at least 90% for resize and recompression. The observed false-match fraction is at most 1% on held-out negatives. See [benchmarks](docs/benchmarks.md) for sample sizes and limits on population inference.
- Search p95 is at most 250 ms excluding decode. Full-query p95 is at most three seconds.
- Failure tests preserve acknowledged jobs and reject stale commits.
- The external corpus contains 10,000 authorized non-biometric images.
- Report CPU, memory, latency and test failures. Compressed JavaScript is at most 50 KB and compressed CSS is at most 20 KB.
- All authorization tests deny by default.

## References
- https://spec.c2pa.org/
- https://opensource.contentauthenticity.org/docs/rust-sdk/
- https://arxiv.org/abs/2202.10261
- https://www.postgresql.org/docs/current/sql-select.html
- https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- https://www.si.edu/openaccess
- https://api.artic.edu/docs/

## Developer tooling (independent workstream)

[Repository-native agent harness](docs/agent-harness.md) defines AT0–AT4, a separate developer-tooling workstream aligned with existing skills and checks. It does not change product milestones, acceptance gates, release readiness or authorization. AT0 is design and routing metadata; implementation and controlled evaluations remain pending.
