# Implementation status

The [release verification](RELEASE_VERIFICATION.md) records the current candidate
and gate outcomes. The sections below describe observations at the named
revisions and in their original environments. The current app includes private
case JSON endpoints. Self-registration, a case UI and automatic report retention
are outside the portfolio MVP. The external acceptance target remains 10,000
authorized non-biometric images.

## Implementation baseline and historical milestones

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
JavaScript files total 16,998 bytes when gzipped separately. Chromium could not initialize its sandbox in the earlier Cloud environment.
The hosted browser check below passed with the sandbox enabled.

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
  that checks controls and document reflow at three viewports. That Cloud environment still failed Chromium sandbox startup during this pass.
- The local workspace passed 17 tests and debug and optimized builds. The
  optimized parser handled the 20-megapixel fixture in 435 ms with
  65,612 KiB peak RSS.
- Hosted RustSec still reports the three unmaintained transitive dependencies.
  A targeted Cargo update dry run resolved zero changes within the supported
  upstream constraints. The lockfile keeps the existing versions.

## Independent correctness review

This pass synchronized with `68b60c8`. It retained the existing PostgreSQL,
worker protocol, pHash, and offline C2PA design. It made these corrections.

| Finding | Correction and evidence |
| --- | --- |
| Failed imports and terminal leases | Import now counts terminal failures separately. The maintenance-only redrive command validates the original file and compares its recorded digest and failed generation under the shared capacity lock. It increments the generation and resets attempts atomically with the audit event. Tests cover capacity, invalid digests, concurrent retries, revoked sources, and exactly one audit event for reaping an exhausted lease. A real worker smoke rejected the old generation with HTTP 409 and completed the redriven job at generation 5, on its first fresh attempt. |
| C2PA summary lost useful evidence | Reports retain the summary and add bounded SDK codes, SDK version, verification time, and an offline policy ID. Tests cover missing, remote-only, signed and tampered inputs, including a signature failure and an asset-binding failure. |
| Shared admission and session races | Global limits remain and per-account, username and socket-peer limits reduce interference. Forwarded headers are ignored. Session-family revocation covers a rotation concurrent with logout and preserves independent sign-ins. Expiry is checked under the account transaction lock. |
| Flat and low-information images | Exact SHA-256 remains eligible. Near matches require a sufficiently populated v2 fingerprint and exclude flagged low-information assets. Tests cover constant images, dense hashes on low-contrast inputs, legacy sparse queries, the cutoff boundary and unauthorized sources. |
| Parser lifetime and syscall checks | Startup verifies permission denials with EPERM. The variadic syscall call uses the declared argument widths, and a cancellation test checks that a timed-out parser is killed and reaped. |

The trusted-worker boundary is intentional. Assignment fencing and the
input digest constrain what a worker can commit, while its derived result
still depends on trusted computation. The existing in-flight authorization
boundary also remains. Revocation applies to future authorization checks,
and a request already admitted can continue within its deadline. A shared
proxy consumes one direct-peer login budget and needs edge throttling to
distinguish clients.

The reviewed public-domain benchmark and the synthetic scale fixture
continue to support the simple Hamming scan. A restricted fixture-only
demo could explain the product without exposing upload or administrative
routes. Live investigation remains account-gated. The outstanding public
deployment and 10,000-image external dataset gates remain open.

Local verification passed formatting, Clippy with warnings denied, 23
tests against PostgreSQL and the isolated parser, and debug and release
workspace builds. A disposable PostgreSQL deployment smoke used a separate
runtime login and verified that it could serve and finish jobs but could
not invoke redrive. The certificate-verified loopback TLS smoke passed for
the API and worker. A fresh 1,000-image NGA reindex preserved the recall
results, with 2.09 ms database-search p95. RustSec reported no known
vulnerabilities and the same three unmaintained transitive dependencies.
The lockfile is unchanged.

