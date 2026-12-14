# Dokslifernia — production readiness execution plan

**Proposed on:** 2026-12-13  
**Baseline:** main `b2edf56e8c5949c8b2f1962b6fb59b9c2ea7c7e2`; development `9d09b81c6619eebaa3cbb300ee995129a37ae63b` (compare reported no changed files).  
**Status:** proposed work, not a certification or new test result. Public live deployment remains BLOCKED. Version labels, risk budgets and pilot SLOs below are proposals for maintainer approval.

## 1. Decision and evidence

Freeze features. Deliver a narrowly supported, self-hosted private production profile first, not a general image-search service. Retain Rust/Axum/Askama/local HTMX, PostgreSQL durable queue, separately credentialed workers, native Linux parser isolation, offline C2PA, SHA-256 and versioned pHash. Docker is suitable for disposable PostgreSQL/testing; do not require it for production binaries. No biometric/person indexing, open crawling, anonymous uploads, permanent query retention, mandatory GPU, new broker, Kubernetes, vector database, React or additional control plane. Do not promise authenticity, universal image recall, exactly-once delivery, untrusted-worker correctness or HA.

| Gate | Baseline evidence (historical; see RELEASE_VERIFICATION.md) | Remaining work |
| --- | --- | --- |
| Local MVP | 30 Rust tests, 17 real-process scenarios; optimized local builds and browser smoke; 10k synthetic corpus | Fresh exact-SHA verification and release artifact automation |
| External quality | 1,000 reviewed NGA assets; cutoff 5 yielded 100/100 near hits and 0/96 negative hits in separate validation | 10k distinct authorized index assets and independent larger holdout |
| Security | Seccomp allowlist, descriptor closure, resource/deadline controls, digest binding, auth/session/case regressions; RustSec scan recorded zero known vulnerabilities and three maintenance warnings | Fuzz harness, route/control coverage, ingress and aggregate resource verification, current dependency review |
| Distributed | PostgreSQL transaction/fencing, same-host fault tests, disposable logical restore | Real multi-host/TLS/partition and recovery objectives |
| Operations | Loopback bind, /health, /ready, runtime grants and deployment notes | Tested native service/edge profile, observability, restore/revocation drill |
| Public | Fixture-only demo NOT RUN; remote private and live public BLOCKED | Keep explicit exposure approval and deployment-specific gates |

Sources: [release evidence](RELEASE_VERIFICATION.md), [security audit](SECURITY_AUDIT.md), [threat model](threat-model.md), [distributed guarantees](distributed.md), [benchmark evidence](benchmarks.md), [dataset policy](datasets.md), [deployment](deployment.md), [CI workflow](../.github/workflows/verify.yml). The planning pass inspected these materials, repository structure and selected runtime/harness symbols; it did not execute builds, fuzzers, network experiments or dataset downloads. Do not relabel existing results as fresh.

## 2. Execution order and budgets

Each row is a separate Codex task/PR; stop after its scope and commit verified work. Parallelize independent tasks on separate branches; rebase/merge through review before integrated verification. Follow AGENTS.md; start at current designated development head, never force-push or merge main without approval.

| ID | Priority / dependency | Deliverable | Proposed milestone |
| --- | --- | --- | --- |
| P0-A | P0 / none | Release evidence and optimized build gate | v0.2 |
| P0-B | P0 / none | Parser and authorization assurance | v0.2 |
| P0-C | P0 / none | External corpus curation and frozen evaluation | v0.3 |
| P0-D | P0 / A,B | Native private ingress and resource containment | v0.3 |
| P0-E | P0 / D | Multi-host failure and operational recovery | v0.3 |
| P0-F | P0 / A,C,D,E | Load, observability and pilot SLO evaluation | v0.4 |
| P1-G | P1 / A | Fixture-only static demo (independent, optional) | separate |
| P0-H | P0 / A–F | Release candidate verification and review | v1.0 candidate |

