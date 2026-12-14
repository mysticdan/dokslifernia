# Reproducible benchmarks

See the [release verification](RELEASE_VERIFICATION.md) for current measurements.
The measurement sections below are historical unless stated otherwise. The
10,000 generated fixtures and the 1,000 reviewed external index images exercise
separate gates. The external acceptance target is still 10,000.

The [C2.1 classical copy detection comparison](evidence/c2-1/README.md)
records a fresh development replay of the reviewed NGA pilot and a separate
generated stress cohort, with commands and raw measurements.

Use a fresh database for each target size. Build the workspace and example
with the same profile. Start the server and two separately provisioned
workers, then generate a reviewed synthetic manifest and a held-out query
set. The generator creates 96 × 64 procedural geometry images. It uses no
third-party assets or biometric images. Its generated fixture images are
available under CC0. The source URLs are synthetic placeholders.

```sh
cargo build --locked --workspace
cargo build --locked -p dokslifernia-server --example benchmark
target/debug/examples/benchmark prepare /tmp/dokslifernia-1000 1000
target/debug/dokslifernia-server import /tmp/dokslifernia-1000/manifest.json
# Wait until all 1,000 jobs are completed. Measure with the same DATABASE_URL.
DOKSLIFERNIA_PARSER="$PWD/target/debug/dokslifernia-parser" \
  target/debug/examples/benchmark measure /tmp/dokslifernia-1000 1000
```

Repeat for 10,000 using a new directory and database. To scale an existing
synthetic index, the 10,000-item manifest includes the same first 1,000
entries and importing resumes idempotently. The database evaluator requires
an exact count of indexed digests before it starts. It measures 100 exact
copies, 100 downscaled and JPEG-recompressed copies, and 100 different
unindexed images from the same generator. It times the production search
function after decoding. For full HTTP latency, provide a dedicated test
account and its test password as `DOKSLIFERNIA_BENCH_USER` and
`DOKSLIFERNIA_BENCH_PASSWORD`. The default username is `benchmark`. Optionally
set `DOKSLIFERNIA_ORIGIN` and `DOKSLIFERNIA_BENCH_CA` for a private TLS test.

```sh
python3 scripts/benchmark-http.py /tmp/dokslifernia-10000
python3 scripts/parser-resources.py target/release/dokslifernia-parser 5000 4000
```

## Measurements, 2026-12-11

The Cloud executor had a four-CPU quota and 32 GiB memory limit. These
measurements used Rust 1.96.0 debug binaries, PostgreSQL 16, a loopback server
and two local worker processes. Sizes and latencies are from this run only.

| Index | Exact Recall@1 | Near Recall@10 | Held-out negatives with matches | Search p50 | Search p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1,000 synthetic assets | 100/100 | 100/100 | 0/100 | 1.23 ms | 2.51 ms |
| 10,000 synthetic assets, rerun after SQLx update | 100/100 | 100/100 | 0/100 | 6.70 ms | 9.81 ms |

At 10,000 assets, 48 sequential authenticated loopback HTTP investigations
measured 21.28 ms p50 and 88.50 ms p95. The same harness exercised an
authenticated HTMX report. A separate private HTTPS run with a loopback
proxy and verified test certificate measured 21.76 ms p50 and 37.71 ms p95.
An optimized server and parser build then measured 14.96 ms p50 and
28.25 ms p95 on the loopback HTTP harness, with the same 48 queries.
These runs were taken under different load.

Initial set ingestion took 15 seconds from import start. The additional
9,000 assets took 109 seconds with two competing workers. The 10,000-asset
database, including queue and audit history, used about 31 MB. An idle
server sample after the HTTP run measured 32,976 KiB RSS. A separate
1920 × 1080 synthetic PNG parser measurement used 23,484 KiB peak RSS
and 410 ms CPU in debug. At 5000 × 4000, the debug parser reached its
CPU limit and exited with SIGKILL. An optimized parser build verified the
same 20-megapixel PNG in 533 ms wall time, using 506 ms CPU and 65,432 KiB
peak RSS. The fixture results do not establish accuracy on
an external licensed dataset or resource use under an 8 GiB system cap.

