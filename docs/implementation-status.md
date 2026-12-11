# Implementation checklist

Baseline for the audit is `1c98383` on `feat/dokslifernia-mvp`. The previous
project name survives in Git history. The tracked files at this revision use Dokslifernia.

| Roadmap | Implementation and verification gate |
| --- | --- |
| 0 | Pin Rust and Cargo dependencies, compile all targets, exercise supported image formats, validate the official C2PA SDK and measure resource use. |
| 1 | Verify exact SHA-256, versioned orientation-normalized pHash, EXIF allowlist, invalid inputs and fixture invariants. |
| 2 | Import a local manifest of authorized non-person images, verify digests, deduplicate assets, remove source observations, and validate 1,000 and 10,000-asset licensed datasets. |
| 3 | Verify embedded C2PA claims locally. Test trust, signature and content binding separately from absence or unsupported input. |
| 4 | Render an Askama interface with local assets, readable sections and JSON export. Check accessibility basics, responsive layout and compressed asset budgets. |
| 5 | Move worker operations behind a scoped API. Test atomic claims, renewal, retry, fencing, acknowledged state, backpressure and worker recovery using PostgreSQL. |
| 6 | Enforce human sessions and resource authorization, audit, rate limits, parser isolation, CSP and TLS. Exercise deny-by-default policies and document the deployment boundary. |
| 7 | Reproduce offline datasets, quality and performance experiments, CI and a local deployment. Public deployment requires separate approval. |
| 8 | Implement collaborative case authorization as requested. Registration remains optional in PLAN.md. |
| 9 | Keep SSCD, ANN, report signing and attestation as research until their requirements and evaluation justify them. |

The initial implementation decodes uploads in the server process, grants workers
direct database access, and lacks an authenticated submission interface. Search
filters exact matches by fingerprint version and caps observations before
deduplicating search results. Expired leases can be reclaimed, but the initial
worker lacks renewal, bounded retry scheduling and graceful recovery. C2PA,
authentication and audit recording were absent. No acceptance targets had
recorded measurements.

Workspace compilation and baseline tests passed on Rust 1.96.0. Phase 1
passes formatting, Clippy and the workspace suite. Generated JPEG/PNG
fixtures cover rotation, exact hashing, resize and malformed inputs. Exact
search still covers previous fingerprint versions. Near matches require
v2 fingerprints, so older entries must be reprocessed before near search.
Dataset-level accuracy and resource measurements remain open.

Phase 2 has a bounded offline collection importer, durable per-entry
submission, source deletion and unshared-asset cleanup. A PostgreSQL 16
integration test verifies concurrent duplicate submission and shared-asset
deletion. The external collection adapter and reviewed 1,000 and 10,000
asset datasets remain open.

Phase 3 integrates the official C2PA SDK with its HTTP and remote-manifest
features disabled. Generated signed fixtures distinguish no claim, an
untrusted valid claim, a trusted claim under an explicit test allowlist,
modified content, and a remote-only claim. Offline verification does not
retrieve live revocation status. Deployment must supply an approved trust
bundle before relying on a trusted result.

Phase 4 includes server-rendered Askama reports, progressive local HTMX,
JSON API and report export, and an HTML-escaping test. Search results group
source observations per asset. CSS measures 681 bytes gzipped and the two
JavaScript files total 16,998 bytes when gzipped separately. A browser
viewport and accessibility sweep remains open.

Phase 5 replaces worker database access with the authenticated internal
protocol. PostgreSQL integration tests cover competing claims, renewal,
forced lease expiry and reclaims, ownership and generation fencing, digest
mismatch, duplicate completion, transaction rollback, retries and revocation.
The tests simulate failures against real PostgreSQL through the Axum router.
Multi-host partition and PostgreSQL HA behavior remain unverified.

Phase 6 adds Argon2id, opaque server-side sessions, origin and CSRF checks,
expiration, rotation, revocation, role enforcement, audited security operations
and bounded login and investigation handling. The Linux child enforces
filesystem and network syscall restrictions, CPU/memory limits and a parent
wall deadline. The Cloud kernel reported Landlock unavailable. The implemented
seccomp allowlist denies filesystem open and network syscalls directly. The
sandbox tests verified those restrictions and successfully parsed an embedded
signed claim.

Phase 8 case functionality is available through JSON endpoints. PostgreSQL
tests cover viewer read, editor write, owner-only grants, revocation, clearance
and denial of private case access to an unrelated admin. Self-registration,
case UI and report retention are outside this implementation. TLS edge and
public deployment remain unverified.
