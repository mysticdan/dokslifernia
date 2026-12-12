# Dokslifernia release verification

## P0-A release assurance remediation, 2026-12-12

The reviewed development head was `62c1e245de42fa001d54f8b7184a36deb954f30c`.
The baseline audit returned 0 after 215 `No such crate in crates.io index`
errors, including `abnf` and `httpdate`. cargo-audit 0.22.1 ties registry
refresh to advisory database fetch. The preceding tool install had populated
the sparse cache for the audit tool's dependencies. With `--no-fetch`,
RustSec loaded the explicitly cloned advisory DB and resolved yank status
only from that partial local index. Lookup errors went to stderr, outside
the advisory JSON and the tool's failure decision. The RustSec database
clone succeeded. The tool installation's separate warning for its own
`pin-project-lite 0.2.16` was also retained in the log.
[Baseline audit job](https://github.com/mysticdan/dokslifernia/actions/runs/49032953298/job/150821030799)

A local replay with just `serde` in a disposable sparse cache produced 438
lookup errors, including the same `abnf` and `httpdate` messages, and the
same exit code 0. This isolates the cache dependency without relying on the
hosted runner's original cache contents.

The local replay with the remediation used RustSec DB revision
`9af89d8dc6de67777f9d58b78106c8add835ea2b`. The advisory scan returned 0
with zero vulnerabilities and the same three maintenance warnings listed
below. The public sparse-index check returned 0 with 439 of 439 locked
registry versions and checksums verified, zero yanks and zero lookup errors.
An incomplete check fails the audit job and retains the warnings, counts,
and errors in the audit evidence.

### Verification and CI cadence

The code and workflow commit is `565eb622b3e827aab1a42876d846183dceddaf3e`.
Local checks returned 0 for actionlint 1.7.11, Rust formatting, Bash syntax,
three benchmark gate tests, three install-gate tests, one yank-verification
test and two packaging tests. The install regression exercised a missing
attestation job and a rejected archive or benchmark. Each failure recorded
exit 1 in `install.log`, left the archive unextracted and left the benchmark
non-executable. The packaging tests rejected missing compiled inventory and
rejected invalid metadata with CycloneDX CLI 0.29.1. The validator also
accepted all three reviewed baseline SBOMs.

A replay of the install gate with the real baseline GitHub provenance
bundle verified the archive and rejected the separate unattested benchmark.
GitHub CLI 2.82.1 returned exit 1. The `install.log` was retained and no
installation directory or executable benchmark resulted. The replay used
the saved GitHub bundle to supply verification evidence to the CLI. With
the new bundle, an altered copy of its attested benchmark was also rejected
before extraction and produced exit 1 in the retained install log.

The reviewed candidate's build, attestation and clean-runner install used
about 12 runner minutes alongside a separate Verify run. The candidate now
builds on an explicit `[release-candidate]` development push or manual
dispatch once available on the default branch. Ordinary pushes and PRs
still run both `Verify` jobs. The heavy build has one trigger condition,
and the jobs downstream of it follow its result. The candidate and Verify
artifacts must match the same exact source SHA. The branch protection API
returned HTTP 403 for classic `main` check settings, so those settings were
unverified. No branch rule was edited.

The hosted audit classified RustSec and yank verification as `COMPLETE`.
RustSec reported zero vulnerabilities and retained all three maintenance
warnings. The live sparse index verified 439 of 439 versions with zero
yanks and zero errors. [Hosted audit evidence](https://github.com/mysticdan/dokslifernia/actions/runs/49035900033/artifacts/16642662505)

The hosted Rust job passed fmt, strict Clippy, all 30 PostgreSQL-backed
workspace tests, locked debug builds and the debug parser, worker and
queue recovery checks. Its debug acceptance run passed browser smoke and
all 10,000-image synthetic gates. Search p95 was 6.43 ms and authenticated
HTTP p95 was 19.08 ms. [Hosted Verify](https://github.com/mysticdan/dokslifernia/actions/runs/49035900033)
[Debug benchmark evidence](https://github.com/mysticdan/dokslifernia/actions/runs/49035900033/artifacts/16642644202)

The hosted optimized build passed the parser, worker and reliability checks.
Packaging validated each of the three enriched CycloneDX 1.5 documents and
covered 363 compiled Cargo packages. GitHub attested the archive and the
separate benchmark as two subjects. A local run of the same install gate
with that bundle returned 0 and verified the three extracted binary hashes.
The archive SHA-256 was
`933ca130979b70fc540b8ab6251c9ef38957519cfbbbbcc45d8df2ca54c39c1d`.
The benchmark SHA-256 was
`71e4bd06030176bf59879fb38ba4eec73dc17ebd73197900ada8bc2f9b62566d`.
[Hosted build evidence](https://github.com/mysticdan/dokslifernia/actions/runs/49035900006/artifacts/16643790053)
[Provenance bundle](https://github.com/mysticdan/dokslifernia/actions/runs/49035900006/artifacts/16643368409)

The hosted candidate workflow passed all three jobs. The clean Ubuntu 24.04
install verified both subjects before extraction and passed packaged binary
hashes, restricted PostgreSQL grants, synthetic acceptance and sandboxed
Chrome at 320, 768 and 1440 CSS pixels. It used PostgreSQL 16.16 and Chrome
158.0.8127.88. The enforced app and database caps were 7.5 GiB and three
CPUs, and 512 MiB and one CPU, respectively. Peak memory was 114,507,776 B
for the app scope and 305,709,056 B for PostgreSQL.

The 10,000 synthetic index yielded 100/100 exact Recall@1, 100/100 near
Recall@10 and zero matches in 100 negative queries. Search p95 was 27.47 ms
and authenticated HTTP p95 was 67.05 ms across 21 requests. The import and
query manifest digests are in `synthetic/dataset.sha256`. The external
10,000-image acceptance and byte-for-byte reproducibility gates remain open.
[Hosted release candidate](https://github.com/mysticdan/dokslifernia/actions/runs/49035900006)
[Clean install, provenance verification and synthetic evidence](https://github.com/mysticdan/dokslifernia/actions/runs/49035900006/artifacts/16643731157)

### Native dependency coverage and dispositions

Grype 0.122.1 (`8f3ddeddc4a4ed6314248aaf0a7c510f98db8882`) read three
CycloneDX 1.5 SBOMs from the `62c1e24` hosted archive after GitHub CLI
verified its provenance against the published bundle, workflow, ref and
full source SHA. The archive SHA-256 was
`ad157155ee89df05f1f672039e97a40e161bc598cec6b8ccddcd1340cbe5558b`.
The valid Grype DB used schema `v6.1.10`, was built at
`2026-12-12T06:22:59Z`, and had archive SHA-256
`2d4bbda8d937495a62940a73ccc7a7f960424fa2067ca081289f533424c5fddf`.
`grype sbom:<file> --distro ubuntu:24.04 -o json` exited 0 for each SBOM
in report-only mode and retained all findings. Scanning the verified
`565eb62` SBOMs with the same database gave the same native component
versions and 24 matches per SBOM. Raw reports, the Ubuntu source-package
projection and controls are under
`/workspace/p0-a-remediation/{baseline,remediated,vendor}` on the verification
executor. [Reviewed archive](https://github.com/mysticdan/dokslifernia/actions/runs/49032953274)

| Component | Evidence and disposition |
| --- | --- |
| Vendored OpenSSL 3.6.3 | Each SBOM yielded the same 24 NVD CPE matches, with two Critical, 12 High, six Medium and four Low in Grype. The OpenSSL project rates one High, three Moderate and 20 Low. The registry had no newer non-yanked `300.6.x` `openssl-src` carrying a fix. All 24 fixes in this OpenSSL series are present in 3.6.5. An OS OpenSSL upgrade leaves the statically linked copy at 3.6.3. [OpenSSL advisories](https://openssl-library.org/news/vulnerabilities-3.6/) |
| Ubuntu `libc6 2.39-0ubuntu8.12` and `libgcc-s1 14.2.0-4ubuntu2~24.04.1` | Grype recognized both binary package PURLs as `deb` and found zero matches with those names. A review-only SBOM projection using Ubuntu's source package names (`glibc` and `gcc-14`) found 11 and six matches respectively. An older glibc control found Ubuntu's CVE-2024-33599, which the binary-name scan missed. These dependencies resolve on the host, so review the actual host versions before release. [Ubuntu glibc tracker](https://ubuntu.com/security/cves?package=glibc) [Ubuntu GCC archive](https://archive.ubuntu.com/ubuntu/pool/main/g/gcc-14/) |
| Rust standard library 1.96.0 | The SBOM's `pkg:generic/rust-std` entry generated no matches. The lockfile audit covers registry crates, so the toolchain needs a separate review. The Rust project advisories checked had no match for Linux x86-64 Rust 1.96.0. CVE-2025-11233 applies to Cygwin and was fixed in 1.89.0. [Rust advisories](https://github.com/rust-lang/rust/security/advisories) [RustSec std collection](https://github.com/RustSec/advisory-db/tree/9af89d8dc6de67777f9d58b78106c8add835ea2b/rust/std) |
| Embedded HTMX 2.0.8 | Grype found no matches for `pkg:npm/htmx.org@2.0.8`. GitHub's public advisory query for that npm version and the upstream published advisory list were empty. The repo asset and upstream v2.0.8 distribution both hash to `22283ef68cb7545914f0a88a1bdedc7256a703d1d580c1d255217d0a50d31313`. The app loads the local asset with eval and script-tag processing disabled, same-origin requests and CSP. [Upstream distribution](https://github.com/bigskysoftware/htmx/tree/v2.0.8/dist) [Upstream advisories](https://github.com/bigskysoftware/htmx/security/advisories) |

OpenSSL reachability is scoped to the packaged application. Worker HTTP
and SQLx use Rustls. The C2PA path uses offline verification in a
resource-limited parser. The raw reports retain the CPE matches.

| Advisory group | Disposition |
| --- | --- |
| QUIC, DTLS and TLS configuration (`CVE-2026-35191`, `42772`, `54873`, `75804`, `84784`, `18798`, `63075`, `14456`, `75806`, `84782`, `54874`, `72897`, `14457`, `54876`, all 2026) | No affected OpenSSL transport path in the candidate. The isolated parser has no socket access, and the application uses neither DTLS nor QUIC. The TLS context switch, raw-public-key handshake and opt-in OpenSSL OCSP response-check flags are outside the configured verification path. |
| CMP, CMS and standalone cipher/signing (`CVE-2026-75805`, `63073`, `63074`, `63076`, `63072`, `75803`, `54872`, `54875`, `77696`, all 2026) | The application has no CMP client/server or CMS recipient decryption. C2PA validates signatures and content bindings. No path was found for the one-shot empty-ciphertext AEAD call or the affected SM2 and non-NIST ECDSA private signing operations. The SM2 scalar multiplication finding also specifies ARM64 and RISC-V. |
| Relative CRL distribution points (`CVE-2026-35189`) | Retain as a potential parser resource risk. The build accepts untrusted certificate material even with network fetching disabled. Reachability of the specific OpenSSL extension caching path was unverified. The parser's address-space and CPU bounds and the parent deadline limit each operation. Reassess when patched vendored source is available and before expanding exposure. |

Ubuntu's High `CVE-2026-136270` applies to the runner's glibc version.
The published trigger requires control of a local environment and a
privileged `AT_SECURE` program. The candidate services run unprivileged,
and the parser starts with a cleared environment. Require `libc6`
`2.39-0ubuntu8.13` or later on the Ubuntu deployment host before native
release approval. The patched-version Grype control removed this finding
and five Medium glibc findings (`CVE-2026-124024`, `126765`, `121758`,
`100290`, `115819`). A patched deployment host remains unverified.
[Ubuntu CVE-2026-136270](https://ubuntu.com/security/CVE-2026-136270)

The remaining glibc source matches cover locale conversion, libc regex
allocation failures, message catalogs and crypt resource use
(`CVE-2026-121757`, `145112`, `146837`, `146838`, and `CVE-2016-20013`).
No corresponding app input path was established. The six `gcc-14` matches
(`CVE-2026-102010`, `114690`, `114691`, `115455`, `115456`, `125709`) affect
`libstdc++`. The recorded linkage only names `libgcc-s1` from that source
package. Grype is suitable for supplemental review with source identities
and vendor triage. Its default SBOM matches miss host findings and cannot
establish reachability for statically linked libraries. The repository
maintainer owns rechecks at the next candidate, after toolchain, library or
exposure changes, and when a vendor publishes a fix. No findings were ignored.

## P0-A release candidate evidence, 2026-12-12

The development head was `999ab166f73aa915fc471d37a9775b29cfb9a9e5`.
Its diff from the plan's development baseline `9d09b81` contained the
roadmap and its link in PLAN.md. The local package and checks below identify
implementation commit `932fccb720be01407b2f2bf54a8670184327372f`.
The archive and command logs are preserved in
`/workspace/p0-a-evidence` on the Cloud executor. Follow the test guide to
find both hosted workflows and their artifacts at the candidate's head SHA.
[Packaged candidate verification](testing.md#packaged-release-candidate)

The local runner used Debian 13.7, x86-64 Linux 6.18.64, Rust and Cargo
1.96.0, Python 3.12.14, Chromium 156.0.8078.79 and PostgreSQL 16.16 from
the pinned Bookworm image. The outer cgroup exposed 8 GiB and two CPUs.
Docker was asked for 512 MiB and one CPU per database, but its limit files
exposed the outer values. Local builds used two jobs, and the debug and
test profiles omitted debug information and incremental compilation.
Disk capacity and free space are in `local/environment.log`. The hosted
profile records host memory and disk separately from the application and
PostgreSQL scopes.

| Gate | Local outcome | Command or evidence |
| --- | --- | --- |
| Formatting, strict lint and workflow lint | PASS (0 each) | `cargo fmt --all -- --check`, `cargo clippy --locked --workspace --all-targets -- -D warnings` and actionlint 1.7.11. |
| PostgreSQL workspace tests | PASS (0) | `cargo test --locked --workspace` passed 30 tests against the disposable database. |
| Locked builds and benchmark gates | PASS (0 each) | `cargo build --locked --workspace` and `cargo build --locked -p dokslifernia-server --example benchmark` in both debug and `--release`. `python3 scripts/test-benchmark-gates.py` passed three tests. |
| Parser, worker and reliability | PASS (0 each) | `security-regression.py` passed in debug and release with 42 digest-bound decodes, 68 clean rejections and the loopback trust checks. `parser-resources.py` measured 304 ms wall, 219 ms CPU and 68,036 KiB peak RSS for the optimized 20-megapixel sample. `reliability-smoke.py --bin` passed all 17 scenarios using optimized binaries in 277 s wall. |
| Package, checksum and SBOM | PASS (0 each) | `release-bundle.py` covered 363 compiled Cargo packages. All three documents validated against CycloneDX 1.5 at schema revision `87bf83aa73cb3b1755ddd3d89f144353ab7beaf6`. The archive, separate benchmark and all extracted binaries matched their hashes. Appending bytes to a copy of the archive made `sha256sum --strict -c` exit 1. |
| Installed runtime grants, browser and synthetic search | PASS (0) | `deployment-smoke.sh` ran the extracted binaries and packaged grants on a fresh database in 162 s. Sandboxed Chromium passed at 320, 768 and 1440 CSS pixels. CSS and JS compressed to 743 and 16,979 bytes. See `exact-local/synthetic/` for the raw reports. |
| RustSec | PASS (0) | cargo-audit 0.22.1 scanned 442 locked packages against 1,641 advisories at revision `9af89d8dc6de67777f9d58b78106c8add835ea2b`. It reported zero known vulnerabilities and three maintenance warnings. See `exact-local/rustsec.json`. |
| Exact application and database budget | BLOCKED locally | The `systemd-run --scope` probe exited 1 because systemd was unavailable as PID 1. Use the hosted install job to inspect the 7.5 GiB/3 CPU and 512 MiB/1 CPU scopes. Host and runner overhead are outside those scopes. |
| GitHub provenance on local archive | BLOCKED locally | The local archive has no GitHub Actions workload identity. The trusted development-branch job attests the hosted archive and the clean runner checks its digest, workflow, ref and source SHA. |
| Independent byte-for-byte builds | NOT RUN | The build and install jobs use one archive. |

The 10,000 synthetic fixtures yielded exact Recall@1 of 100/100, near
Recall@10 of 100/100 and zero matches in 100 negatives. Search p95 was
7.81 ms against 250 ms, and authenticated HTTP p95 was 17.82 ms against
3,000 ms across 21 requests. The synthetic import manifest SHA-256 was
`72d5c059209005f7cd925db41309b58ba61f286544ea7bc68b972ba623c825a3`.
The query manifest digest and the acceptance verdict are retained alongside
the raw reports. The authorized 10,000-image external gate remains open.

The SBOMs were generated with cargo-cyclonedx 0.5.10 at upstream revision
`769fa7dc5d23ac39d58b3c198421f7bd48d2ef5f` and compared with the locked
build's Cargo artifact events. They include the vendored OpenSSL version,
the Rust standard library, and the OS packages owning the ELF dependencies.
The server's SBOM also covers embedded htmx. Cargo linker events confirm
static OpenSSL and record the native libraries built by the other crates.
The Debian archive's linked host packages were `libc6 2.41-12+deb13u4`
and `libgcc-s1 14.2.0-19`. The archive SHA-256 was
`847dfbb72d6b4c3a47b2b4d463299fdd0616cbd98f9f3eef17b8fecc1691f37f`.
[Candidate layout and installation](../deploy/CANDIDATE_INSTALL.md)

The repository maintainer owns the maintenance warnings. Recheck them at
each candidate, when the resolved path changes, and when RustSec reports
a new advisory. The reverse Linux dependency trees are retained in
`exact-local/path-*.log`.

| Warning | Resolved path and rationale |
| --- | --- |
| RUSTSEC-2026-0374, `basic-toml 0.1.10` | Server → Askama macro/derive tooling. Build-time exposure. Revisit the upstream Askama derive dependency. |
| RUSTSEC-2026-0543, `chrono 0.4.46` | Core → C2PA and its `rasn` ASN.1 tree. Runtime provenance and timestamp exposure in the isolated parser. Review maintained SDK alternatives and upstream security advisories. |
| RUSTSEC-2024-0370, `proc-macro-error 1.0.4` | Core → C2PA → IRI tooling → `static-regular-grammar`. Build-time macro exposure. Follow the upstream IRI and grammar tooling. |

The vendor's OpenSSL review identifies one High finding affecting version
3.6.3, CVE-2026-84782, in DTLS handshake retransmission. The application
has no DTLS transport. Worker HTTP uses Rustls and the isolated C2PA
parser uses OpenSSL for cryptographic verification with network calls
denied. Reassess if those boundaries change and review the lower-severity
vendor findings at the next candidate. The dependency lockfile stayed
fixed and the scanner reports every warning. [OpenSSL 3.6 advisories](https://openssl-library.org/news/vulnerabilities-3.6/)

The first hosted candidate at `5d92986fe7ec4f7825a12f163520c26b6ab8eed4`
failed during runner metadata collection. The GitHub runner had no
`memory.max` or `cpu.max` in its root cgroup, and the metadata command
exited 1 before the build. The workflow now records missing host metadata
and applies the strict limit checks to the app and PostgreSQL scopes
during the synthetic smoke. [First candidate build log](https://github.com/mysticdan/dokslifernia/actions/runs/49032682079/job/150820156988)

## v0.1.0 stabilization, 2026-12-12

The starting revision was `91dc32d473d92f23ab362a7820f62fa3126c2cc0`,
the fetched head of [release PR #2](https://github.com/mysticdan/dokslifernia/pull/2).
Runtime and verification results in this section apply to source revision
`96199693026e6315cd383aa3a57765c226420465`. The subsequent documentation
commit retains those runtime, build and workflow files.

### Chromium startup

Verify [#21](https://github.com/mysticdan/dokslifernia/actions/runs/48839406687)
and [#22](https://github.com/mysticdan/dokslifernia/actions/runs/48839523470)
failed at the deployment/browser step. The supplied traceback shows an
unanswered first CDP command, `Target.createTarget`. It cannot distinguish
browser startup from target creation or an open but unresponsive pipe.
The job metadata records the preceding Rust, security regression and
reliability steps as successful. The same application, scripts and workflow
are present in successful [Verify #20](https://github.com/mysticdan/dokslifernia/actions/runs/48826246278).
Archived raw logs were inaccessible through the runner log download, so the
browser versions, runner image revisions and resource events from those runs
could not be compared. In three fresh local profiles, baseline startup
answered `Target.createTarget` in 0.55–0.98 seconds. The hosted trigger remains
unconfirmed.

`scripts/browser-smoke.py` now checks CDP with `Browser.getVersion` and
attaches to Chrome's initial `about:blank` page within the existing 15-second
startup deadline. The Bash launcher closes the original pipe descriptor aliases
after remapping to 3 and 4. Reads and writes are nonblocking, use monotonic
deadlines, and retain NUL framing across partial I/O. Failure diagnostics
include the command, executable or reported product, child status and
buffered byte count. Browser stderr stays visible. The hosted deployment step
prints Chrome and Python versions. The local smoke passed in three fresh
profiles, with separate disposable databases and Chromium's sandbox enabled.
The browser's `chrome://sandbox` page reported namespace and Seccomp-BPF
sandboxing. A local pipe probe also passed fragmented responses, a stalled
write deadline and early child exit.

### Candidate checks

The local executor ran Debian 13.7 on x86-64 Linux 6.18.64 with two CPUs and
an 8 GiB outer memory limit. Rust and Cargo were pinned to 1.96.0 with two
build jobs. The local debug builds used `CARGO_PROFILE_DEV_DEBUG=0`,
`CARGO_PROFILE_TEST_DEBUG=0` and `CARGO_INCREMENTAL=0` to fit the executor's
disk. PostgreSQL 16.16 used the pinned image with `fsync` and
`synchronous_commit` enabled. Browser checks used Chromium 156.0.8078.79 and
Python 3.12.14. Local exit codes and raw measurements are under the executor's
`/workspace/work/dokslifernia`. Hosted reports belong to the exact revision
shown in the [release PR checks](https://github.com/mysticdan/dokslifernia/pull/2/checks).

| Check | Status | Evidence |
| --- | --- | --- |
| Formatting and strict lint | PASS (0 each) | `cargo fmt --all -- --check` and `cargo clippy --locked --workspace --all-targets -- -D warnings`. |
| Rust tests | PASS (0) | `cargo test --locked --workspace` passed 30 tests across core (8), parser integration (4), SQL search (1) and server (17). Coverage includes session and case policy, cutoff and source filtering, expired and stale assignments, canonical peers and stalled uploads. |
| Locked debug builds | PASS (0 each) | `cargo build --locked --workspace` and `cargo build --locked -p dokslifernia-server --example benchmark`. |
| Locked optimized builds | PASS (0 each) | `cargo build --release --locked --workspace` and `cargo build --release --locked -p dokslifernia-server --example benchmark`. |
| Benchmark gates | PASS (0) | `python3 scripts/test-benchmark-gates.py` passed all three tests. |
| RustSec | PASS (0) | `cargo audit --db "$E/rustsec-advisory-db"` with version 0.22.1 fetched advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b`. 442 locked dependencies, 1,641 advisories, three unmaintained warnings and zero known vulnerabilities. `$E` is the evidence directory above. |
| Parser and worker regressions | PASS (0 each) | `python3 scripts/security-regression.py` against `"$E/target/debug"` and `"$E/target/release"`. Each checked syscall denials, inherited fd closure, five resource limits, 42 successful digest-bound decodes and 68 clean rejections. Loopback TLS trust and redirect scenarios passed. |
| Optimized parser resource sample | PASS (0) | `python3 scripts/parser-resources.py "$E/target/release/dokslifernia-parser" 5000 4000` measured 198.71 ms wall, 192.35 ms CPU and 67,896 KiB peak RSS. |
| Real-process reliability | PASS (0) | `python3 scripts/reliability-smoke.py "$E/reliability.jsonl" --bin "$E/target/debug"` passed 17 scenarios in 296.60 s total scenario time. Covers cancellation and kill, stale finish, lost claim and finish replies, restart, independent restore, credential revocation, retry exhaustion and capacity. |
| Debug deployment, grants and browser | PASS (0 each) | `VERIFY_BIN_DIR="$E/target/debug" VERIFY_ASSETS=100 VERIFY_BROWSER=1 CHROME=/usr/lib/chromium/chromium bash scripts/deployment-smoke.sh` against three new PostgreSQL containers. Checks effective runtime grants, genuine authenticated uploads, HTMX, keyboard, accessibility and viewport reflow. |
| Optimized deployment and synthetic acceptance | PASS (0) | The same deployment command with `VERIFY_BIN_DIR="$E/target/release"`, `VERIFY_ASSETS=10000` and `VERIFY_RESULTS_DIR="$E/synthetic"` passed the search and HTTP verifier, runtime privilege checks and sandboxed browser smoke. |
| Investigation backpressure and cancellation | PASS (0) | Two provisioned fixture accounts exercised the real HTTP API. The second account received 429 while the first stalled, then succeeded after disconnect. Leaving a new body incomplete returned 408 in 5.011 s, and the next investigation succeeded. |
| Queue diagnostic SQL | PASS (0) | Ran the exact query from [deployment](deployment.md#diagnose-queue-and-request-failures) through `psql -v ON_ERROR_STOP=1` after migrations on disposable PostgreSQL. |
| Reviewed NGA replay | PASS (0) | `stage-nga.py` digests matched for all 1,000 indexed and 96 held-out items. Fresh debug replay used production search and authenticated HTTP. |
| External 10,000-image gate | BLOCKED | Only the existing 1,000-image authorized review is available. The separate 96-image holdout remains below 300. |
| Local exact app and PostgreSQL cgroup accounting | BLOCKED | `systemd-run --scope -p MemoryMax=7680M -p CPUQuota=300% true` exited 1 because systemd was unavailable as PID 1. Local database limit files reported the outer cgroup despite the explicit Docker 512 MiB/one-CPU requests. Hosted verification is required for the specified limits. |
| Frontend transfer | PASS (0) | `gzip -n -c FILE \| wc -c` measured 743 B CSS and 16,979 B combined JS. Limits are 20 KB and 50 KB. |
| Production ingress and multi-host reliability | NOT RUN | Local account provisioning and loopback worker tests only. |

### Search and evidence quality

The reviewed index uses the pinned public-domain NGA Open Access manifest,
with a vessel-focused selection and separately reviewed holdout. The 100 exact
and 100 near queries use offset 0, separate from the tuning offset 9. The near
sample uses 240-pixel resize and JPEG quality 65. The 96 reviewed negatives
contain disjoint object identifiers and file digests. The earlier tuned sample
included different objects with similar silhouettes or backgrounds. Its 95
queries were excluded from this run. With zero hits in 96 negatives, even an
independent representative draw would give an exact one-sided 95% upper bound
of about 3.1%. This purposive sample gives no population guarantee.

| Corpus | Exact Recall@1 | Near Recall@10 | Observed false matches | Search p95 | Full HTTP p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10,000 synthetic assets, optimized | 100/100 | 100/100 | 0/100 | 8.58 ms | 20.76 ms (21 requests) |
| 1,000 reviewed NGA items, debug | 100/100 | 100/100 | 0/96 | 50.84 ms | 184.40 ms (21 requests) |

Search excludes decode. The HTTP sample is sequential and includes decode and
authenticated handling. The synthetic deployment took 92.75 s wall and the
timed command accounted for 26.71 s user and 18.35 s system CPU. That timing
excludes the separately running database service. The app and database cgroup
files exposed the same outer memory peak of 6,968,868,864 bytes, so the peak
cannot be attributed to either workload. Debug NGA timings were collected
during other local verification. The server and two workers ended at about 32,824, 8,104 and
7,924 KiB RSS, with cumulative CPU readings of six, one and one seconds
respectively. These are process snapshots.

Separate exploratory queries used 20 other indexed objects per variant.
Cropping 5% off each edge returned 2/20 near matches. An opaque white rectangle
in the lower-right 20% by 10% region returned 1/20. A 640 × 480 Chromium
screenshot of a heading and the original image returned 0/20. Each count is
Recall@10 for its own recipes. Crops, overlays and screenshots have no support
claim. The orientation-normalization check is a core fixture. SQL ties are
ordered by distance then digest, with exact matches ranked first.

### Scope and complexity

The runtime diff continues to process one login and one investigation at a
time. A single cutoff serves both search and the core fixture. The worker
constructs its completion path once per assignment. The browser check reuses
the startup page and adds bounded pipe I/O and diagnostics. Upload deadline
handling and its regression checks account for most of the Rust increase.

| Physical lines or declarations | Baseline | Candidate |
| --- | ---: | ---: |
| Runtime Rust excluding test modules, SQL migrations, templates and first-party browser assets | 3,311 | 3,325 |
| Rust tests and examples, scripts and workflow | 3,726 | 3,869 |
| Tracked Markdown, including this release record | 2,631 | 2,840 |
| Direct normal and development dependency declarations | 35 + 4 | 35 + 4 |
| Added or removed files | 0 | 0 |

The local demonstration is conditional on maintainer acceptance of the
open external-data gate. Merge readiness also depends on the hosted checks
for the final PR revision. Production readiness remains NO-GO pending
representative multi-host operation, verified proxy and TLS policy, operational
restore validation and the trust limitations below.

### Scoped findings

Severity describes the local demonstration unless a row specifies a private
edge or future scope. The status describes the finding as raised against the
baseline. Dispositions include the candidate fixes.

| # | Disposition | Severity, evidence and follow-up |
| --- | --- | --- |
| 1 | CONFIRMED | Medium. `auth::RateLimit::take` rejects all usernames and peers after the global login quota is spent. One peer has a lower cap. Keep the 24/minute CPU guard for the local MVP. A representative ingress and client fairness remain production work. `rate_limits_share_budget_without_charging_rejected_keys` covers rejection and state bounds. |
| 2 | CONFIRMED | Medium for shared ingress. `auth::login` keys on the TCP peer, so clients behind one proxy share its budget. Require verified edge limits and document the shared budget. `login_uses_canonical_socket_peer_even_with_forwarding_headers` covers IPv4-mapped peers and spoofed headers. |
| 3 | ACCEPTED DESIGN TRADE-OFF | Low. `Security::admit_login` and `Security::admit_query` each allow one active operation. The slots protect Argon2 and parser resources. `full_processing_slots_do_not_spend_rate_budget` checks busy denials, independent slots and unrelated principals. Concurrent throughput was not measured for raising either slot. |
| 4 | CONFIRMED | Medium. `investigate` held the slot while awaiting incomplete image data, bounded only by the route's 15-second timeout. The five-second body deadline now covers both HTML fields or the API image. The TCP test verifies 408 and slot release. |
| 5 | CONFIRMED | Trust boundary. `sandbox::decode_bound_evidence` binds shape and digest to input; the derived fields depend on the parser. Keep the isolated parser and report the guarantee accurately. |
| 6 | ACCEPTED DESIGN TRADE-OFF | High impact if a trusted worker is compromised. `jobs::finish_job` checks worker ownership, generation, lease, expected digest and evidence shape. An enrolled worker can still fabricate derived fields for its assigned input. Only trusted hosts can join the local deployment. |
| 7 | CONFIRMED | Hardening opportunity. The parser `restrict` allowlist includes `ioctl`, `fcntl` and memory operations without argument filters. The child closes inherited descriptors and file, network, process-creation and exec operations are denied. A tighter filter needs compatibility measurements with the locked decoder and SDK. |
| 8 | ACCEPTED DESIGN TRADE-OFF | `Worker::process` uses the 20-second lease with three-second parsing and eight-second HTTP attempts. Transport delays and a finish retry can cross expiry. Generation fencing handles that case. `jobs::renew` stays as a tested protocol capability with a 120-second cap. |
| 9 | PARTIALLY CONFIRMED | Low. The worker binary has no unit tests. The existing process harness and TLS regression exercise the actual binary and recovery. Added unit tests would need to cover behavior those cases miss. |
| 10 | PARTIALLY CONFIRMED | Low. `security-regression.py` exercises a deterministic mutation sample. Core tests exercise signed and tampered claims. Continuous fuzzing and broader signed-input mutation remain deferred. |
| 11 | CONFIRMED | Low. The core resize fixture accepted distance 8 and SQL search used 5. The fixture and search now share `MAX_NEAR_DISTANCE`. The SQL test covers distance 5 versus 6, legacy exact hits and source authorization. The benchmark rejects exact and near query labels inconsistent with the query digest. |
| 12 | CONFIRMED | Gate. The held-out split is 96 reviewed NGA objects within a vessel-focused sampling frame. The prior tuning set of 95 stays separate. A reviewed 10,000-image index and 300 independent held-out negatives remain unavailable. |
| 13 | CONFIRMED | Scaling limit. `search::investigate` compares candidate fingerprints in SQL and bounds result expansion. Measurements are limited to the stated corpus sizes and query mix. |
| 14 | PARTIALLY CONFIRMED | Maintenance. `auth.rs` covers admission, credentials and sessions. `jobs.rs` covers worker identity and queue transactions. The reviewed flows share transaction and policy context. A useful split would need to reduce that coupling. |
| 15 | CONFIRMED | Low. `jobs::JobState.state` maps PostgreSQL text checked by the schema. SQL still owns persistent transitions. No invalid-state path was demonstrated within the MVP contract. |
| 16 | CONFIRMED | Low. `cases::list` returns at most 100 policy-visible cases, ordered by update time and id. Pagination is deferred. |
| 17 | CONFIRMED | Low for the current private notes API. `cases::authorize` locks the case for `edit`, which replaces the full notes value. Stale clients can overwrite newer notes. Last-write-wins is documented. Conditional editing is deferred. |
| 18 | PARTIALLY CONFIRMED | README and walkthrough repeated verification context. The release record identifies revision and date, and the walkthrough points to it for current gates. Repository skills keep distinct procedures and the existing evaluation plan. |
| 19 | PARTIALLY CONFIRMED | `/health`, `/ready`, structured worker warnings and audit events exist. The deployment guide adds a bounded, read-only queue diagnosis using the maintenance role. Dedicated request counters and monitoring services are deferred. |
| 20 | ACCEPTED DESIGN TRADE-OFF | High impact for production availability. One coordinator and one PostgreSQL primary are assumed. The local harness tests restart and restore. High availability remains outside that evidence. |
| 21 | BLOCKED | No representative multi-host ingress, failure, TLS, and restore environment is in this run. Process and TLS fixtures use loopback. |
| 22 | ACCEPTED DESIGN TRADE-OFF | The serving role appends audit records and cannot read or mutate them. PostgreSQL owners can change records. Independent tamper evidence is outside the local contract. |
| 23 | ACCEPTED DESIGN TRADE-OFF | `provenance::verify` uses the offline SDK and local anchors. Live revocation and remote manifests are unavailable. Claims and timestamps do not establish factual truth. |

## Historical release verification, 2026-12-11

### Revision and scope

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

### Feature and acceptance matrix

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

### Fresh verification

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

### Performance and resources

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

### Security follow-up and remaining risk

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

### Reproduce the local demonstration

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

### Deployment boundaries and recommendation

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

### Skills and publication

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

#### Publication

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
