# Dokslifernia security audit

## Executive summary

The audit started from `c41301d943f64c5b32a03cc16b83fa69c50cbf1c` on
`feat/dokslifernia-mvp`. That commit adds repository skills to the
application at `6306344ff00b03069451645a1f71df2498c89ec5`. The remediated
implementation and verification code end at `c952fcf0b85fa98c4263d222b65cb853e6e780e0`. This
report is a subsequent documentation commit. Its findings and measurements are
historical. The [release verification](RELEASE_VERIFICATION.md) gives the
current gate results and disposition of follow-up findings 20–23.

Two defects reproduced against the baseline. A rotated session could
survive a successful sign-in that replaced its original cookie. A sandboxed
parser could survive the death of its launching worker. The audit also
confirmed broad database update rights on worker credential columns and
ambiguous handling of repeated credential headers. The fixes preserve the
Rust, Axum, PostgreSQL and local HTMX architecture and the existing lease
and retry policy.

| Severity | Confirmed | Disposition |
| --- | ---: | --- |
| Critical or high | 0 | No finding at those severities established within the reviewed scope. |
| Medium | 1 | Session-family replacement fixed. |
| Low | 3 | Parser lifecycle, effective database grants, and request credential handling fixed. |

A disposable private demonstration with reviewed fixtures and provisioned
accounts is supported by the local test evidence below. A remotely
accessible private deployment additionally needs its own verified TLS,
ingress, database credentials and trust bundle. Public deployment remains
blocked on production-edge validation, including shared-proxy rate-limit
fairness, resource and connection limits, protected internal routes and
an operational restore drill. The 10,000-image authorized external dataset
gate remains incomplete. The current reviewed external index has 1,000
images. The synthetic 10,000-image workload addresses capacity and fixture
correctness. Public exposure requires explicit approval.

## Scope and method

The review traced HTTP and CLI entry points through extractors, policy,
subprocesses and SQL transactions, including their error and cancellation
paths. It covered the first-party Rust crates and examples, unsafe and
process boundaries, PostgreSQL migrations and active privileges, Askama,
vendored HTMX and browser glue, deployment configuration, verification and
dataset scripts, the lockfile and GitHub Actions. Findings required a
reachable path and an observable contract violation. Test inputs were
synthetic and infrastructure was disposable. Prior measurements are
historical evidence. No external scanning service received source code,
secrets or test evidence.

| Surface | Assets and actors | Boundary and invariant |
| --- | --- | --- |
| Browser and API | Passwords, session and CSRF values, private cases, ephemeral query images and reports | Public forms and probes have explicit routes. Protected operations require a live human session. Mutations require exact Origin and an applicable CSRF token. Role, clearance and case relationship govern access. |
| Parser | Untrusted JPEG/PNG, EXIF and C2PA bytes. Trusted executable and optional local anchor bundle | Dedicated Linux child, clean environment, isolated stdio, resource limits and syscall filtering before input. The parent binds the result to the original bytes. |
| Worker API | Per-worker bearer, available job bytes and result evidence | Separate human and machine credentials. A worker claims one active job and can renew or finish only its current assignment. The coordinator checks input digest and evidence shape. Worker computation is trusted. |
| PostgreSQL | Password hashes, session and machine digests, case notes, audit events, catalog, observations and durable queue | Only the coordinator and maintenance have SQL access. Runtime grants restrict SQL operations. Application code enforces resource permissions. Source deletion and completion serialize. |
| Maintenance and ingestion | Authorized review manifests, staged files, credentials and backups | Privileged CLI on trusted staging. Per-item review and digest validation precede admission. A backup contains the data present at snapshot time. |
| Deployment and supply chain | TLS termination, proxy policy, service accounts, packaged binaries, CI artifacts | Loopback app listener. Trusted edge and service configuration. CI uses synthetic inputs and a read-scoped GitHub token. |

## Route-level authorization

`main.rs` composes the explicit routes in `auth.rs`, `cases.rs` and
`jobs.rs`. `HEAD` follows Axum's GET policy. Unmatched paths and
unsupported methods have no handler. Valid-but-unauthorized case IDs and
missing case IDs both return 404. Extractor errors can precede a resource
decision on malformed requests. Human mutations below require exact
Origin. The form or header CSRF check is listed explicitly.

