# Dokslifernia release verification

## Revision and scope

Verification date is 2026-12-11 UTC. The clean remote starting point on
`feat/dokslifernia-mvp` was
`c8bdf906cceac143b292b7dbcaae405d544106c9`. GitHub confirmed the historical
Verify run 48807397154 succeeded on that exact SHA. The verified implementation,
scripts and workflow are from `16e99edb51fc314106488a296a56906a17ac525a`. The release record is a
subsequent documentation commit. See the publication section for the hosted
checks and the exact tree boundary.

The portfolio MVP investigates exact and potential near-duplicate matches in
a deliberately reviewed collection. It reports limited metadata, observations
and offline C2PA results. Factual authenticity remains undetermined. The
demonstration uses a local provisioned account, fixture images, a restricted
PostgreSQL runtime role and one host. Public deployment requires approval.

## Feature and acceptance matrix

| Feature or criterion | Status | Evidence and boundary |
| --- | --- | --- |
| JPEG/PNG, SHA-256, orientation-normalized pHash and allowlisted EXIF | PASS | Rust and parser tests plus generated PNG/JPEG fixtures. Low-information and unclassified records remain exact-only. |
| Reviewed manifest import, deduplication, source removal and legacy refresh | PASS | PostgreSQL tests and real-process maintenance scenarios. The deployed runtime login is denied the maintenance commands. |
| Offline C2PA signature and binding, local trust, bounded diagnostics | PASS | Generated signed, trusted, invalid, missing and remote-only cases. Verification depends on the pinned SDK and any configured trust bundle. Live revocation is outside this mode. |
| HTML/HTMX and JSON investigation, private case JSON API and export | PASS | Authenticated upload, result rendering, accessible names and keyboard navigation. Workspace authorization tests cover clearance, ownership and membership. Case notes persist. Registration and a case UI are outside the candidate. |
| Deny-by-default on exercised authorization boundaries | PASS | Session families and rotation, ambiguous credentials, origin/CSRF, unrelated admin, worker ownership and effective runtime SQL privileges. |
| No lost acknowledged jobs or stale accepted commits in tested failures | PASS | Real PostgreSQL and worker processes on one host. A single primary and remaining attempts bound recovery. |
| Synthetic index count and search quality | PASS | 10,000 generated images. Exact Recall@1 is required at 100/100, near Recall@10 at 90/100 or higher, and observed false matches at 1/100 or lower. |
| Search and authenticated full-query latency | PASS | Search p95 at most 250 ms excluding decode, and HTTP p95 at most 3,000 ms. Includes a separate HTML smoke. |
| Frontend transfer budget | PASS | Gzip with fixed metadata gave CSS 743 B and JavaScript 16,979 B (419 + 16,560). The limits are 20 KB and 50 KB respectively. |
| Application and database CPU/RAM under the documented synthetic workload | PASS | Exact hosted cgroup limits and measurements are listed below. |
| Reviewed external validation at existing scale | PASS | 1,000 public-domain NGA images and 96 separate held-out negatives, independently digest-checked on this pass. |
| 10,000 authorized non-biometric external images | BLOCKED | 1,000 reviewed index images available. No reviewed additional 9,000-item set was available under the existing source and review policy. |
| Multi-host worker faults, edge controls and operational restore | NOT RUN | A private environment with separate hosts and its intended proxy, TLS policy, backups and restore procedures is required. |
| Future research | NOT RUN | Learned fingerprints, approximate indexes, signed reports and independent attestations are outside the feature freeze. |

## Fresh verification

The executor ran Debian 13.7 on Linux x86-64 6.18.64, with a
two-CPU quota and 8 GiB memory limit. Rust and Cargo were pinned to 1.96.0,
with two Cargo build jobs and cached registry data for the locked builds.
Python 3.12.14, Chromium 156.0.8078.79, OpenSSL 3.5.7 and Docker 29.9.2 were used.
The database was PostgreSQL 16.16 from the digest-pinned image in
`deploy/compose.dev.yaml`. The test database used
Read Committed with `fsync` and `synchronous_commit` enabled.
The disposable PostgreSQL command requested 512 MiB and one CPU, and the
container's limit files during the smoke reported those values. Per-container
peak and CPU accounting in this executor could not be established. Toolchain and
environment versions are in `toolchain.log` and `postgres-environment.log`.

Run commands from the repository root. `$E` was
`/workspace/dokslifernia-release-evidence` on the executor. The directory
holds each command log and its exit code in `NAME.log` and `NAME.exit`.
The disposable credentials and fixture CAs are removed at teardown.

