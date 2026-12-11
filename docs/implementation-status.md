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

Workspace debug and optimized builds passed on Rust 1.96.0. The parser
resource measurement verified a 20-megapixel PNG in the optimized build. Phase 1
passes formatting, Clippy and the workspace suite. Generated JPEG/PNG
fixtures cover rotation, exact hashing, resize and malformed inputs. Exact
search still covers previous fingerprint versions. Near matches require
v2 fingerprints, so older entries must be reprocessed before near search.
External-dataset accuracy remains open.

Phase 2 has a bounded offline collection importer, durable per-entry
submission, source deletion and unshared-asset cleanup. A PostgreSQL 16
integration test verifies concurrent duplicate submission and shared-asset
deletion. The follow-up below records the verified 1,000-asset run. The external 10,000-asset dataset remains open.

Phase 3 integrates the official C2PA SDK with its HTTP and remote-manifest
features disabled. Generated signed fixtures distinguish no claim, an
untrusted valid claim, a trusted claim under an explicit test allowlist,
a modified signature, modified content, and a remote-only claim. Offline verification does not
retrieve live revocation status. Deployment must supply an approved trust
bundle before relying on a trusted result.

Phase 4 includes server-rendered Askama reports, progressive local HTMX,
JSON API and report export, and an HTML-escaping test. Search results group
source observations per asset. CSS measures 751 bytes gzipped and the two
JavaScript files total 16,998 bytes when gzipped separately. Cloud Chromium could not initialize its sandbox locally. The hosted browser
check below passed with the sandbox enabled.

Phase 5 replaces worker database access with the authenticated internal
protocol. PostgreSQL integration tests cover competing claims, renewal,
forced lease expiry and reclaims, ownership and generation fencing, digest
mismatch, duplicate completion, transaction rollback, retries and revocation.
The tests simulate failures against real PostgreSQL through the Axum router.
A separate process-kill test verified real worker recovery. Multi-host partition and PostgreSQL HA behavior remain unverified.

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
case UI and report retention are outside this implementation. Deployment-specific TLS and public exposure remain unverified.

Phase 7 includes a pinned Compose database, a separate SQL runtime role,
CI configuration and reproducible synthetic benchmarks at 1,000 and
10,000 assets. The Compose smoke test started the pinned PostgreSQL image
and applied all five migrations. The final serving role completed indexing and served authenticated
HTML and JSON. The local TLS test verified the certificate for both an HTTP
client harness and a worker. No public deployment has occurred. Hosted CI evidence follows.

The PostgreSQL-only SQLx feature configuration and dependency update cleared
the RustSec vulnerability findings in the lockfile. The audit still reports
unmaintained transitive packages `basic-toml` (RUSTSEC-2026-0374), `chrono`
(RUSTSEC-2026-0543), and `proc-macro-error` (RUSTSEC-2024-0370). The online yank check returned
HTTP 403. A separate check of all 439 resolved registry versions against
Cargo’s cached sparse-index records found zero yanked versions and matched
every locked checksum.

Phase 2 includes an offline adapter for staged Art Institute of Chicago
responses. Synthetic adapter tests verified digest generation and rejection
when an artwork lacks public-domain eligibility. The live API returned
HTTP 403 with a Cloudflare challenge, so the external collection acceptance
dataset remains incomplete. The synthetic corpus verifies scale and the
fixture targets only. The resource and browser results from hosted CI follow. The research phase
remains separate.

## MVP follow-up

- Hosted Verify run [48704042954](https://github.com/mysticdan/dokslifernia/actions/runs/48704042954) passed Rust and RustSec checks on the synchronized baseline.
- An NGA Open Access pilot indexed 100 reviewed public-domain images and
  tested 27 held-out works. Both recall targets passed in this pilot.
  A follow-up indexed 1,000 reviewed public-domain images. The prior
  cutoff returned five false matches across 95 negatives. The revised
  cutoff retained 100/100 exact and 100/100 near recall and returned no
  false matches across 96 new negatives. External validation at 10,000
  assets and a broader negative sample remain open.
- The parent checks that the isolated parser's SHA-256 matches the original
  query bytes. Mutating requests require a single configured Origin value.
- Cloud Docker reported no cgroup driver. A container requested at 8 GiB
  still observed the outer 32 GiB limit. The user systemd scope could
  not start because the session bus was unavailable. Hosted CI now checks
  enforced app and database cgroup limits before its deployment smoke.
- The deployment workflow includes a sandboxed headless browser smoke
  that checks controls and document reflow at three viewports. The local
  Chromium sandbox failure still prevents that check in Cloud.
- The local workspace passed 17 tests and debug and optimized builds. The
  optimized parser handled the 20-megapixel fixture in 435 ms with
  65,612 KiB peak RSS.
- Hosted RustSec still reports the three unmaintained transitive dependencies.
  A targeted Cargo update dry run resolved zero changes within the supported
  upstream constraints. The lockfile keeps the existing versions.
