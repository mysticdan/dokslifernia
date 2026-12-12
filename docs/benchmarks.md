# Reproducible benchmarks

See the [release verification](RELEASE_VERIFICATION.md) for current measurements.
The measurement sections below are historical unless stated otherwise. The
10,000 generated fixtures and the 1,000 reviewed external index images exercise
separate gates. The external acceptance target is still 10,000.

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