| Gate | Status and exit | Command or evidence |
| --- | --- | --- |
| Formatting | PASS (0) | `cargo fmt --all -- --check` (`fmt.log`). |
| Strict Clippy | PASS (0) | `cargo clippy --locked --workspace --all-targets -- -D warnings` (`clippy.log`). |
| Rust workspace tests | PASS (0) | `cargo test --locked --workspace` (`workspace-tests.log`). 28 passing tests include eight core, four Linux parser, one SQL search and 15 server tests. |
| Targeted parser tests | PASS (0) | `cargo test --locked -p dokslifernia-core` (`parser-focused.log`). Twelve passing tests in the focused run. |
| Debug workspace build | PASS (0) | `cargo build --locked --workspace` (`debug-build.log`). |
| Optimized workspace build | PASS (0) | `cargo build --release --locked --workspace` (`release-build.log`). |
| Benchmark example builds | PASS (0 each) | `cargo build --locked -p dokslifernia-server --example benchmark` and `cargo build --release --locked -p dokslifernia-server --example benchmark`. |
| RustSec | PASS (0) | `cargo audit` with cargo-audit 0.22.1 and freshly fetched advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b`. Scanned 442 locked dependencies against 1,641 advisories. Three maintenance warnings and zero known vulnerabilities reported. |
| Benchmark gate logic | PASS (0) | `python3 scripts/test-benchmark-gates.py`. Three verifier tests. |
| Real-process reliability | PASS (0) | `python3 scripts/reliability-smoke.py "$E/reliability.jsonl"`. 17 passing scenarios (319.54 s total scenario time). |
| Debug deployment smoke and grants | PASS (0) | `VERIFY_ASSETS=100 VERIFY_RESULTS_DIR="$E/deployment-debug" VERIFY_BROWSER=1 CHROME=/usr/lib/chromium/chromium bash scripts/deployment-smoke.sh`. Fresh database, actual index, worker and both report formats. |
| Optimized deployment smoke and synthetic acceptance | PASS (0) | `VERIFY_BIN_DIR=target/release VERIFY_ASSETS=10000 VERIFY_RESULTS_DIR="$E/deployment-release" VERIFY_BROWSER=1 CHROME=/usr/lib/chromium/chromium bash scripts/deployment-smoke.sh`. Starts the optimized server, worker and parser and runs the optimized benchmark and Python acceptance verifier. `release-binaries.sha256` fingerprints the binaries. |
| Sandboxed Chromium accessibility and reflow | PASS (0) | The smoke invokes `python3 scripts/browser-smoke.py "$scratch/fixtures/images/0.png"`. Checks login, an HTMX upload, keyboard navigation, accessible names and no horizontal overflow at 320, 768 and 1,440 CSS pixels. |
| Parser and worker boundary regressions | PASS (0 each) | `python3 scripts/security-regression.py target/debug` and the same command with `target/release`. Both decoded 42 cases with the expected digest and rejected 68 cleanly (110 cases per profile, including two unmodified controls). The TLS positive, redirect and two certificate negatives passed. |
| Parser resource sample | PASS (0) | `python3 scripts/parser-resources.py target/release/dokslifernia-parser 5000 4000` (`parser-resource.log`). |
| Exact local application cgroup | BLOCKED (1) | `systemd-run --scope -p MemoryMax=7680M -p CPUQuota=300% true`. No systemd as PID 1. The executor's own limit remained in effect. |
| Local PostgreSQL memory and CPU accounting | BLOCKED | The limit-file assertions returned 0 (`release-db-budget.log`). A network-disabled empty container (`local-cgroup-diagnostic.log`, exit 0) showed the same 7,973,650,432 B memory peak with the executor's limits. Local counters therefore cannot be attributed to the database workload. |
| Exact hosted resource budget | PASS | `.github/workflows/verify.yml` verifies the app scope of 7.5 GiB/three CPUs and PostgreSQL of 512 MiB/one CPU before sampling peaks on the synthetic workload. [Hosted Verify run 48814791100](https://github.com/mysticdan/dokslifernia/actions/runs/48814791100) passed the resource and browser step. |
| Frontend transfer budget | PASS (0) | `gzip -n -c FILE \| wc -c` per file for `static/app.css`, `static/app.js` and `static/htmx.min.js` (`frontend-gzip.txt`). |
| Session maintenance policy replay | PASS (0) | `bash "$E/retention-replay.sh"` executes the exact SQL in [deployment](deployment.md#session-and-audit-retention) on disposable PostgreSQL against expired, rotated, live and idle fixture sessions. Deleted two absolutely expired rows and preserved two unexpired family rows, one idle-only row and the independent audit event. |
| Reviewed external replay | PASS (0 each) | Check the pinned manifests with `python3 scripts/stage-nga.py "$E/nga-reviewed" datasets/nga-vessels-1000-review.json datasets/nga-vessels-validation-review.json`. Rebuild queries with release `benchmark prepare-reviewed "$E/nga-reviewed" 0`. Import into a fresh database and run release `benchmark measure "$E/nga-reviewed" 1000` and `python3 scripts/benchmark-http.py "$E/nga-reviewed"`. |
| External expansion | BLOCKED | Source manifests cover the reviewed set only. Additional licensing, identity and non-person reviews would be needed. No broader harvesting was attempted. |
| Branch publication and hosted Verify | PASS | See [publication](#publication). |

The focused parser attempt was interrupted with exit 130 to avoid exhausting
local disk. The retry used a separate target directory, one build job,
`CARGO_PROFILE_TEST_DEBUG=0` and `CARGO_INCREMENTAL=0`. The workspace run
already exercised the same 12 tests. The prebuilt debug binaries were
retained with matching SHA-256 digests after intermediate build files were
reclaimed.

The parser's process limit and the deployment resource budget test
different boundaries.

The sandboxed parser's pidfd became readable within the two-second check
after worker SIGKILL. A replacement finished in generation 2 on attempt 2
and committed one observation, 23.98 seconds after the fault. A killed
coordinator's unfinished completion left the lease unchanged. Replay under
the same generation and attempt committed one observation and completion
event 2.84 seconds after the fault. The PostgreSQL restart and logical
restore scenarios preserved acknowledged jobs on the tested storage. The
34,236-byte logical backup restored 20 prior observations and an acknowledged
pending job that completed in the new instance. A finish at lease age 21.085 s
received HTTP 409.

## Performance and resources

| Workload | Counts and observed quality | Search p50 / p95 | Authenticated HTTP p50 / p95 |
| --- | --- | --- | --- |
| Local optimized synthetic index | 10,000 assets, 100/100 exact, 100/100 near, 0/100 negative hits | 5.25 / 7.58 ms | 14.69 / 19.87 ms (7/7 near, 0/7 negatives) |
| Local optimized NGA index | 1,000 assets, 100/100 exact, 100/100 near, 0/96 negative hits | 1.13 / 1.85 ms | 11.17 / 18.22 ms (7/7 near, 0/7 negatives) |
| Hosted debug synthetic resource run | 10,000 assets, 100/100 exact, 100/100 near, 0/100 negative hits | 5.51 / 5.99 ms | 17.60 / 36.40 ms (7/7 near, 0/7 negatives) |

The synthetic search run uses 100 exact, 100 resized/recompressed and 100
unindexed generated queries. The HTTP sample uses 21 sequential
investigations, seven from each class, plus a separate HTML request. Search
timing starts after decode. HTTP timing includes the request, isolated decode,
search and response. The release NGA run used two worker processes and
separate negatives from the cutoff-tuning sample. The exact/near sample uses
100 index images at the prespecified offset 0. The 1,000 index renditions
and 96 negatives are pinned to NGA catalog
`e7baa332e7e5bef08922101828ca07416694c627`. The tracked review files have
SHA-256 digests
`ca4c4f0cf9d365318be73f47627c121eca1771630a1ef54b081bc7dcd7da35bb`
for the 1,000-image index review and
`f0e9090c4eb66161425301d329ace471eec415101761704c9ee21c003919310d`
for the validation review. [Benchmark protocol](benchmarks.md#1000-image-external-index-and-separate-validation-set)

The observed false-match fractions apply to those query samples. Even under
independent representative sampling, zero false matches in 96 negatives would
leave an exact one-sided 95% binomial upper bound of about 3.1%. The NGA
vessel-focused sample was purposefully selected, so that calculation alone
cannot establish a population error rate at or below 1%.

The hosted cgroup peaks were 115,294,208 B for the app and 263,966,720 B
for PostgreSQL. CPU usage was 211.69 s and 41.28 s respectively. The sample
was taken after the search and HTTP benchmark and before browser startup.

The optimized parser handled a 5,000 × 4,000 generated PNG (67,354 encoded
bytes) in 254.17 ms wall time and 253.52 ms CPU time, with 67,996 KiB peak
RSS for the child. The three optimized application binaries total 38,545,728
bytes. The database's local readings shared the executor peak and are excluded
from the workload measurements. The hosted run provides per-cgroup peaks
and CPU usage.

The raw synthetic reports are `deployment-release/search.json`,
`deployment-release/http.json` and `deployment-release/acceptance.json`
under `$E`. The external replay produces `nga-search.json` and
`nga-http.json`. The GitHub run archives the synthetic and reliability
results as `benchmark-results`.

## Security follow-up and remaining risk

| Finding | Disposition |
| --- | --- |
| 20 — Reproducibility | The three historical temporary scripts were unavailable in the current checkout and restored scratch. `scripts/security-regression.py` reconstructs bounded coverage on synthetic PNG/JPEG, parser controls and certificate/redirect decisions. The exact historical mutation corpus remains unavailable. Linux-specific procfs, seccomp and process-lifetime checks cover the tested environment. |
| 21 — Operational retention | [Deployment guidance](deployment.md#session-and-audit-retention) starts with the built-in 64-row successful-login cleanup and gives a maintenance-only absolute-expiry batch. It preserves session-family semantics and independent audit history. Ninety days is the proposed initial persistent audit window, subject to operational and legal needs. Data removal and backup retention remain operator responsibilities. |
| 22 — Documentation | Current release evidence is linked from README, PLAN, implementation status, audit, benchmark and reliability records. Older measurements keep their revision and scope. |
| 23 — Dependency maintenance | Retain the locked versions and track the upstream paths below. This scan reports maintenance warnings. No security or compatibility requirement demonstrated a need to replace the rendering or provenance SDK. |

| RustSec advisory | Path and disposition |
| --- | --- |
| RUSTSEC-2026-0374 · `basic-toml 0.1.10` | Askama derive tooling. Accept for the candidate and review when Askama's locked dependency stops requiring it. |
| RUSTSEC-2026-0543 · `chrono 0.4.46` | C2PA and transitive timestamp/ASN.1 code. Accept for the candidate and monitor the pinned C2PA SDK's maintained alternatives and new vulnerability advisories. |
| RUSTSEC-2024-0370 · `proc-macro-error 1.0.4` | Compile-time macro tooling through C2PA's IRI libraries. Accept for the candidate and follow the upstream upgrade path. |

The preceding [security audit](SECURITY_AUDIT.md) records four remediated
findings, covering session-family replacement, parser lifetime, worker
credential columns and ambiguous credentials. This pass verifies the relevant
existing regressions and reconstructs the reusable local checks. The trust
boundary still includes the coordinator, workers, kernel and maintenance
accounts. PostgreSQL has one primary and the audit table is application
history under database-owner control. Worker generation fencing constrains
state transitions, and trusted workers calculate derived evidence.
An eligible poller and remaining attempts are required for automatic job
recovery. A request authorized before revocation can complete within its
deadline. Live revocation and remote manifest fetching remain outside the
offline C2PA path.

## Reproduce the local demonstration

Use the verified revision above, x86-64 Linux with seccomp, `close_range`
and readable procfs, Rust 1.96.0, a C build toolchain, Docker, Python and
OpenSSL. The browser check also needs sandboxed Chromium or Chrome.
Clone the candidate and build the optimized binaries and benchmark example.

```sh
git clone --branch feat/dokslifernia-mvp https://github.com/mysticdan/dokslifernia.git
cd dokslifernia
git switch --detach 16e99edb51fc314106488a296a56906a17ac525a
cargo build --release --locked --workspace
cargo build --release --locked -p dokslifernia-server --example benchmark
```

In Bash, start a fresh, loopback-only PostgreSQL container. The smoke
migrates it, provisions separate runtime and fixture identities, starts the
optimized processes, ingests 100 generated images and exercises the API and
HTML workflow. The results directory survives the container.

```bash
(
  set -euo pipefail
  password=$(openssl rand -hex 24)
  export PG_CONTAINER
  PG_CONTAINER=$(docker run --rm -d --memory 512m --cpus 1 \
    -p 127.0.0.1::5432 -e POSTGRES_PASSWORD="$password" \
    -e POSTGRES_DB=dokslifernia_test \
    postgres:16-bookworm@sha256:cd0e9518bda5f2ea667ff84d22795d089720c883f288e215d97ce57437e8ef37)
  trap 'docker stop -t 5 "$PG_CONTAINER" >/dev/null' EXIT
  for attempt in {1..30}; do
    if docker exec "$PG_CONTAINER" pg_isready -h 127.0.0.1 -U postgres -d dokslifernia_test; then
      break
    fi
    sleep 1
  done
  docker exec "$PG_CONTAINER" pg_isready -h 127.0.0.1 -U postgres -d dokslifernia_test
  address=$(docker port "$PG_CONTAINER" 5432/tcp)
  export POSTGRES_PORT="${address##*:}"
  export DATABASE_URL="postgresql://postgres:$password@$address/dokslifernia_test"
  export VERIFY_RESULTS_DIR
  VERIFY_RESULTS_DIR=$(mktemp -d)
  VERIFY_BIN_DIR=target/release VERIFY_ASSETS=100 bash scripts/deployment-smoke.sh
  printf 'Evidence saved to %s\n' "$VERIFY_RESULTS_DIR"
)
```

To replay the larger generated workload, set `VERIFY_ASSETS=10000`. Set
`VERIFY_BROWSER=1` and `CHROME` to your installed browser for the scripted
browser check. The test binds the app to numeric loopback port 3000.

For a manual demonstration with longer-lived local processes, follow
[local deployment](deployment.md) to create the operator, apply runtime
grants and start a worker. Use release paths for the server, worker and
parser. Create a staged fixture folder and import it using the maintenance
connection once the worker is running.

```sh
demo=$(mktemp -d)
target/release/examples/benchmark prepare "$demo/fixtures" 100
target/release/dokslifernia-server import "$demo/fixtures/manifest.json"
```

Sign in at `http://127.0.0.1:3000` with the provisioned operator. Submit
`images/0.png` to see an exact match, then `queries/0.jpg` to see a possible
near-duplicate. Use Export JSON to inspect the same report fields. Stop the
worker and server and dispose of the fixture database after the demo.