Both jobs in [GitHub Actions run 48756231147](https://github.com/mysticdan/dokslifernia/actions/runs/48756231147)
passed on implementation commit `c5f3d71`. The workflow exercised the
redrive permission denial under the restricted runtime login, indexed
10,000 fresh synthetic fixtures under the 8 GiB and four-CPU budget, and
passed the sandboxed Chrome check at 320, 768 and 1440 CSS pixels.

## Targeted maintainability audit

Baseline `16eaa24` was synchronized with `feat/dokslifernia-mvp`.
The audit retained Axum, Askama, HTMX, PostgreSQL and the isolated parser.

| Area | Decision and evidence |
| --- | --- |
| Dependency features | Tokio features now follow individual crate usage. Unused Axum extractors, Tower logging integration and Tower HTTP's unused limit layer were dropped. Axum body limits, timeouts, tracing, SQLx TLS and the offline C2PA SDK remain enabled. Cargo's active Linux workspace normal-dependency graph still contains 353 package-version entries, including the workspace crates. |
| Legacy perceptual evidence | Search requires an explicit boolean classification of usable visual detail and the current algorithm. Missing and malformed flags are exact-only. Maintenance refresh preserves the digest, observation timestamps, capacity lock, job identity, fenced generations and per-job audit. A copied 1,000-item NGA index regained all 100 held-out near hits after refresh. A second run queued zero jobs. |
| Admission and liveness | A busy slot consumes no login or investigation quota. Per-account, submitted-username, direct socket-peer and global limits retain their bounds. A direct-socket budget still applies to all clients behind the same proxy. The new one-second `/ready` probe returns HTTP 503 when the database is unavailable, while `/health` remains independent. |
| Worker timing | Removed the bundled worker's five-second timer around a three-second parser deadline. The server's authenticated renewal API, lease locking, expiry, retries and generation checks remain. The credential-row update records API contact and serializes concurrent claims and revocation for that identity. |
| Allocations and rendering | The investigation path borrows its slot and CSRF value. Login moves a stored password hash into verification. Askama and local HTMX continue to render the bounded report and its JSON export. |
| Transactions and search | Kept atomic claim and completion transactions and the shared capacity lock for import, redrive, refresh and source deletion. Ranking first caps assets at 50 and then expands at most 16 observations per asset. The measured SQL latency supports keeping the linear scan. |

Local formatting, Clippy, 26 tests, debug and release builds, and the
runtime-role deployment smoke passed. The smoke denied both collection
maintenance commands to the runtime login. The RustSec scan found no
known vulnerabilities and reported the existing unmaintained transitive
dependencies `basic-toml` (Askama), `chrono` and `proc-macro-error` (C2PA).
Replacing the rendering or provenance SDK to remove these warnings would
change core functionality. The 10,000-image external-data gate and
environment-specific deployment validation remain open.

The initial hosted smoke failed because its refresh permission check
passed the wrong CLI arguments. Commit `c52ef33` corrected the invocation,
and both jobs in [hosted run 48761484948](https://github.com/mysticdan/dokslifernia/actions/runs/48761484948)
passed. The run checked readiness and maintenance-role denials, indexed
10,000 synthetic assets under the 8 GiB and four-CPU budget, and completed
the sandboxed browser checks at 320, 768 and 1440 CSS pixels. Separate
local Cargo checks verified each crate with its own feature selection.

## Distributed failure verification

All 15 local process scenarios passed, including a durable PostgreSQL
restart, lost claim and completion replies, generation expiry, concurrent
maintenance at both queue limits, and logical restore to a second
PostgreSQL instance. The delayed completion at 21.04 seconds received
HTTP 409 and a second worker recovered the job. The tests relied on the
existing worker deadlines and SQL transaction boundaries. The matrix
records fault and recovery timings and the boundary of same-host
verification. [Reliability matrix](reliability.md)

Local verification passed formatting, strict Clippy, all 26 workspace
tests, the workspace and benchmark builds, and the benchmark verifier's
boundary and rejection tests. The 100-asset local deployment smoke passed
all gates with 100/100 exact and near hits and zero hits from 100 negative
queries. Search p95 was 4.58 ms and HTTP p95 was 36.37 ms. The synthetic
thresholds now run as assertions in hosted CI. The external 10,000-image
and production multi-host gates remain open.