## Reviewed external pilot

The National Gallery of Art sample uses the public-domain Open Access image
catalog, revision `e7baa332e7e5bef08922101828ca07416694c627`. Each of the
127 accepted non-person renditions was reviewed on a contact sheet and is
pinned by image ID and SHA-256. The index and held-out negative split is
committed in `datasets/nga-vessels-review.json`. The 400-pixel originals are
kept outside the repository. The staging script downloads only the selected
renditions from the fixed IIIF endpoint, rejects redirects, verifies each
digest and emits a normal importer manifest.

```sh
python3 scripts/stage-nga.py /tmp/dokslifernia-nga
target/debug/examples/benchmark prepare-reviewed /tmp/dokslifernia-nga
target/debug/dokslifernia-server import /tmp/dokslifernia-nga/manifest.json
# Wait for all 100 jobs to complete on the fresh database.
DOKSLIFERNIA_PARSER="$PWD/target/debug/dokslifernia-parser" \
  target/debug/examples/benchmark measure /tmp/dokslifernia-nga 100
python3 scripts/benchmark-http.py /tmp/dokslifernia-nga
```

The fixture input for near queries is a 240-pixel resize recompressed as JPEG
quality 65. Measurement uses the isolated parser and excludes decoding from
database-search latency. In the Cloud run on 2026-12-11, two authorized
workers indexed 100 distinct images. Exact Recall@1 was 100/100 and near
Recall@10 was 100/100. None of 27 held-out works returned a match. Search p95
was 2.56 ms, and 37 authenticated loopback requests measured full-query p95
of 98.96 ms. This is a small, domain-specific pilot. The negative count is
insufficient to establish a general false-match rate of 1% or less.