Versions are sequencing labels, not release promises. Do not batch all tasks into one agent context. For CI, use existing 4 build jobs and verified 8 GiB / 4 CPU envelope (app 7.5 GiB/3 CPU, database 512 MiB/1 CPU) when reproducing the current synthetic acceptance profile. Document actual enforced cgroups, host overhead and disk budget; do not mistake requested limits for enforced ones. Production capacity is a separately measured configuration. If cloud capabilities or data access are absent, implement/test what is possible, mark the remaining gate BLOCKED, and stop rather than repeatedly retrying or fabricating evidence.

### Current research priority (2026-12-13)

Following the P0-C pilot, prioritize [P0-C2 robust image copy retrieval research](IMAGE_COPY_RESEARCH_PLAN.md), starting with C2.1. P0-C benchmark tooling is accepted for progression; the external corpus and independent final validation gates remain BLOCKED. P0-B is deferred, not waived. C2 research does not authorize production integration, public exposure, or any relaxation of existing security and dataset constraints. All mandatory P0-H gates remain in force.

The research plan records the C2.1 and SSCD C2.2 development experiments, the C2.2b extreme degradation review, and the C2.2c quality-matched baseline and ambiguity audit. RDCD remains blocked pending checkpoint rights. [C2.2b evidence review](research/EXTREME_DEGRADATION_REVIEW.md) · [C2.2c evaluation integrity](research/EVALUATION_INTEGRITY_REVIEW.md)

C2.3 measured continuous DCT and spatial RGB independently. Extreme validation Recall@10 increased from 40/100 for pHash to 80/100 for DCT and 99/100 for RGB. Matched negative hits were 0/96, 1/96 and 3/96, respectively. The two candidates exceeded the 1% observed development screen. C2.3b executed [wavelet research](research/WAVELET_RESEARCH_PLAN.md) and [real-world dataset expansion preparation](research/REAL_WORLD_DATASET_PLAN.md) in parallel. C2.3c broadened the transformation study with 12 matched edits and made the four-source review queue resumable. Real-world evaluation awaits human-approved renditions. C2.4 measured luma, two pHash/RGB policies, and a bounded geometry subset. The tested hybrids failed the development screen. The private approved-cohort path is ready for staged execution. [C2.4 evidence](evidence/c2-4/README.md) [C2.3c evidence](evidence/c2-3c/README.md) Dataset expansion requires actual human approvals; preparation is not P0-C acceptance. Runtime integration stays deferred pending independent evaluation and approval. The production readiness gates still apply. [C2.3 research decision](research/CANDIDATE_EXPERIMENTS.md)

### P0-A — release evidence and build supply chain

Read `AGENTS.md`, `PLAN.md`, `docs/testing.md`, `docs/RELEASE_VERIFICATION.md`, `.github/workflows/verify.yml`; use release-verification and evidence-driven-review skills.

* Keep existing pinned actions, toolchain and database digest. The current Verify workflow builds debug binaries and runs heavy 10k smoke plus audit; optimized local evidence exists but there is no separate optimized artifact gate in that workflow. Add a bounded release-candidate workflow (manual/tag candidate trigger or equivalent, no automatic publishing) that builds the three optimized binaries and benchmark example with --locked, runs parser, grants, browser, reliability and benchmark checks against the actual optimized binaries as applicable. Verify the existing harness options rather than inventing flags.
* Preserve fast PR checks; consider path filtering only if required checks cannot be silently skipped. Keep failure artifacts even when tests fail. Record source SHA, Rust/PG/browser versions, cgroup limits, commands, exit codes, durations, dataset manifest hash, benchmark raw output and dependency advisory revision. Distinguish missing evidence from PASS. Avoid secrets in logs/artifacts.
* Define a release tarball layout (server, worker, parser, license/notices, install instructions, version/commit manifest), SHA-256 checksums, dependency SBOM (choose one reviewed SPDX or CycloneDX generator, verify coverage of runtime and native dependencies), and build provenance via GitHub artifact attestations if permissions permit. Keep write and OIDC permissions confined to the trusted release job; no privileged PR artifact signing. Verify attestation and checksum on a clean install; distinguish provenance from reproducible byte-identical builds. Do not claim reproducibility until two independent builds compare.
* Recheck RustSec and the three previously documented maintenance warnings against current advisory DB and resolved paths. Record risk rationale, owner and review trigger; don't suppress findings to make CI green. No broad dependency upgrades without a reproduced issue and compatibility evidence.