## Deployment boundaries and recommendation

| Intended use | Readiness | Conditions and scope |
| --- | --- | --- |
| Portfolio MVP | PASS | Recommend the feature-frozen candidate for a portfolio demonstration. Full acceptance remains open at the original 10,000-image external target and deployment gates. |
| Local reproducible demonstration | PASS | The release binaries completed the loopback synthetic workflow, runtime grants, authenticated browser smoke and parser and TLS regressions with disposable infrastructure. |
| Remote private deployment | BLOCKED | Verify actual multi-host network and TLS behavior, database transport and credentials, trust roots, internal route restrictions, reverse-proxy limits and logs, plus an operational backup and restore drill. |
| Public fixture-only demonstration | NOT RUN | Static, pre-generated reports over approved fixtures are viable as a separate deployment. Supply approved content and verify the static host exposes no live upload, cases, worker API or database. |
| Public live investigation | BLOCKED | External acceptance, production-edge isolation and admission, real network faults and restore procedures remain open. Live investigation requires a provisioned account. |

The tested recovery behavior is limited to the same-host fault model and a
logical restore into a fresh disposable database. Production backup and
restore need a validated recovery objective and rehearsal, including
reconciliation of deletes and revoked credentials. A deployment depends on
its own certificate and ingress controls.

## Skills and publication