- [National Gallery of Art Open Access policy](https://www.nga.gov/open-access-images.html)
- [Pinned catalog source](https://github.com/NationalGalleryOfArt/opendata/tree/e7baa332e7e5bef08922101828ca07416694c627/data)

## 1,000-image external index and separate validation set

The expanded review stages 1,000 indexed items and 95 held-out negatives
from the same pinned NGA catalog. Each accepted rendition was visually
reviewed. Apparent repeats, people and uncertain depictions were omitted.
A separate review adds 96 later catalog items as validation negatives.
The alternate positive sample uses a different systematic offset in the
same fixed index.

```sh
python3 scripts/stage-nga.py /tmp/dokslifernia-nga-1000 datasets/nga-vessels-1000-review.json
target/debug/dokslifernia-server import /tmp/dokslifernia-nga-1000/manifest.json
# Wait until all 1,000 jobs complete.
python3 scripts/stage-nga.py /tmp/dokslifernia-nga-validation \\
  datasets/nga-vessels-1000-review.json datasets/nga-vessels-validation-review.json
target/debug/examples/benchmark prepare-reviewed /tmp/dokslifernia-nga-validation 0
DOKSLIFERNIA_PARSER="$PWD/target/debug/dokslifernia-parser" \\
  target/debug/examples/benchmark measure /tmp/dokslifernia-nga-validation 1000
```

| Evaluation | Hamming cutoff | Exact Recall@1 | Near Recall@10 | Negatives with matches | Search p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| NGA initial benchmark | 8 | 100/100 | 100/100 | 5/95 (5.26%) | 2.86 ms |
| NGA fresh validation query set | 5 | 100/100 | 100/100 | 0/96 | 2.46 ms |
| 10,000 synthetic regression | 5 | 100/100 | 100/100 | 0/100 | 10.75 ms |

Visual comparison of the five initial hits found different objects with
similar silhouettes or backgrounds. Cutoff 5 was selected after the
initial run, then evaluated on the separate query set. The earlier cutoff
is reproducible using revision `92587c5` for the search module and offset
9 for the initial positives. The separate holdout measures zero errors
in 96 samples. It cannot establish a general false-match rate of 1% or
less. The 10,000-image external-data gate remains open.

## Hosted resource limit

[GitHub Actions run 48706671956](https://github.com/mysticdan/dokslifernia/actions/runs/48706671956)
verified the cgroup settings before starting the deployment smoke. The app,
worker and benchmark ran under a 7.5 GiB memory limit and three-CPU quota.
PostgreSQL ran under a 512 MiB memory limit and one-CPU quota. The benchmark
completed 10,000 synthetic imports, 300 search queries and 48 authenticated
HTTP investigations. At cutoff 5, search p95 was 7.09 ms and full-query p95
was 28.73 ms. App-scope peak memory was 110.4 MiB and PostgreSQL peak memory
was 261.0 MiB. The app scope accumulated 193.2 CPU seconds and the database
cgroup accumulated 33.6 CPU seconds. These are per-cgroup measurements
taken before the browser test. They cover synthetic fixtures under an
aggregate 8 GiB and four-CPU quota.

## Correctness-pass regression

With the low-information guard in place, local database search over the
previously populated NGA index returned 100/100 exact, 100/100 near, and
0/96 negative hits. Search p95 was 12.38 ms. The previously populated
10,000-image synthetic index returned 100/100 exact, 100/100 near and 0/100
negative hits, with 12.46 ms search p95. These local measurements reused
existing database indexes and overlapped with workspace verification.
They exercise compatibility with records written before the
low-information flag.

A fresh 1,000-image NGA reindex using the release server, parser, and two
workers also yielded 100/100 exact recall, 100/100 near recall and 0/96
negative hits. Database-search p95 was 2.09 ms. A 21-request loopback HTTP
sample over the same index had a full-query p95 of 13.21 ms. In a separate
certificate-verified loopback TLS smoke over 10,000 synthetic items, 21
queries measured 59.27 ms full-query p95. The TLS worker authenticated with
its token and an explicit test trust bundle.

One actual PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` for the compatible
10,000-row synthetic index scanned the assets and used indexes to expand
the matched asset's source observation. It reported 22.21 ms execution
time for that single query. The scan remains within the current search
budget. The release parser processed the 20-megapixel PNG in 496 ms wall
time with 68,132 KiB peak RSS on this pass.

[Hosted run 48756231147](https://github.com/mysticdan/dokslifernia/actions/runs/48756231147)
applied the 8 GiB aggregate memory cap and four-CPU quota to the corrected
implementation. It indexed 10,000 fresh synthetic fixtures and returned
100/100 exact recall, 100/100 near recall and 0/100 negative hits.
Search p95 was 7.55 ms and full-query p95 was 16.45 ms over 21 HTTP requests.
The app and PostgreSQL cgroups peaked at 115,523,584 and 277,348,352 bytes
respectively before the browser check.

## Maintainability audit

Local comparisons ran on the four-CPU Cloud executor. The archived
`16eaa24` and updated benchmark binaries alternated on the same classified
1,000-image NGA database. Both used the same release parser and the 296
queries from the separate validation set. Every run returned 100/100 exact
and 100/100 near hits, with zero hits across 96 negative queries.

| Search executable | Search p95 over three runs | Median of p95 |
| --- | --- | ---: |
| Baseline `16eaa24` | 1.870, 3.181, 1.912 ms | 1.912 ms |
| Updated | 1.845, 1.458, 1.687 ms | 1.687 ms |

The SQL scan stayed within the latency budget. The short sample and
run-to-run variation limit the comparison to the observed values.

A separate test copied the original 1,000-image NGA database with no
classifications. The updated search returned 100/100 exact hits, 0/100
near hits and 0/96 negative hits. Search p95 was 1.50 ms. After using
`refresh-perceptual` with the same reviewed manifest and two updated
release workers, all 1,000 assets had boolean classifications. The
observation rows and their first-observed timestamps were unchanged,
and 1,000 refresh events were recorded. A second refresh queued zero jobs.
The same queries then returned 100/100 exact and 100/100 near hits with
0/96 negative hits and a 1.72 ms search p95.

The combined size of the local release parser, server and worker was
38,518,984 bytes at baseline and 38,533,368 bytes after the pass.
The active Linux normal-dependency graph stayed at 353 package-version
entries. Narrower feature flags reduced the code enabled within some
of those dependencies.

Clean debug builds used Rust 1.96.0, the same cached dependencies, and
separate empty target directories from archived revisions. The command
was `cargo build --locked --workspace --offline -j 4`. Build memory
was sampled from process RSS in each Cargo session every 250 ms. The
sum can count shared pages more than once.

| Revision | Clean debug build | Peak sampled sum of RSS |
| --- | ---: | ---: |
| `16eaa24` | 157.26 s | 2,087,336 KiB |
| `c52ef33` | 159.27 s | 2,056,164 KiB |

These single builds show similar build costs. Feature trimming reduced
unused code paths while compilation remains dominated by the retained
workspace dependencies.

The release parser handled the same generated 20-megapixel PNG in
383 ms wall time and 68,228 KiB peak RSS at baseline. The updated build
took 377 ms and 67,784 KiB peak RSS.

The hosted baseline and updated deployment smoke both used the 8 GiB
aggregate memory budget and four-CPU quota. Each indexed 10,000 synthetic
assets and returned 100/100 exact hits, 100/100 near hits and zero hits
from 100 negative queries. HTTP p95 covers 21 authenticated investigations.

| Hosted run | Search p95 | HTTP p95 | App peak memory | PostgreSQL peak memory | App CPU | PostgreSQL CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Baseline `16eaa24`](https://github.com/mysticdan/dokslifernia/actions/runs/48757363368) | 5.16 ms | 15.31 ms | 115,560,448 B | 280,285,184 B | 140.01 s | 29.12 s |
| [Updated `c52ef33`](https://github.com/mysticdan/dokslifernia/actions/runs/48761484948) | 3.66 ms | 12.71 ms | 115,630,080 B | 272,441,344 B | 141.32 s | 29.94 s |

The smoke samples both cgroups before running Chrome. The two runs used
separate hosted runners. The results verify the tested workload under
the resource limits. The 10,000-image external-data gate remains open.

## Synthetic acceptance mode

The hosted smoke saves `search.json` and `http.json` and runs
`python3 scripts/verify-benchmarks.py benchmark-results 10000`.
The verifier requires the expected asset count, 100 queries of each search
class and 21 authenticated HTTP measurements. For the designated HTTP smoke
sample, all seven near queries must return the expected digest in the first
ten results and all seven negatives must return empty results.
Exact recall must be 100/100,
near recall at least 90/100 and false matches at most 1/100 of the designated
negative fixtures. Search p95 must be at most 250 ms and HTTP p95 at most
3,000 ms. Missing, malformed or out-of-range measurements fail the check.
The verifier writes `acceptance.json` and exits nonzero when a gate fails.
GitHub Actions retains the machine-readable reports, including when a
gate fails. For a local deployment smoke, set `VERIFY_RESULTS_DIR` to keep
the files after cleanup.

These gates evaluate the designated synthetic fixtures. Even zero observed
false matches in 100 negatives leaves uncertainty about the population rate.

## P0-C external search evaluation

For new external acceptance, follow the [NGA review workflow](datasets.md#nga-external-benchmark-review).
The verifier requires 10,000 exact indexed digests, at least 100 distinct
positive groups per mandatory transform and at least 300 previously
untouched negative groups. The collection target is 1,000 final negative
groups. Use the historical NGA pilot for experiments while curation
continues. The verifier records that replay as BLOCKED for external
acceptance.

Build the optimized workspace and example from one exact revision. Use a
fresh, disposable PostgreSQL database, the documented runtime grants, a
loopback server, two individually provisioned workers and a dedicated
operator account. Use a separate account for each HTTP cohort to stay
within the per-account request budget. The
[release smoke setup](RELEASE_VERIFICATION.md#reproduce-the-local-demonstration) shows the
database, account and worker setup. For the historical replay, use
`--pilot --local-only` with the reviewed pilot files in `images/`.
For a new cohort, stage the approved review as described in the dataset
workflow.

```sh
cargo build --release --locked --workspace
cargo build --release --locked -p dokslifernia-server --example benchmark
export DOKSLIFERNIA_BENCH_REVISION=$(git rev-parse HEAD)
bin="$PWD/target/release"
corpus=/staging/nga-external
"$bin/examples/benchmark" prepare-external "$corpus" tuning
"$bin/examples/benchmark" prepare-external "$corpus" validation
sha256sum "$corpus"/external.json "$corpus"/manifest.json "$corpus"/queries-*.json
"$bin/dokslifernia-server" import "$corpus/manifest.json"
```

Record both query digests and the plan digest before measuring tuning.
Hold cutoff 5 fixed for validation. If an experiment changes the cutoff
after examining final results, reserve a new untouched validation cohort.
After all import jobs complete, use the runtime database URL for search
measurement. Set `DOKSLIFERNIA_ORIGIN`, `DOKSLIFERNIA_BENCH_USER` and
`DOKSLIFERNIA_BENCH_PASSWORD` for the authenticated HTTP sample. With the
same index and limits, run each cohort sequentially as shown below. Save
exit codes and retain the output even when a measurement fails.

```sh
cohort=validation  # use tuning for the earlier cohort
results=/staging/results-$cohort
mkdir "$results"
DOKSLIFERNIA_PARSER="$bin/dokslifernia-parser" \
  "$bin/examples/benchmark" measure-external "$corpus" "$cohort" > "$results/search.json"
python3 scripts/benchmark-http.py "$corpus" --external "$cohort" > "$results/http.json"
python3 scripts/verify-benchmarks.py "$results" 10000 --external "$corpus" \
  --cohort "$cohort" --revision "$DOKSLIFERNIA_BENCH_REVISION"
```

Pass `1000` to the verifier for the pilot. Both FAIL and BLOCKED return
nonzero. Each raw row gives the catalog object and transform ID, query
digest, ranked matching digests and distances, timing or failure reason.
Search rows also retain the target's pHash distance and whether
perceptual search was eligible. The measurement uses the existing
isolated parser and production SQL, verifies the digests and authorized
source IDs in the database, and checks the index snapshot again at the
end. Search timing starts after parser completion. Full-query timing
includes authenticated HTTP investigation and response parsing. The HTTP
sample uses four seeded queries per mandatory class and checks ranked
results against the SQL run. This harness is sequential with no separate
warm-up phase. Capture CPU time and peak RSS for the benchmark and
server processes, along with database and app cgroup counters when
independently available. Record effective limits, the process scope and
database size alongside the result files.

| Query class | Construction |
| --- | --- |
| Exact | Original JPEG bytes |
| Resize | Aspect-preserving Triangle resize to fit 240 × 240, saved as lossless PNG |
| JPEG | Full-size JPEG quality 65 |
| Resize + JPEG | Same 240-pixel resize, saved as JPEG quality 65 |
| Negative | Original bytes from one held-out work group |
| Crop | Center crop removing 10% from each side |
| Overlay | Solid dark block covering the bottom 15% |
| Screenshot | Image on a neutral simulated window canvas with header and margins |
| Rotation | 90-degree pixel rotation |
| Extreme | Resize to fit 32 × 32 and JPEG quality 20 |

Variants apply the original orientation before the transform.
Exploratory classes carry no recall threshold. Each evaluated negative
work contributes one query and any returned hit counts as a false
match. The summary reports the observed fraction, a one-sided exact
95% binomial upper bound for independent trials and two-sided Wilson
95% recall intervals under independent sampling. For curated or
stratified cohorts without a sampling model, treat these as conditional
references. The summaries retain per-stratum denominators and the raw rows retain
every measured query or its failure. Reuse of the same work across transforms makes the
transform results dependent.

### Optimized NGA pilot replay, 2026-12-13

The run used commit `5ab23bca87ac18c3ca74348ee9b2761f90a98c19`, optimized
Rust 1.96.0 binaries, Python 3.12.14 and PostgreSQL 16.16. Both cohorts ran
sequentially against the same fresh 1,000-asset database after all 1,000
jobs completed. All items belonged to the historical NGA vessels
stratum. The historical tuning and validation cohorts contributed 100
positive work IDs each, at offsets 9 and 0 in the original ordered index.
The 95 tuning and 96 validation negative object IDs were unindexed.
The tuning and validation query sets shared no object IDs, rendition
IDs, original digests or generated query digests. The legacy work-group identifiers are
catalog object proxies. The review evidence supports this limited
historical experiment. Cutoff 5 was fixed for both runs.

| Query class | Tuning Recall@1 | Tuning Recall@10 | Historical validation Recall@1 | Historical validation Recall@10 |
| --- | ---: | ---: | ---: | ---: |
| Exact | 100/100 | 100/100 | 100/100 | 100/100 |
| Resize | 100/100 | 100/100 | 100/100 | 100/100 |
| JPEG | 100/100 | 100/100 | 100/100 | 100/100 |
| Resize + JPEG | 100/100 | 100/100 | 100/100 | 100/100 |
| Crop | 0/100 | 0/100 | 0/100 | 0/100 |
| Overlay | 25/100 | 25/100 | 28/100 | 28/100 |
| Simulated screenshot | 0/100 | 0/100 | 0/100 | 0/100 |
| Rotation | 0/100 | 0/100 | 0/100 | 0/100 |
| Extreme | 48/100 | 48/100 | 40/100 | 40/100 |

| Cohort | Observed negative false matches | One-sided 95% upper bound if independent | Search p50 / p95 | Full-query p50 / p95 |
| --- | ---: | ---: | ---: | ---: |
| Tuning replay | 0/95 (0%) | 3.10% | 0.89 / 1.56 ms | 9.12 / 11.57 ms |
| Historical validation replay | 0/96 (0%) | 3.07% | 0.86 / 1.62 ms | 8.63 / 15.27 ms |

The Wilson 95% interval for each 100/100 recall result is 96.30% to
100% if observations are independent. The curated sample offers
limited evidence about the broader image distribution. Each cohort
completed 995 or 996 SQL queries and 20 authenticated HTTP queries,
respectively. Every sampled HTTP ranking agreed with SQL. All measured
mandatory thresholds passed on the pilot. The verifier returned
BLOCKED (exit 1) for both cohorts because the production validation and
corpus prerequisites are unmet.

Every missed exploratory target exceeded cutoff 5. For example,
object `23004` had target distance 4 after resize plus JPEG, 14 after
crop, 22 in the simulated screenshot and 26 after rotation. The pHash
resizes the entire image to a fixed grayscale grid and compares global
low-frequency DCT coefficients. Changes to placement and framing
alter that fingerprint even when the underlying work is unchanged.
The data supports retaining the current algorithm for the measured
resize and recompression workload at this scale.

The executor was x86-64 on AMD EPYC, with process-visible cgroup limits
of 8 GiB and two CPUs. The requested separate PostgreSQL container
limits were 512 MiB and one CPU, but the counters exposed inside
PostgreSQL's container reported the shared executor limits. Separate
cgroup peaks were unavailable. The database used 37,166,103 bytes.
Process resource observations use Linux wait accounting and snapshots
of process CPU ticks and peak RSS. The server and PostgreSQL values
include their sampled process lifetimes for RSS and window deltas for
CPU. PostgreSQL peak RSS is the largest sampled individual process peak.

| Measured scope | Tuning CPU | Tuning peak RSS | Historical validation CPU | Historical validation peak RSS |
| --- | ---: | ---: | ---: | ---: |
| SQL benchmark and reaped parser children | 4.23 s | 9,216 KiB | 4.04 s | 9,216 KiB |
| HTTP client | 0.11 s | 20,204 KiB | 0.14 s | 20,336 KiB |
| Server and reaped parser children | 0.18 s | 27,092 KiB | 0.17 s | 27,092 KiB |
| PostgreSQL process snapshot | 0.79 s | 59,740 KiB | 0.72 s | 59,780 KiB |

The frozen cohort plan SHA-256 is
`405a8ba1f5d6a8e986e34a07c3c95a177a05718c6cb4b90b736a8aaa9b7bcfa0`.
The tuning and historical validation query manifests have SHA-256
`c307cc68da98daf97bcb9d4853b4a7031ff1e73160900ba8fce622f4c2076de9`
and `6e1be1ee6a78406b9db4ee7e793122ff8250c7564edc07ed06c62797fd6c1ae9`.
The database digest-set hash was
`f6ac36884f4e11f4321c7b667e986b790f06b434b3f0522ed96c021fb7c7c980`.
The raw per-query reports, per-stratum summaries, command log and
resource snapshots are retained with the P0-C verification evidence.

### C2.3 independent copy descriptor experiments

The offline Rust benchmark compared continuous DCT and spatial RGB with
SHA-256/pHash at its production cutoff of 5. It used the frozen C2.1 and
C2.2c fixtures, the same 1,000 approved NGA gallery items, 95 and 96
matched negatives per quality cell in the two historical splits, and
separate generated controls. Both historical splits are development
data. Each candidate used a cutoff calibrated only on the 95 extreme
tuning negatives, then fixed across other cells. Exact byte lookup is
part of the baseline and gives separate identity evidence.

| Method | Historical validation extreme Recall@1/10/100 | Matched negative hits | Incorrect first assignments on extreme positives | NGA first-pass local p95 |
| --- | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 40/40/40 of 100 | 0/96 | 0 | 2.218 ms |
| Continuous DCT | 80/80/80 of 100 | 1/96 | 0 | 1.824 ms |
| Spatial RGB | 99/99/99 of 100 | 3/96 | 0 | 1.862 ms |

Both candidates exceed the 1% observed extreme negative-hit screen.
Spatial RGB merits a hard-negative study. The offline wall time includes
local file reads, digest checks, extraction, linear search and IPC. The
candidate extraction paths omit production provenance inspection, and both
candidate retrieval p95 values exceeded pHash's on the same CPU. The
eight-GiB experiment did not exercise production capacity. The P0-C
10,000-image requirement and untouched final holdout remain open.
[Full comparison and trade-offs](research/CANDIDATE_EXPERIMENTS.md) · [Raw numerical evidence and verification](evidence/c2-3/README.md) · [Replay commands](../scripts/copy-research/README.md#c23-independent-dct-and-spatial-rgb-candidates)

### C2.3b native Haar experiment

The offline benchmark reran SHA-256/pHash, DCT and RGB alongside a new
signed, L2-normalized Haar descriptor. It covered the entire frozen
historical and paired suite, with 16,984 query rows and zero scoring
errors. Haar had 100/100 Recall@10 for resize, JPEG and resize + JPEG
and 75/100 for extreme degradation, with 1/96 matched extreme negative
hits. Its first-pass NGA local p95 was 1.847 ms, and its in-memory
gallery reserved 160,000 bytes for 1,000 assets. The expanded dataset
review queue awaits human approvals. [Results, controls and verification](evidence/c2-3b/README.md)

### C2.3c extended transformations

A frozen offline comparison covers 12 ordinary edits for the four
existing Rust methods. Each edit applies to 100 positives and 96
held-out negatives in historical validation, with separate tuning
and generated strata. At the historical pHash cutoff, eight validation
cells met the development screen. Rotation, reflection, center
occlusion and rotation with masking and JPEG missed it. The archive
contains raw and fixed Recall@1/10/100, false matches, attribution
errors, abstention and resource measurements. [C2.3c evidence](evidence/c2-3c/README.md)