**Acceptance:** fresh fmt, strict Clippy, PostgreSQL workspace tests, debug and optimized locked builds, existing benchmark-gate tests; optimized smoke produces evidence tied to candidate SHA; install and smoke from packaged binaries on clean supported Linux; checksum and provenance verify or explicit BLOCKED; no unresolved applicable critical/high vulnerabilities and no concealed scan failures. Verify Actions by head SHA and actual job outcomes. No release/tag or main merge in this task.

### P0-B — security assurance, not a new security architecture

Read `crates/core/src/{lib,protocol,provenance,sandbox}.rs`, parser binary, `crates/server/src/{auth,cases,jobs,main,search}.rs`, runtime grants and current security scripts. Load parser-isolation-review and authorization-verification skills; add provenance-integrity-review only for affected assertions.

* Create an applicable OWASP ASVS 5.0.0 Level 2-oriented control matrix (not a compliance claim): file handling, input limits, authentication/session, object authorization, CSRF/origin, API credentials, configuration/communication, error handling and data protection. Enumerate actual routes, CLI operations, actors and resources. Map each applicable control to code and executable tests or a documented gap; explicitly justify N/A. Test anonymous, wrong role, unrelated admin, other case/member, clearance mismatch, revoked/expired session and worker, stale generation and malformed/duplicate credentials. Preserve documented bounded in-flight revocation semantics.
* Add small cargo-fuzz targets for actual image decode/fingerprint, EXIF/C2PA input and bounded protocol/evidence handling as appropriate; use generated or redistributable minimized seeds, pin compatible nightly/tool versions separately from stable production workspace. Instrumented in-process fuzz harness is not sandbox evidence; never route untrusted production requests through it. Keep process-level security-regression tests for the real isolated parser, including clean failure under timeout, cancellation, descriptor closure, malformed/truncated input and output caps. Check resource limits and fail-closed startup on supported kernels. Do not loosen seccomp to make fuzzing pass.
* Proposed budgets: 60 seconds/target in an opt-in smoke job, 15 minutes/target scheduled or manual; record actual execution count, corpus, sanitizer configuration, coverage where feasible and crashes. Minimize and regress each confirmed bug; no unresolved reproducible security-relevant crash, sanitizer finding or hang at release. Budget is not proof of absence.
* Verify aggregate resource containment under concurrent malformed/maximum-size uploads, stalled clients, full admission slots and worker parser failures; verify capacity returns after abort. Check env/FD inheritance, core dumps, secret redaction, no query-body retention and offline C2PA no-network contract. Keep trust-anchor policy explicit; a valid credential is not factual truth. Treat worker/DB operator as trusted per threat model.
* Prioritize actual defects with minimal targeted fixes. Provide responsible disclosure instructions (SECURITY.md or existing equivalent), supported versions and reporting channel; maintainer confirms contact before publishing.

**Acceptance:** complete route/control matrix with evidence; new negative tests reproduce and prevent any confirmed fixes; current security-regression.py and workspace tests pass on debug/release as appropriate; fuzz execution and findings reported honestly; no unresolved release-blocking security issues; retained sandbox/authorization semantics; no secret-bearing artifacts.

### P0-C — external image-quality gate (parallel critical path)

Use benchmark-integrity skill; read `scripts/stage-nga.py`, `crates/server/examples/benchmark.rs`, `crates/server/src/search.rs`, `scripts/verify-benchmarks.py`, dataset docs and all reviewed manifests.