Native skill discovery was checked in the executor and Cloud lists. The
executor list was empty and the Cloud list lacked project skills. Repository
skills were manually loaded from `.agents/skills/<name>/SKILL.md`:

| Skill | Application |
| --- | --- |
| `release-verification` | Primary procedure for gate evidence, reproducibility and Git publication. |
| `evidence-driven-review` | Targeted findings, session cleanup and audit-history contracts. |
| `benchmark-integrity` | Reviewed and synthetic manifests, held-out denominators and measurement boundaries. |
| `root-cause-investigation` | Triage of Cloud proxy, local cgroup and browser probe behavior. |
| `parser-isolation-review` | Reconstruct checks at the identified parser evidence gap. |

The Cloud Environment Runtime skill was loaded through the Cloud skill tool.
The existing authorization, provenance and distributed harnesses were run
within release verification.

### Publication

The verified source and tooling commit was published to
`origin/feat/dokslifernia-mvp`. The push returned exit 0 and
`git ls-remote --exit-code origin refs/heads/feat/dokslifernia-mvp`
confirmed the full SHA. The hosted Verify jobs `rust` and `audit` both
passed with that same `head_sha`. The workflow archive has artifact ID
`16540333300`. The metrics above were independently read from the job log.
[Hosted Verify run 48814791100](https://github.com/mysticdan/dokslifernia/actions/runs/48814791100)

The build, planned scope, commands and measurements are anchored to the
implementation and verification tooling SHA above. This documentation
commit adds the findings, retention policy and release record to that
source. It can be identified with
`git log -1 --format=%H -- docs/RELEASE_VERIFICATION.md`.