| Method and path | Required actor and checks | Effect or evidence |
| --- | --- | --- |
| GET `/` | Public login page, authenticated home with live cookie | Only the authenticated page contains a session CSRF token. |
| GET `/health` and `/ready` | Public probes | Liveness and bounded database readiness status. No application data. |
| GET `/assets/app.css`, `/assets/app.js`, `/assets/htmx.min.js` | Public | Fixed embedded assets. No dynamic path lookup. |
| POST `/login` | Password for enabled account, exact Origin, bounded admission | New session and login event, or generic denial for valid-format bad credentials. |
| POST `/logout` | Human cookie plus form CSRF | Revokes the current family and expires the browser cookie. |
| POST `/api/session/rotate` | Human cookie plus header CSRF | Revokes the old token and replaces both token and CSRF value within the original absolute life. |
| POST `/api/admin/workers/{id}/revoke` | Human admin plus header CSRF | Revokes the selected worker identity and records the actor. An operator is denied. |
| POST `/api/investigate` | Human operator or admin plus header CSRF | One image in bounded multipart, then JSON report and content-free audit event. |
| POST `/investigate` | Human operator or admin plus first multipart field CSRF | Same query policy, with a full or partial HTML report. |
| GET `/api/cases` | Human, adequate clearance and owner or member per row | At most 100 permitted entries. Notes omitted. |
| POST `/api/cases` | Human and header CSRF, sensitivity within clearance | Creator becomes owner. Creation and audit commit together. |
| GET `/api/cases/{id}` | Human with clearance, owner or viewer/editor member | Notes and record, with a read event. An unrelated admin receives the same denial as an unrelated operator. |
| PATCH `/api/cases/{id}` | Human with clearance, owner or editor, header CSRF | Case row locked across the relationship check, edit and audit. |
| DELETE `/api/cases/{id}` | Human owner with clearance and header CSRF | Deletes case and membership rows with an audit event. |
| PUT `/api/cases/{id}/members/{account}` | Human owner with clearance and header CSRF. Target must be distinct, enabled and have adequate clearance | Grants viewer or editor on this case. No global role changes. |
| DELETE `/api/cases/{id}/members/{account}` | Human owner with clearance and header CSRF | Revokes only the selected relationship. |
| POST `/internal/v1/claim` | One live worker bearer. Human cookie confers no access | Returns an existing active assignment or claims an eligible job from an authorized source. |
| POST `/internal/v1/jobs/{id}/{generation}/renew` | Worker bearer, current owner and generation, authorized source and unexpired lease | Renews by at most the configured horizon, subject to the 120-second absolute cap. |
| POST `/internal/v1/jobs/{id}/{generation}/finish` | Worker bearer and matching owner, generation and source. New completions require live lease | Validates evidence, commits atomically or acknowledges exact-generation replay. Foreign, stale and deleted assignments receive 409. |

| CLI operation | Authorization boundary |
| --- | --- |
| `migrate` | Database owner or migration role with schema DDL rights. |
| `create-account`, `disable-account` | Maintenance DB login with account write rights. Fixed roles and clearance values. Disable revokes sessions under the same account lock as issuance. |
| `create-worker` | Maintenance login with worker INSERT. Credential emitted once. |
| `revoke-worker` | SQL login allowed to update revocation and insert audit rows. The serving role has these powers to implement the admin HTTP route. |
| `import` | Maintenance staging plus source and job INSERT. Commits one entry at a time subject to queue capacity. |
| `refresh-perceptual`, `redrive-job` | Explicit check for source DELETE privilege, appropriate job writes, authorized source, generation/digest checks and queue capacity. |
| `delete-source` | SQL deletion privileges. Shared assets survive if another observation remains. |

Authentication uses salted Argon2id with the locked crate defaults
(19,456 KiB, two iterations, parallelism one). A valid-format unknown or
disabled username uses a dummy Argon2id hash. Malformed credentials are
rejected earlier. Source review found no distinct error path for an
unknown account versus a wrong password for a normally provisioned
account. No statistical timing study was run. The opaque human token and
CSRF token each use 32 OS-random bytes. Only the bearer digest and the
server-side CSRF value are stored. The `__Host-` cookie is host-only,
Secure, HttpOnly and SameSite Strict, with 30-minute idle and eight-hour
absolute expiration checked in PostgreSQL. A cookie already authenticated
on an in-flight request confers permission for that request within its
deadline. Case reads use a statement snapshot. Case writes lock the
parent row across membership changes and edits. A membership row granted
around an account disable confers no continuing access to the disabled
account because session admission checks current account state.