* Extend the existing pinned NGA Open Access review pipeline first. If it lacks suitable variety, stage separately reviewed CC0/public-domain material from Smithsonian or Art Institute of Chicago using documented APIs/exports, fixed endpoints, respect rate limits and terms. Previous AIC live access received HTTP 403: don't bypass it; use approved staged data or mark blocked. No broad scraping, biometric/person images or arbitrary URL fetchers. A collection license is not proof of item eligibility.
* Curate **10,000 distinct SHA-256 indexed assets** and record source ID, rights URL, source URL, revision, rendition, SHA-256, review reference and explicit non-person approval. Manual review is an actual gate; generated contact sheets facilitate review but don't constitute approval. Exclude ambiguous rights, people and apparent duplicate work groups. Keep original bytes outside Git; commit only compact permitted metadata/review logs and reproducible staging code.
* Freeze split by underlying work/source family before tuning; exact duplicates and near variants of the same work cannot leak into negatives or between tuning and final held-out sets. Preserve the existing 1k pilot as historical/tuning data. Include varied permitted non-person objects, textures, artwork, backgrounds and hard negatives; record sampling strategy and per-stratum counts. Target at least 300 independent negative work groups, preferably 1,000, and at least 100 distinct positive source groups per mandatory transform (proposed sample targets). Store seed and manifests with hashes before validation. Do not tune cutoff 5 on the final holdout; if changed, reserve a new untouched validation split.
* Mandatory existing gates: exact Recall@1 100%, near Recall@10 >=90% for resize/recompression, observed negative-query match fraction <=1%, search p95 <=250 ms and full-query p95 <=3 s. Report resize, JPEG recompression and their combination separately. Crop, overlay, screenshot, rotation and extreme edits are exploratory, with failure examples and no promised recall. Report per-stratum counts, exact one-sided 95% binomial upper bound for negative-query matches when independent sampling is defensible, positive recall uncertainty, and limitations. Zero matches in 96 negatives gives an upper bound of about 3.07%; 0/300 gives about 0.994%. A proposed additional gate for generalizing to the sampled distribution is upper bound <=1%; if nonzero errors, larger sample may be necessary. Neither establishes internet-wide accuracy.
* Existing verifier is synthetic-specific (fixed denominators and HTTP checks). Add a separate explicit external mode or validator with denominator/manifest/metric validation, fail-closed missing/NaN fields, no dropping failures, boundary tests, raw per-query results with non-sensitive IDs and exact index count. Exercise production SQL and authenticated HTTP; distinguish search-only from decode/HTTP. Use optimized binaries, documented hardware, fresh DB and same limits for comparisons. Do not introduce ANN/SSCD unless a separately approved experiment proves pHash fails the supported workload; no algorithm change merely to make synthetic metrics look better.

**Acceptance:** approved manifests with 10k distinct indexed assets, separate >=300 final negative groups, mandatory positive and latency gates passed, uncertainty and all failed queries reported, replay command and raw artifacts tied to exact revision; otherwise BLOCKED. Synthetic 10k cannot substitute. If curation exceeds available time, commit tooling and a truthful progress count, not fictitious review records.

### P0-D — native private deployment and edge

Read `docs/deployment.md`, `docs/threat-model.md`, `deploy/runtime-grants.sql`, `crates/server/src/main.rs`. Use smallest relevant repo skills.

