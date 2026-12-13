# C2.3 numerical evidence

[Research decision and measured comparison](../../research/CANDIDATE_EXPERIMENTS.md) · [Fresh execution and staging commands](../../../scripts/copy-research/README.md#c23-independent-dct-and-spatial-rgb-candidates)

The run started from reviewed development baseline
`e82dca31965b77a9fe3ff519acd4520bd4d1cb09`. The implementation and
frozen operating-point rule were committed at
`7f6d2f4bdb60d0b6418c2c227de6664fc19d330f` before scoring. The
optimized benchmark binary SHA-256 was
`58aafdb2522e51ff9f81b09565eb197c3c938d112bfad05a11ae0b90ee0801b1`.
The regenerated C2.2c plan SHA-256 was
`f4bf4f31903b6b91e02b78db9cc92cab54b40d0650d3a990216417314b575de1`.
Each run binds that plan, the configuration, source files, binary and
its raw output hashes. The C2.1 historical entries are joined against
the separately frozen C2.1 archive and its manifest hash. The archive
contains IDs, digests, ranks, timings and verification logs. Approved
originals, transformed image bytes, descriptors and temporary database
state stay outside Git.

| Archive member | Contents |
| --- | --- |
| `results/plan.json` | Frozen gallery and query manifests for the paired and generated cells, including equivalent-raster labels |
| `results/{phash,dct,rgb}/run.json` | Implementation revision, source and binary digests, protocol, CPU/RSS/cgroup counters and allocated gallery bytes |
| `results/{phash,dct,rgb}/{generated,nga}.jsonl.gz` | Each query's identity, eligibility, up to 100 raw ranks, leading ties, elapsed times and trial |
| `results/{phash,dct,rgb}/{generated,nga}-index.jsonl.gz` | Verified index membership, eligibility and individual extraction times |
| `results/summary.json` | Both cohorts and all cells at each declared point, including precision, false hits, wrong first results, ambiguity and abstention |
| `verification/` | Actual commands, outputs and exit codes, local PostgreSQL parity, audit, and input rejection check |

Methods together produced 12,738 query rows and 3,042 index rows.
Raw ranks use zero-based positions in the digest-ordered gallery.
Higher scores rank first. Baseline score 1 marks an exact SHA-256
hit. Every other score is a negated distance. Distances are in
Hamming bits or the candidate's integer squared-distance units.
The raw cap censors positions after rank 100. Latency arrays in
the summary are p50/p95 in milliseconds.

## Recount without images

Run from the repository root with CPython. The recount verifies raw
row identity and coverage, rank contracts, warm-repeat parity, historical
pHash agreement, and rebuilds the published summary.

```bash
set -euo pipefail
stage=$(mktemp -d)
mkdir "$stage/archive" "$stage/prior"
for v in c2-1 c2-2c c2-3; do
  (cd "docs/evidence/$v" && sha256sum -c results.sha256)
done
tar -xzf docs/evidence/c2-3/results.tar.gz -C "$stage"
(cd "$stage" && sha256sum -c --quiet MEMBERS.sha256)
tar -xzf docs/evidence/c2-1/results.tar.gz -C "$stage/archive"
tar -xzf docs/evidence/c2-2c/results.tar.gz -C "$stage/prior"
(cd "$stage/archive" && sha256sum -c --quiet MEMBERS.sha256)
(cd "$stage/prior" && sha256sum -c --quiet MEMBERS.sha256)
mv "$stage/results/summary.json" "$stage/published-summary.json"
python3 scripts/copy-research/candidates.py summarize "$stage" "$stage/results"
cmp "$stage/published-summary.json" "$stage/results/summary.json"
```

Use `git show <checkout_head>:<source_path>` with the source map in
each `run.json` to verify the exact tested source. A fresh optimized
build can have a different binary digest because of its toolchain
or build paths. Compare deterministic ranks separately from run timings.

## Scoped verification

The release-verification gates for full deployment, release packaging
and public-edge capacity were outside this offline milestone. The
historical NGA gallery represents 1,000 of the 10,000 approved items
required for P0-C external acceptance. The development operating point
was fixed before inspecting historical validation. The two validation
false-hit fractions exceeded 1%; that result leaves runtime integration
deferred.

| Gate | Status | Fresh result |
| --- | --- | --- |
| Approved inputs and numerical replay | **PASS** | Stager verified 1,191 approved originals. The regenerated plan matched C2.2c byte for byte. Three methods returned every requested row with zero query errors. Readback rechecked the source hashes and rebuilt the summary byte for byte. |
| Frozen and live baseline parity | **PASS** | All 1,991 historical offline ranks and 2,255 C2.2c first/warm ranks agreed. Local PostgreSQL 16.16 with the production isolated parser agreed on all 1,955 matched and 1,991 historical NGA queries. The external verifier found zero SQL/HTTP disagreements across the 40 historical authenticated samples. |
| Experimental and gate tests | **PASS** | Three Rust descriptor/ranking tests, five Python calibration and metrics tests, six C2.2c regression tests and seven benchmark-gate tests. A changed gallery digest stopped each helper. Changed digest and path escape queries returned errors, and the following valid query still passed. |
| Locked workspace verification | **PASS** | Formatting, strict Clippy, debug and optimized workspace builds, optimized benchmark build and all 30 workspace tests with a disposable PostgreSQL 16.16 database. PostgreSQL exposed the shared two-CPU and 8 GiB cgroup limits. |
| Parser and worker controls | **PASS** | Optimized binaries passed seccomp, descriptor and resource checks, 110 bounded decode/rejection cases, and loopback TLS trust, origin and redirect checks. |
| Dependencies and frontend budgets | **PASS** | RustSec 0.22.1 at advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b` reported zero vulnerabilities and maintenance notices for `basic-toml`, `chrono` and `proc-macro-error`. All 439 locked crates.io package versions verified, with zero yanks. Gzipped JS was 16,979 bytes and CSS was 743 bytes. |
| Extreme development screen | **FAIL** | Neither candidate satisfied both goals. DCT had 80/100 Recall@10 and 1/96 negative hits. RGB had 99/100 and 3/96. |
| P0-C external acceptance and RDCD | **BLOCKED** | Both production verifier invocations returned the expected exit 1 with no metric errors. P0-C still requires the approved 10,000-item index, untouched cohorts and sufficient independent negatives. RDCD still requires explicit checkpoint terms. |
| Production capacity, public exposure and release packaging | **NOT RUN** | Offline C2.3 research and loopback baseline verification. |

The SQL search p95 for the matched NGA cells was 1.346 ms in tuning
and 1.139 ms in historical validation. It excludes parser time. The
HTTP controls use the historical transform mix and loopback. Full
matched-cell HTTP latency remains unmeasured.

The default sandbox could not reach the Git proxy or the Docker
socket. Both worked through the Cloud runtime's approved command path.
The first readiness probe in the replay ran before the service was
listening and the harness retried successfully. The DCT publisher
and the low-quality-artwork publisher did not return full text in this
pass. The review used the prior literature record for those references
and checked the accessible official primary material separately.

Applied repository skills were `benchmark-integrity` for cohort and
decision rules, `evidence-driven-review` for data paths and evidence
checks, `complexity-reduction` for using the existing example, codecs
and linear scan, `provenance-integrity-review` for digest and attribution
semantics, `root-cause-investigation` for separating ranking from
cutoff and ambiguity outcomes, and `release-verification` for the scoped
checks and branch publication. Actual commands and exit statuses are
under `verification/` in the archive.