Login admission caps the process at one active Argon2 operation, 24
attempts per minute globally, six by submitted username and 18 by direct
peer IP. Investigation admits one concurrent analysis, 60 per minute
globally and 24 per account. Per-key denials and busy slots preserve
unrelated quotas. These are local fixed windows. All browser clients
behind one proxy share the app's TCP peer budget. No request-supplied
forwarded header is trusted. Instrumented measurements at a real edge
are still needed for fairness and slow or concurrent client traffic.

## Confirmed findings

### DOK-01 — Concurrent rotation survived sign-in replacement

**Medium, high confidence, CWE-613.** Baseline
[`auth.rs` lines 410–422](https://github.com/mysticdan/dokslifernia/blob/c41301d/crates/server/src/auth.rs#L410-L422)
revoked only the submitted token during successful sign-in. A rotation
that acquired the account lock first put the replacement in the same
family and revoked the submitted token. Sign-in then issued a new family
without revoking the surviving replacement. The same flaw applied when
signing into another account because the login locked only the new
account. A valid session and a successful concurrent sign-in are required.
The demonstrated impact is incomplete revocation of the replaced family
and continuing access by anyone who holds its rotated token.

The PostgreSQL regression used two accounts and two transactions.
Against baseline helpers, it failed with the rotated token still live
after sign-in (exit 101). The fix snapshots the presented live family
before password verification, acquires both advisory keys in deterministic
order, and revokes the family in the issuance transaction. The regression
passed with the old and rotated tokens denied, the new account issued a
session, and a separate login unaffected. Requests already authorized
continue to follow the documented in-flight semantics. Fix `18d5573`.

### DOK-02 — Hard worker death left an active parser behind

**Low, high confidence, CWE-772.** Baseline
[`sandbox.rs` lines 52–67 and 79–115](https://github.com/mysticdan/dokslifernia/blob/c41301d/crates/core/src/sandbox.rs#L52-L115)
relied on Tokio's child destructor. SIGKILL does not run that destructor.
A stopped or resource-blocked parser could outlive its parent. In the
controlled fixture, the harness found a real parser with its own seccomp
filter, stopped it, killed the worker and observed that its pidfd stayed
unready for two seconds on baseline (exit 1). This demonstrates process
lifetime leakage. Seccomp and rlimits continued to apply.

The Linux launch hook registers `PR_SET_PDEATHSIG` with SIGKILL before
exec and checks that the parent is still present. Normal timeout and
cancellation retain kill-on-drop and Tokio's reaping path. Startup
self-check uses null standard descriptors and harmless invalid-argument
probes for the process-creation and exec denials. The fixed test observed
parser exit within two seconds and generation 2 committed exactly one
observation. The parent-death signal is tied to the launching Linux
thread. A terminated child is adopted after parent death, and the adopting
process must reap it. Cloud PID 1 left an exited child as a zombie during
this test, with no running parser. Fix `c4cd692`.

### DOK-03 — Runtime role could change worker credential material

**Low, high confidence, CWE-250.** Baseline
[`runtime-grants.sql` lines 4–12](https://github.com/mysticdan/dokslifernia/blob/c41301d/deploy/runtime-grants.sql#L4-L12)
granted table-level worker UPDATE. A PostgreSQL privilege check on a
freshly provisioned baseline role returned true for UPDATE of both
`token_hash` and `expires_at`. Access to the serving SQL principal or
equivalent SQL execution was a prerequisite. No HTTP path to either
column write was found.

Reapplying the script revokes that table grant and grants only
`last_seen_at` and `revoked_at` updates within one transaction. Effective
privilege checks returned false for digest and expiry and true for the two
required timestamps. Runtime claims and completions ran under this
role. SQL privileges elsewhere in the serving role remain broad enough
to implement the app, so theft of the runtime database credentials has
substantial residual impact. Fix `094b1e1`.

### DOK-04 — Ambiguous credential header handling

**Low, high confidence, CWE-20.** The baseline selected the first
[`Authorization` header in `jobs.rs`](https://github.com/mysticdan/dokslifernia/blob/c41301d/crates/server/src/jobs.rs#L36-L54)
and first
[`X-CSRF-Token` header in `auth.rs`](https://github.com/mysticdan/dokslifernia/blob/c41301d/crates/server/src/auth.rs#L533-L540).
Cookie extraction silently skipped headers it could not decode.
Accepting an ambiguous request risks disagreement with a normalizing
intermediary. A valid credential was still required by the application.
No cross-identity bypass was demonstrated.

The extractors now reject ambiguous bearer and CSRF values. Cookie
extraction fails on non-text Cookie headers and retains its duplicate
session-cookie rejection. The route tests check HTTP 401 and an untouched
job on duplicate worker authorization, and HTTP 403 with the original
session still live on duplicate CSRF. Fixes `18d5573` and `4558610`.

## Parser, provenance and privacy

The HTTP investigation, distributed worker and redrive path hand raw
bytes to the supervised parser. Ingestion and staging read and hash files
without decoding untrusted media. The benchmark generator and test-only
fixtures call image APIs in-process with trusted inputs.

- The production parser closes descriptors above 2 with `close_range`,
  sets `RLIMIT_AS` to 512 MiB, CPU to 2 seconds, CORE and FSIZE to zero and
  NOFILE to 16, and sets `PR_SET_NO_NEW_PRIVS`. The seccompiler filter
  checks the current architecture and allows a fixed syscall set. File
  open, socket, process creation and exec are excluded. Linux startup
  errors fail the check before the server binds or the worker polls.
- Trusted configuration chooses the executable and optional UTF-8 PEM
  bundle (up to 64 KiB). The parent clears the inherited environment and
  passes only that bundle where configured. Service installation must
  protect both paths and their directories against replacement. This
  boundary relies on the kernel, process launcher, installed binary and
  deployment UID configuration. Alternate Linux architectures were
  outside the tested platform.
- Input is capped at 10 MiB, dimensions at 8,192 per axis and 20 million
  pixels, with a decoder allocation bound of 128 MiB. The child process
  limit also covers allocations outside the decoder. The parent enforces
  a three-second wall deadline and 32 KiB output. It checks exit status,
  JSON decoding, diagnostic bounds and the digest of the original bytes.
  Deadline cancellation was verified to reap the child. The real-process
  kill test verified exit with the parent gone.
- The pinned C2PA 0.92.7 `store_io.rs` guards remote manifests with a
  compile-time feature left disabled here. The app also explicitly
  disables remote manifest and online OCSP settings. `Settings::with_value`
  deserializes and validates supplied anchors, with settings failures
  reported as indeterminate. The tests cover absent claims, valid
  signatures, trusted results with a synthetic test allowlist, invalid
  signatures and asset binding, and a remote-only claim. A signed image
  also passed through the production child. The test allowlist is separate
  from validation of a deployment's trust bundle. Live revocation and
  support beyond the pinned implementation were outside this evidence.
- SHA-256 identifies the inspected bytes. Perceptual similarity uses the
  current orientation-normalized fingerprint and a distance cutoff of
  five. Low-information or unclassified legacy entries remain exact-only.
  Ranking filters on authorized observations and caps expansion per asset.
  The report has separate fields for observation time, publication claims
  and local C2PA status. Every HTTP query in the benchmark preserved
  `factual_authenticity: undetermined`.
- Evidence includes only allowlisted EXIF fields with bounded values.
  The query path keeps raw image bytes and report data in memory, and
  audit rows omit the image, hash, case note and report. The browser can
  intentionally download its own report. Case notes and indexed evidence
  persist. Databases, backups, host dumps and user exports have their own
  retention and access requirements.

## Distributed and database invariants

| Operation | Authorization and commit boundary | Validation |
| --- | --- | --- |
| Admit, refresh or redrive | Serialize capacity checks and enqueue with advisory key `(2746,1)`. Acknowledgment follows durable commit. Redrive binds the original digest, state and failed generation. | Collection tests, concurrent maintenance, exact 128 MiB capacity, crash persistence. |
| Claim | Worker-row update serializes per identity and revocation. `SKIP LOCKED` and the claim transaction advance generation and attempts, then expose bytes. | Concurrent claims, lost claim reply, separate worker lease takeover. |
| Renew | Authenticated owner and generation and live lease, with database clock and hard cap relative to claim time. | Direct routing tests for success, foreign worker, wrong generation, near-cap renewal and expired lease. |
| Finish | Worker lock, shared source-deletion lock `(2746,2)`, job row lock, owner and generation, digest, evidence shape and expiry check at final update. Index, observation, audit and terminal state commit together. | Wrong digest, stale and foreign completion, transaction rollback, coordinator kill with uncommitted writes, lost reply replay. |
| Delete or revoke | Deletion acquires capacity lock then exclusive source-deletion lock. Worker disable serializes with active authenticated worker transactions on the worker row. | Delayed completion after source deletion, revoked worker HTTP 401, one observation after takeover. |

Worker tokens contain two random v4 UUIDs (244 random bits), expire in
30 days and are stored as SHA-256 digests. The worker receives only its
bearer and validated coordinator origin. Reqwest disables environmental
proxies and redirects. HTTPS uses certificate and hostname checking, with
optional additional roots. HTTP is restricted to numeric loopback.
Assignments travel over that connection, and successful submitted
evidence must match the recorded digest. A worker can still fabricate
apparently valid evidence for bytes in its assignment. Revocation and
generation fencing enforce ownership and state transitions. They leave
computation and operator behavior as trust assumptions.

PostgreSQL 16.16 used Read Committed with `fsync` and
`synchronous_commit` enabled. Runtime queries bind input values. The SQL
identifiers in the grants file are quoted by psql. The runtime role
inserts audit events without SELECT, UPDATE, DELETE or TRUNCATE permission
on that table. Audit events are transactional application history.
Anyone controlling the coordinator SQL role can submit misleading audit
events and access case rows. PostgreSQL owners and superusers can rewrite
database history. There is no database RLS or independent tamper-evident
log. The roles also share a primary and its durability assumptions.

Logical backup and restore were tested against a second disposable
instance. Files from production backup systems deserve restricted access
and retention because they contain case notes, credential hashes, audit
rows and possibly pending payloads. An old backup can restore revoked
credentials or deleted data. A restore to production needs a deployment
procedure for reconciling deletes and revocations and reapplying runtime
grants. Takeover remains conditional on a healthy poller, capacity, and
remaining attempts. Loss of primary storage or a multi-host outage has
separate liveness and recovery implications.

## Web, operations and supply chain

- Askama escapes evidence, case API responses use JSON, and the report
  inserts a pre-rendered escaped fragment. Export creates a JSON Blob
  from a textarea. HTMX evaluation, script tags and history caching are
  disabled. Inline script and style sources are excluded by CSP. All
  routed responses use `no-store`, `nosniff`, same-origin referrer
  policy and denied framing via CSP. The XSS fixture and both HTTP
  report representations passed.
- The app accepts one image in multipart with bounded CSRF and body size,
  no request decompression layer, bounded worker and case JSON, a
  15-second handler deadline and an eight-connection database pool.
  Authenticated clients can still compete for the single parser slot
  and shared process budgets. Proxy request-header/body deadlines and
  connection and concurrency limits are separate deployment controls.
- Reviewed source URLs are displayed as text. The request path performs no
  arbitrary URL fetch, and the worker validates its configured base
  origin. The reviewed NGA staging script uses a fixed endpoint, validates
  IDs and digests and rejects redirects. It runs outside serving. Trusted
  maintenance staging is required for the check-to-open path boundary.
- No credentials travel in application URLs. Service DB and worker
  credentials supplied through environment variables require restricted
  service accounts, process visibility and logging. The worker creation
  command prints the credential once. SQLx operational logs can carry raw
  database error text, so production log access and SQL statement/bind
  logging settings require review. The test DB used `log_statement=none`.
  TLS configuration, HSTS, edge log redaction, admin/internal route
  network restrictions and database TLS are deployment gates.
- Cargo uses a pinned Rust toolchain and a committed lockfile. The
  workflow has `contents: read`, uses full SHAs for both GitHub Actions,
  a digest-pinned PostgreSQL image and the locked version of cargo-audit.
  The jobs run on hosted runners under push and ordinary pull request
  events. Their code and dependencies execute in CI. Keep secrets and
  real evidence out of these jobs and the synthetic benchmark artifact.
  Artifact access and retention follow the repository's GitHub settings,
  which were outside this review.

### Accepted risks and remaining hypotheses

Trusted coordinator, database, maintenance writers, parser installation
and worker computation are intentional trust assumptions. Query reports
are not a truth determination. A malicious kernel, compromised service
UID, credential theft, snapshot rollback, private-network abuse and
exhaustion of proxy admission are environment-dependent risks. No
application-level admin bypass of private cases, SQL injection,
browser XSS or request-controlled SSRF was established in the traced
paths or fixtures. This is a scoped result. Statistical enumeration
timing, alternate kernels/architectures, adversarial full-corpus parsing,
  public-edge fairness and real cross-host packet/TLS partitions were
outside the completed tests.

## Skill usage record

The executor skill listing was empty and the cloud listing did not
provide the repository pack. The skills below were manually read from
`.agents/skills/<name>/SKILL.md` after the branch fast-forward. No native
activation was observed and no additional tooling was installed.

| Skill | Workstream and procedure | Evidence and limits |
| --- | --- | --- |
| evidence-driven-review | All streams. Trace entry points, state changes and disconfirm candidates before classifying. | Surface and finding registers, with historical results separate from fresh ones. |
| authorization-verification | A and C. Derive the route matrix, exercise policy and compare effective SQL permissions. | Router/SQLx regressions, case state and audit checks, grant probes. No exhaustive role-by-route combinatorial suite. |
| root-cause-investigation | A and B, plus verification triage. Isolate old and new session and subprocess behavior. | Baseline red tests and fixed green tests. Rebuilt the narrowed auth target after detecting shared Cargo cache contamination. |
| parser-isolation-review | B. Inspect libc, sandbox initialization, I/O and process lifecycle. | Denial probes, signed and malformed fixtures, timeout reaping and pidfd-based parent death check. No comprehensive fuzzing. |
| distributed-correctness | C. Trace acknowledgment, ownership, fencing, replay and deletion. | Invariant table, direct renewal and job transaction tests, documented trusted-worker assumptions. |
| fault-injection | B, C and targeted verification gaps. Use disposable processes, HTTP relays and a PostgreSQL advisory barrier. | Process harness records and SQL state. The relay tests inject HTTP faults within one host. |
| provenance-integrity-review | D. Inspect the locked C2PA implementation and report semantics. | Generated C2PA/EXIF fixtures, scoped exact and near SQL search, JSON and HTML checks. |
| benchmark-integrity | D and final verification. Keep held-out fixtures, compare denominators and check deployed HTTP samples. | Benchmark verifier tests and synthetic execution. External expansion remains open. |
| release-verification | Final. Verify exact source revision, local gates, effective grants and GitHub state. | Gate table below. No public deployment or release approval requested. |
| complexity-reduction | Not used. No general complexity pass. | No applicability to the targeted fixes. |

The Cloud Environment Runtime skill was loaded through the Cloud skill
tool for environment access and Git verification.

## Historical verification evidence

The three temporary parser-control, mutation and TLS scripts below were
unavailable during release verification. [Testing](testing.md#security-regressions)
documents the reconstructed repository check and its coverage.

Fresh local runs used Rust and Cargo 1.96.0, Linux x86-64 6.18.64,
Python 3.12, Chromium 156.0.8078.79, Docker 29.9.2 and the pinned
PostgreSQL 16.16 image. The
local cgroup exposed 8 GiB and two CPUs. Its PostgreSQL container
had a 512 MiB memory limit and one CPU. Release-like cgroup arrangement
and GitHub-hosted browser checks are tracked in the exact implementation
run. [GitHub Actions Verify run 48806595991](https://github.com/mysticdan/dokslifernia/actions/runs/48806595991)

The table uses commands from the repository root. `$AUDIT_DIR` is the
local evidence directory `/workspace/scratch/dokslifernia/security-audit`
and `$FIXTURE_DIR` is
`/workspace/scratch/dokslifernia/fixtures-1000` for the synthetic PNG and
JPEG samples. The SQLx and deployment commands used a fresh disposable
database and secret environment values for `DATABASE_URL`,
`PG_CONTAINER` and `POSTGRES_PORT` where applicable. The temporary
container and its connection file were removed.

| Gate | Status and exit | Exact command or evidence |
| --- | --- | --- |
| Baseline Rust suite | PASS (0), 26 tests | `cargo test --locked --workspace` in the detached `c41301d` checkout, `baseline-tests.log`. |
| Baseline session reproduction | Expected FAIL (101) | `cargo test --locked -p dokslifernia-server sign_in_replaces_a_presented_family_even_after_rotation` using baseline login helpers and the isolated test in the detached checkout, `baseline-session-regression.log`. |
| Baseline parser lifetime reproduction | Expected FAIL (1) | `python3 scripts/reliability-smoke.py "$AUDIT_DIR/baseline-parser-death-retry.jsonl" --bin "$AUDIT_DIR/baseline-bin"`. This stopped after the first scenario. The temporary copied binaries were reclaimed after the test. |
| Formatting and strict lint | PASS (0 each) | `cargo fmt --all -- --check` and `cargo clippy --locked --workspace --all-targets -- -D warnings`. |
| Workspace tests | PASS (0), 28 tests | `cargo test --locked --workspace`. Eight core tests, four Linux parser tests, one SQL search test and 15 server tests. |
| Builds | PASS (0 each) | `cargo build --locked --workspace` and `cargo build --locked -p dokslifernia-server --example benchmark`. |
| Router authorization | PASS (0 each) | `cargo test --locked -p dokslifernia-server auth::tests` (6). Also run with `cases::tests` (1), `jobs::tests` (2) and `collection::tests` (4). |
| Parser isolation | PASS (0 each) | `cargo test --locked -p dokslifernia-core` (12) and `python3 "$AUDIT_DIR/check-parser-controls.py" target/debug/dokslifernia-parser`. Observed seccomp mode 2, no-new-privs 1, only descriptors 0–2 and all five hard and soft limits. |
| Malformed-input mutations | PASS (0) | `python3 "$AUDIT_DIR/check-parser-mutations.py" target/debug/dokslifernia-parser "$FIXTURE_DIR/images/0.png" "$FIXTURE_DIR/queries/0.jpg"`. Seed 6306344, 128 deterministic truncation, bit-flip and insertion cases in 0.696 s. 93 rejected, 35 decoded with matching digests, zero unexpected exits or timeouts. The mutation corpus had no signed C2PA input. |
| Worker transport policy | PASS (0) | `python3 "$AUDIT_DIR/check-worker-tls.py" target/debug/dokslifernia-worker`. A matching hostname and configured certificate reached the loopback endpoint, the HTTP 307 was not followed, and missing trust and wrong hostname were rejected. |
| Real-process reliability | PASS (0), 17 scenarios | `python3 scripts/reliability-smoke.py "$AUDIT_DIR/reliability-final.jsonl"`. |
| Synthetic verifier logic | PASS (0), 3 tests | `python3 scripts/test-benchmark-gates.py`. |
| Deployment and synthetic acceptance | PASS (0) | `VERIFY_ASSETS=10000 VERIFY_RESULTS_DIR="$AUDIT_DIR/deployment" bash scripts/deployment-smoke.sh`. Runs `python3 scripts/verify-benchmarks.py "$AUDIT_DIR/deployment" 10000`, HTTP and HTML smoke and actual runtime permissions. |
| Browser smoke | PASS (0) | `CHROME=/usr/lib/chromium/chromium python3 scripts/browser-smoke.py "$FIXTURE_DIR/images/0.png"` against the local serving role at `http://127.0.0.1:31078`. Sandboxed Chromium passed 320, 768 and 1,440 CSS pixel viewports, with accessible controls. |
| Parser resource sample | PASS (0) | `python3 scripts/parser-resources.py target/debug/dokslifernia-parser 1920 1080`. A generated 8,565-byte PNG measured 1,697.7 ms wall, 469.1 ms CPU and 23,652 KiB maximum RSS during concurrent local checks. |
| Full deployment resource scope | BLOCKED locally | `systemd-run --scope -p MemoryMax=7680M -p CPUQuota=300% true` exited 1 because systemd is unavailable as PID 1. The hosted workflow includes this gate. |
| Cargo Audit | PASS (0) with warnings | `cargo audit` with cargo-audit 0.22.1. RustSec advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b`. |
| HTMX advisory and asset budgets | PASS (0 each) | `sha256sum static/htmx.min.js`, `gh api --method GET /advisories -f ecosystem=npm -f affects='htmx.org@2.0.8'` and `gzip -n -c FILE \| wc -c` per asset. |
| Implementation publication | PASS (0) | `git ls-remote --exit-code origin refs/heads/feat/dokslifernia-mvp` returned `c952fcf0b85fa98c4263d222b65cb853e6e780e0` after push. |
| Production-edge fairness and actual multi-host TLS interruption | NOT RUN | No representative multi-host or public-edge deployment in scope. The local `unshare -Urn true` probe passed (0) and establishes namespace availability. |
| 10,000 external images | NOT RUN | The authorized external corpus remains at 1,000 reviewed images. |

The first reliability execution verified both new scenarios and 12
existing ones before Docker reported `no space left on device` creating
the restore container (exit 125, harness exit 1). The rerun used a new
JSONL path after temporary binaries and the disposable deployment
container were removed. A targeted auth invocation initially reused an
instrumented baseline executable from a shared Cargo target directory.
Recompiling the current source resolved that misattributed result. The
table uses the fresh results.

The 17 passing scenarios took 270.6 seconds of measured scenario time.
After worker SIGKILL with the sandboxed parser stopped, its pidfd became
readable within the two-second check. Takeover committed generation 2 on
attempt 2, with one observation and one completion event, 21.93 seconds
after the fault. In the unfinished completion scenario the coordinator
died after the PostgreSQL transaction reached the audit insert barrier.
No asset, observation or completion event became visible and the original
lease persisted. Replaying with the same worker and generation committed
once, 1.36 seconds after the fault. The delayed completion at lease age
21.03 seconds returned 409. A 34,157-byte logical backup restored 20
previous observations and an acknowledged pending job, which completed
on the restored database.

| Synthetic index and HTTP measurements | Result |
| --- | --- |
| Database search | 10,000 indexed images. Exact Recall@1 100/100, near Recall@10 100/100, 0/100 negatives with results. p50 5.16 ms, p95 7.23 ms. |
| Authenticated HTTP | 21 sequential queries, 7/7 near hits in the top ten and 0/7 negatives with results. p50 20.23 ms, p95 29.88 ms. HTML and cache-control checks passed. |
| Frontend transfer | CSS 743 gzip bytes and JavaScript 16,979 gzip bytes in total. |

The sample validates the designated fixtures and thresholds. Its observed
false-match fraction depends on this corpus. See `deployment/search.json`,
`deployment/http.json` and `deployment/acceptance.json` under the local
evidence directory, and the hosted workflow artifact when available.

RustSec scanned 442 locked dependencies with 1,641 advisories and
reported zero known vulnerabilities. It returned unmaintained warnings
for `basic-toml 0.1.10` (RUSTSEC-2026-0374, Askama macro tooling),
`chrono 0.4.46` (RUSTSEC-2026-0543, transitive C2PA execution) and
`proc-macro-error 1.0.4` (RUSTSEC-2024-0370, transitive compile-time
macro tooling). These are maintenance advisories. They do not establish
a reachable vulnerability. The lockfile and dependencies are unchanged.
The vendored HTMX hash matched `static/README.md` and the queried GitHub
advisory catalog returned no matching entries for the version. Neither
check establishes the absence of undisclosed defects.

For a production-like follow-up, run the exact hosted scope command from
`.github/workflows/verify.yml` on a systemd Linux runner with the same
fixture and limits. For multi-host verification, use a disposable private
TLS lab with a separate worker host and a dedicated faultable test
interface. With the worker already leased, run
`sudo ip link set dev "$LAB_WORKER_IFACE" down` on the worker host, then
`sudo ip link set dev "$LAB_WORKER_IFACE" up` using local console access.
Stage interruptions both before and past lease expiry, and confirm
generation, attempt, audit and observation counts on the coordinator.
Apply application-edge admission tests through the intended proxy with
distinct controlled clients. The loopback relay results cover controlled
HTTP delays and loss on one host.