* Provide one documented reference deployment on supported x86-64 Linux: native release binaries, dedicated unprivileged service/worker accounts, PostgreSQL on private interface, reverse proxy with verified TLS. Add small systemd templates and one reverse-proxy example (choose a maintained proxy and pin tested version). Avoid mandatory containers. Use immutable executable paths, restricted credentials and files, least privileges, NoNewPrivileges, core-dump prohibition and tested cgroup memory/CPU/task budgets. Verify systemd restrictions are compatible with parser self-check and child processes; don't disable core isolation.
* Keep server bound to numeric loopback; edge must protect /internal/v1/* using authorized worker network/identity policy in addition to application credentials, cap bodies at 10 MiB plus documented multipart overhead, bound header/body/connection timeouts and per-client rate limits; reject ambiguous origin and forwarded identity; never trust arbitrary X-Forwarded-For. Account for shared socket-peer login budget (18/min) behind proxy; test legitimate two-client behavior before changing limiter semantics. Test proxy buffering versus five-second app upload deadline. Public routes and private worker ingress must not accidentally overlap; no public deployment.
* Validate trusted certificates, hostname, untrusted CA, expired certificate, HTTP downgrade, unauthorized worker network, oversized/stalled/malformed uploads, proxy header spoofing, log redaction and database TLS for remote transport. Document credential rotation, revocation, trust-bundle sync, maintenance/runtime role boundaries, stop/start order and upgrade/rollback constraints. Use staging CA and synthetic fixtures only.

**Acceptance:** actual service and proxy configuration checks; successful authenticated investigation and worker run over verified TLS; negative edge tests; effective grants and cgroup limits evidenced; no query bytes/tokens/case notes in logs; clean restart. If systemd/network privileges are unavailable, provide tested subset and mark actual ingress gate BLOCKED. No claim that loopback TLS proves remote production.

### P0-E — multi-host correctness and disaster recovery

Read `docs/distributed.md`, `docs/reliability.md`, `crates/server/src/jobs.rs`, migrations and `scripts/reliability-smoke.py`. Use distributed-correctness and fault-injection skills.

* Reuse existing 17 scenarios; don't duplicate harnesses. Require distinct actual hosts/VMs for coordinator and at least two individually credentialed workers with independently faultable network paths, plus PostgreSQL (may share coordinator host in small profile). Record topology, clock source, versions, TLS, database durability settings and actual faults. Local namespaces or network proxies useful for PR regression but not proof of multi-host.
* Extend matrix: response loss before/after durable commit; coordinator restart during writes; worker disconnect beyond 20s lease and delayed old completion after takeover; asymmetric partition, latency, loss, concurrent claims, revoked token and deleted source, primary restart, disk-full/DB unavailable, attempts exhausted and redrive. Use controlled disposable fixtures only. Assert acknowledged non-deleted work survives within stated durability model, stale/foreign generations never mutate observations, accepted retry is idempotent, transactional audit/index/job state agrees, capacity bounds (256 jobs/128 MiB) remain, and no recovery claim when no eligible poller or attempts remain. Record attempt count and recovery time; avoid promises of exactly-once delivery.
* Backup profile: propose RPO <=15 min and RTO <=60 min for small private deployment, not an achieved SLA. Choose PostgreSQL native base backup + WAL archiving/PITR or other method that demonstrably meets RPO, retain encrypted backups outside primary failure domain, test actual restore into separate isolated instance with integrity/role/grants checks. Exercise backup under activity and point-in-time recovery using known transaction markers. Logical backup alone cannot establish 15-minute RPO unless scheduling and loss bound are proven.
* Before restored service accepts traffic, reconcile source deletes, credential revocations, sessions and expired/in-flight jobs against independently protected operational records, or fail closed and rotate/revoke all affected credentials and reapprove sources. Test that old credentials and deleted data do not silently regain access. Document unavoidable loss scenarios, retention/deletion semantics, monitoring for missing WAL, recovery and rollback. PostgreSQL single primary remains explicit; no HA claim or new consensus protocol.

**Acceptance:** reproducible independent-host matrix and raw timelines, invariants verified, actual restore measured within approved objectives (or gate FAIL/BLOCKED), credentials/deletes reconciled, no silent loss of acknowledged work outside declared RPO/failure model. Actual infrastructure requires owner resources; don't rent VPS or modify unrelated hosts.

### P0-F — observability, load and private pilot

Use benchmark-integrity and evidence-driven-review. Prefer existing structured logs, bounded metrics and health probes; add a small scrape-compatible endpoint only if needed, restricted to operators. No mandatory external monitoring stack.

* Define SLIs: valid authenticated investigation success, successful query latency including decode, job completion and oldest pending age, stale rejection, failed attempts, parser timeout/rejection, admission 429/408, DB readiness and pool pressure, backup freshness. Use bounded route/outcome labels only; no user IDs, source URLs, tokens, digests, query data or notes as labels/log content. Distinguish expected invalid inputs/denials, saturation and internal failures; report all denominators.
* Proposed pilot envelope (maintainer approval): 10k authorized images, two workers, 8 GiB/4 CPU test budget, steady 1 valid investigation/s with mixed exact/near/negative queries and concurrent ingest; characterize 1, 2, 4 concurrent clients then ramp to measured saturation. No GPU. Warm up, then 30-minute load and 2-hour soak if runner supports; record achieved offered/completed rates, p50/p95/p99, errors, 429s, timeouts, RSS/cgroup peak, CPU, disk, queue age, pool and open descriptors. Check no unbounded growth and backlog drains within measured documented bound after load stops; preserve parser isolation.
* Proposed SLO for supported pilot: >=99.5% eligible valid requests successful, >=95% <=3 seconds end-to-end, search p95 <=250 ms, no unexpected 5xx under declared steady envelope. Report overload separately including all rejected requests; enforce backpressure rather than hiding them. Define eligible numerator/denominator and timeout handling before run. A short soak does not prove monthly availability; use 30-day pilot observation if owner later approves live operation. Keep SLOs distinct from current plan's hard correctness gates.
* Write runbook for saturation, parser failures, expired/failed leases, database down, trust policy change, leaked credential, backup failure, incident isolation and restore. Keep audit as transactional application history, not tamper-proof evidence; database owners can alter it. Document practical retention and access, operator responsibilities, and test log rotation/retention on synthetic data.

**Acceptance:** reproducible load script and raw data for declared environment, target envelope passes or measured bottleneck with minimal remediation, no secret retention or unbounded resource leak, alert/runbook exercises with synthetic incident evidence. Do not raise advertised capacity based on untested extrapolation.

### P1-G — static portfolio demo (optional, no VPS needed for generation)

Create an offline, fixture-only demo using generated or approved non-person fixtures and precomputed report examples. Static export, local CSS/HTML, no React, external scripts, live upload, database, login, case or worker endpoints. Show exact and near-match limitations and C2PA state honestly. Validate links, responsive layout, accessibility, CSP if host supports it and absence of network calls/real secrets. A static demo may be hosted separately after explicit approval; it must not imply the live service is production-ready. No hosting changes in this plan.

### P0-H — integrated candidate / release decision

Use release-verification and independent evidence-driven-review skills. Freeze exact candidate SHA, rerun required tests and evaluate evidence from A–F; any earlier result is historical unless the tested runtime/tooling is shown identical and accepted as such. Independent reviewer not responsible for implementation reviews actual diff, architecture, security findings, failure evidence and documented trust assumptions. Require no unresolved applicable critical/high issues or mandatory failed/unverified gates. Track medium risks, maintenance warnings, owners and review deadlines. Do not call AI-only review an independent professional certification.

| Exposure tier | Required gate |
| --- | --- |
| Local portfolio | Existing MVP acceptance; fresh release smoke for new candidate |
| Static fixture demo | G + explicit content/hosting approval |
| Private production pilot | A–F evidence, integrated review, declared environment and explicit maintainer approval |
| Public live investigation | All private gates plus public-specific abuse, operational staffing, privacy/retention, exposure review and explicit approval; not authorized by this plan |

A private pilot can be technically supported without HA if its operator accepts the single-primary risk and recovery objectives. General production-readiness claims remain NO-GO until scope and evidence match. Stable API, migration and rollback policy, versioned evidence/fingerprint compatibility and install/upgrade tests are required for a v1.0 candidate. Never publish/tag/merge main without explicit approval.

## 3. Agent handoff contract

For each task, use this prompt skeleton (replace ID only and include current head):

> Implement only task P0-X/P1-G in docs/PRODUCTION_READINESS_PLAN.md. Read AGENTS.md, PLAN.md and listed existing code/docs; manually load the smallest relevant repository skills if native discovery is unavailable. Compare the current HEAD with the plan baseline. Preserve scope and existing work; inspect current harness before changing it. Reproduce findings before fixes, add regression tests and run the relevant verification commands. No broad refactors, no new dependencies without justification, no new services unless explicitly in scope. If a requirement needs external infrastructure, access or actual human dataset review, mark it BLOCKED with exact prerequisite; do not invent results. Update existing evidence docs only with actual revision-specific results. Commit coherent verified work, push to the designated development/task branch, verify remote SHA, and report changed files, commands/exit codes, evidence URLs, risks and next gate. Do not merge main, tag, deploy publicly or run unrelated tasks.

Per-task evidence record: candidate SHA, environment, commands and exit codes, actual raw artifact locations (persistent where possible), observed vs target metrics, PASS/FAIL/BLOCKED/NOT RUN per gate, findings and limitations. Test count/LOC alone is not a quality metric. Preserve old evidence and link new sections rather than creating redundant audit reports. Do not claim a failed check is flaky without reproduction or root-cause evidence.

## 4. Research basis and decisions

External references reviewed for this plan (2026-12-13). These motivate test design; no certification or third-party endorsement is implied.

* [OWASP ASVS 5.0.0](https://github.com/OWASP/ASVS/blob/master/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.flat.json) — map relevant controls rather than claiming blanket compliance.
* [Rust Fuzz Book: cargo-fuzz](https://rust-fuzz.github.io/book/cargo-fuzz.html) — libFuzzer and sanitizer-backed targets; keep harness and production isolation separate.
* [PostgreSQL 16 SELECT](https://www.postgresql.org/docs/16/sql-select.html) — SKIP LOCKED is appropriate for competing queue consumers, not a consistent general query view. Keep transaction/fencing design.
* [PostgreSQL 16 PITR](https://www.postgresql.org/docs/16/continuous-archiving.html) — base backup and continuous WAL recovery support measurable recovery objectives; test restore.
* [NGA Open Access](https://www.nga.gov/artworks/free-images-and-open-access), [Smithsonian developer tools](https://www.si.edu/openaccess/devtools), [AIC API](https://api.artic.edu/docs/) — candidate sources, item-level rights and non-person review required.
* [NIST exact binomial limits](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm) — for zero events, one-sided upper bound = 1 - 0.05^(1/n), conditional on independent Bernoulli sampling. Report limitations of curated samples.
* [C2PA explainer](https://spec.c2pa.org/specifications/specifications/2.4/explainer/Explainer.html) — provenance/trust does not settle truth; retain offline limitations.
* [systemd.exec](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec) — native service restrictions; validate interaction with existing parser and supported kernel.
* [Google SRE Workbook: implementing SLOs](https://sre.google/workbook/implementing-slos/) — explicit SLIs and target envelopes; short tests are not availability history.
* [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use) and [build provenance action](https://github.com/actions/attest-build-provenance) — full-SHA pins, least privilege and artifact-digest attestations.
* [SSCD research](https://arxiv.org/abs/2202.10261) — later comparison only if measured pHash gaps justify it; no external benchmark dataset ingestion without item-level rights and non-person review.

## 5. Maintainer decisions still needed

Confirm target deployment (private operator pilot first), approved RPO/RTO/SLO and resource envelope, human review capacity for external corpus, actual multi-host test infrastructure, security disclosure channel, and whether a static demo should be published. No actual VPS, dataset download, release publication, production traffic or runtime implementation was authorized by this planning commit. Keep unresolved approvals and infrastructure gaps visible rather than converting them to PASS.
