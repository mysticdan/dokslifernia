# C2.1 classical image copy detection

The experiment uses implementation commit
`c1a681558023d221cc590c379ef524dd20584123`, based on the development head
`d80259062ca2ac3fda5aa62ef655f61433bbe1e2`. The runtime diff against the
planning commit is empty. The Rust addition is a mode of the benchmark
example. Its Python dependencies are installed in a separate research
environment. See the [commands, frozen protocol and implementation licenses](../../../scripts/copy-research/README.md).

## Evidence and cohorts

The public-domain NGA vessels pilot contains 1,000 indexed items and 191
unindexed negatives. The two historical cohorts each have 100 distinct
positive work proxies tested with nine query classes. Tuning has 95
negatives and historical validation has 96, for 995 and 996 first-pass
queries respectively. The exact historical plan and both generated query
manifest hashes matched the recorded values. Both cohorts are development
data. Their shared collection and repeated transformations limit inference.
The distinct 24-item generated stress index evaluates flat fills and shared
templates under known source identities. Its 48 queries are reported
separately. The external 10,000-image gate and independent final holdout
remain **BLOCKED**. [Dataset policy](../../datasets.md#nga-external-benchmark-review) · [Historical pilot](../../benchmarks.md#optimized-nga-pilot-replay-2026-12-13)

The frozen comparison manifests have SHA-256
`2c717b4af8e1c4b80bee4d502e4c7d0d13d21f4e85287531f5dc467c8ac2543f`
for NGA and
`6a85ab0dc9c2b871c98e69d48cebbf33c044102bf253376b312bd5ccf13d2b8a`
for generated stress. The evidence includes every query and repeat row,
index extraction timings, production SQL and HTTP results, full operating
point summaries, environment and verification logs. The bundle contains
metadata and numerical results only. [Evidence bundle](results.tar.gz) · [SHA-256](results.sha256)

```bash
cd docs/evidence/c2-1
sha256sum -c results.sha256
dest=$(mktemp -d)
tar -xzf results.tar.gz -C "$dest"
(cd "$dest" && sha256sum -c MEMBERS.sha256)
```

## What the scores show

The historical validation split has 100 positives per transform. Each cell
gives the number retrieved at ranks **1 / 10 / 100** at the method’s primary
threshold. The baseline’s production cutoff is Hamming distance 5 with a
50-result cap. PDQ uses distance 31 with quality at least 50. ORB and SIFT
use at least six surviving correspondences.

| Transform | SHA-256/pHash | PDQ | ORB | SIFT |
| --- | ---: | ---: | ---: | ---: |
| Exact bytes | 100/100/100 | 96/96/96 | 100/100/100 | 100/100/100 |
| Resize | 100/100/100 | 89/89/89 | 99/99/99 | 100/100/100 |
| JPEG | 100/100/100 | 96/96/96 | 100/100/100 | 100/100/100 |
| Resize + JPEG | 100/100/100 | 89/89/89 | 99/99/99 | 99/100/100 |
| Crop | 0/0/0 | 0/0/0 | 100/100/100 | 100/100/100 |
| Overlay | 28/28/28 | 89/89/89 | 100/100/100 | 100/100/100 |
| Simulated screenshot | 0/0/0 | 0/0/0 | 100/100/100 | 100/100/100 |
| 90° rotation | 0/0/0 | 0/0/0 | 100/100/100 | 100/100/100 |
| Extreme resize + compression | 40/40/40 | 1/1/1 | 0/0/0 | 5/6/6 |

| Primary threshold | Correct first / 900 positives | Top-1 precision | Tuning negatives with hits | Historical validation negatives with hits |
| --- | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 468/900 | 468/468 | 0/95 | 0/96 |
| PDQ | 460/900 | 460/460 | 0/95 | 0/96 |
| ORB | 798/900 | 798/827 | 16/95 | 29/96 |
| SIFT | 804/900 | 804/894 | 89/95 | 85/96 |

The positive and precision columns use historical validation. Each negative
query counts once when it returns any hit. For zero hits, the one-sided 95%
binomial upper bounds under independence are 3.10% for 95 and 3.07% for 96
negatives. The full summaries include both splits, every threshold, Wilson
intervals for each positive class and exact upper bounds for negative
fractions. The sample design supports treating those intervals as
conditional references.

On historical validation, the cutoff-free pHash ranking put the target in the first 100 for
87 crops and 93 simulated screenshots. The production cutoff accepted
zero in either class. Increasing the distance to 8 elsewhere in the sweep
recovered 105 additional correct first results across positive transforms
and accepted 5/96 negatives. At distance 12 it accepted 45/96 negatives.

PDQ at distance 31 recovered 89 overlays in each split, compared with 25
and 28 for pHash. It missed four historical validation exact originals that
fell below the PDQ quality floor. It missed all rotations, crops and
simulated screenshots at that point. Its positives and abstentions reflect
the standalone hash and quality gate.

ORB at six correspondences found all historical validation crops, rotations,
screenshots and overlays. It accepted 16/95 tuning negatives and 29/96
historical validation negatives. At the predeclared sweep point of 16
correspondences, ORB accepted 1/95 and 0/96 negatives while returning 783
and 788 correct first results across the 900 positives in each split.
At the primary point ORB returned zero extreme-transform targets. All 200
32-pixel queries had zero detected ORB features.

SIFT produced no features on two of the 100 historical validation extreme
queries. At the stricter sweep
point of 24 it accepted 1/95 and 0/96 negatives and correctly ranked first
for 750 and 749 of 900 positives. The same sweep point for ORB returned
765 and 762 correct first results with zero observed hits among the
negatives of either historical split. Both local methods rely on how much
usable detail survives the edit and can match repeated landmarks from
different works.

### Generated stress cohort

Each row has six queries. Positive rows show correct first results.
Negative rows show the number of queries with any accepted hit.

| Generated stratum and query | SHA-256/pHash | PDQ | ORB | SIFT |
| --- | ---: | ---: | ---: | ---: |
| Flat exact | 6 | 0 | 0 | 0 |
| Flat crop | 0 | 0 | 0 | 0 |
| Flat rotation | 0 | 0 | 0 | 0 |
| Flat negative | 0 | 0 | 0 | 0 |
| Shared-template exact | 6 | 6 | 6 | 6 |
| Shared-template crop | 0 | 0 | 6 | 6 |
| Shared-template rotation | 0 | 0 | 6 | 6 |
| Shared-template negative | 2 | 2 | 6 | 6 |

SHA-256 supplied the six flat exact matches. All methods abstained on the
flat edits under their eligibility or feature requirements. The local
methods still accepted six of six hard negatives at their tested threshold
of 24. For example, `shared-template-12` has its own central motif and
reuses the frame and landmarks. It received unrelated local hits from both
methods. Correspondence counts retrieve candidates. Verification would
require evidence from the actual region of shared content and evidence
that it discriminates between template similarity and a common source.
This experiment measures correspondence scoring on its own.

## Resource scope

One method ran at a time, CPU only, on x86-64 Linux 6.18.64 and AMD EPYC
9V74. The executor exposed `cpu.max=200000 100000` and
`memory.max=8589934592`, with CPUs `0-2` in the effective cpuset. The
workspace had 6,073,749,504 bytes available on an 8,417,406,976-byte
filesystem when measurement began. The build used Rust 1.96.0 and the
locked release profile. The comparison used CPython 3.12.14, NumPy 2.3.5,
PDQ binding 0.2.10 and OpenCV 4.13.0 (`4.13.0-1-gb4c5ec4042`). OpenCV
used its CPU path with one thread and OpenCL disabled. The wheel build
advertises pthreads, IPP 2022.2 and CPU dispatch through AVX512-SKX.

Local query timings include verified file reads. Extraction covers decoding
and descriptor generation, including the normal core evidence work for
pHash. Retrieval includes ranking up to 100 eligible candidates in memory.
The repeat uses four seeded rows per transform in each historical split.
Process initialization and descriptor index creation precede the first
query, and filesystem cache was left intact. Evidence includes the first
query and index build time. CPU and peak RSS cover each full method process
across both historical splits. The Python runner loads the same research
libraries for all four methods. Its reaped pHash helper peak is recorded
independently, and the two process peaks cannot be summed into a concurrent
peak. Archive bytes include mappings and index metadata. Decode and search
scopes for production SQL and authenticated loopback HTTP appear separately.

| Method | Extraction p50 / p95 (ms) | Retrieval p50 / p95 (ms) | Local query p50 / p95 (ms) | Warm local p50 / p95 (ms) | Index build (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 0.98 / 1.91 | 0.07 / 0.11 | 1.21 / 2.40 | 1.07 / 1.98 | 1.27 |
| PDQ | 2.48 / 6.32 | 0.10 / 0.18 | 2.79 / 6.80 | 2.62 / 6.12 | 2.83 |
| ORB | 2.02 / 5.06 | 86.56 / 99.62 | 89.57 / 104.55 | 91.18 / 100.76 | 2.10 |
| SIFT | 17.83 / 40.66 | 172.04 / 207.33 | 191.76 / 241.65 | 196.90 / 232.79 | 26.67 |

| Method | CPU seconds, both splits and index | Peak RSS (KiB) | Descriptor payload bytes, 1,000 assets | Index file bytes |
| --- | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 4.86 (1.24 runner + 3.62 helper) | 64,224 runner and 64,224 helper | 8,000 | 41,766 |
| PDQ | 10.88 | 80,712 | 32,000 | 65,766 |
| ORB | 167.93 | 84,812 | 2,967,072 | 3,003,844 |
| SIFT | 380.41 | 213,632 | 45,159,424 | 45,196,196 |

There are 996 first-pass and 40 warm-repeat queries in the historical
validation latency columns. The first local query after index build took
1.63, 4.34, 90.88 and 111.95 ms for pHash, PDQ, ORB and SIFT, respectively.
Every repeat reproduced its first-pass ranking. All four methods recorded
zero query failures over both development splits and generated stress.

## Production replay

The isolated parser and production SQL agreed with the offline baseline on
every ranked digest, distance and query eligibility flag across 1,991
queries. All 40 authenticated HTTP samples agreed with SQL. PostgreSQL 16.16
held exactly 1,000 approved assets and used 36,928,535 bytes on disk. The
database container reported the shared 8 GiB and two-CPU limits despite the
request for a 512 MiB and one-CPU container envelope. SQL timings exclude
parser execution. HTTP timings include request processing, decode, SQL and
response parsing on loopback.

| Historical split | SQL queries | SQL p50 / p95 (ms) | HTTP queries | HTTP p50 / p95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Tuning | 995 | 0.95 / 1.59 | 20 | 8.74 / 10.26 |
| Validation | 996 | 1.17 / 2.21 | 20 | 8.48 / 12.02 |

A separate fresh-database repetition captured Linux `wait4` accounting and
again passed SQL parity and HTTP agreement. The benchmark and its reaped
parser children used 4.25 CPU seconds and 11,940 KiB peak RSS in tuning, and
3.93 CPU seconds and 11,796 KiB in historical validation. The server and its
reaped children used 1.23 CPU seconds and 26,676 KiB peak RSS over a 21.84 s
lifetime that included ingest and HTTP investigations. The artifact carries
the second replay’s binary hashes and resource wrapper. The wrapper runs as
`python3 measure-process.py RELATIVE_EXECUTABLE [ARGS...]` with `C2_BIN`
pointing to the real binaries and `C2_RESOURCES` set to an output JSONL path.
Only the benchmark and server commands went through the wrapper.

The initial staging used a symlink to the local reviewed cache. The importer
rejected its resolved asset path because it escaped the manifest directory.
The successful replay copied the approved files inside the staging
directory, verified the same hashes and used a fresh database. The raw
evidence records the setup failure and successful retry. Both production
verifier runs returned exit 1 with status **BLOCKED** solely for the
external corpus, untouched validation and negative-group prerequisites.

## Verification

| Check | Result | Evidence |
| --- | --- | --- |
| C2.1 comparison | **PASS** | Four methods, both frozen development splits and generated stress, with primary and cutoff-free ranking, repeated samples and raw rows. |
| Production baseline and regression | **PASS** | Parser/SQL parity for 1,991 pilot queries, HTTP agreement and 30 Rust tests against disposable PostgreSQL. |
| Cargo verification | **PASS** | Formatting, Clippy with warnings denied, locked debug and optimized workspace builds and optimized benchmark example. |
| Benchmark gates and input integrity | **PASS** | Seven benchmark-gate tests and a generated-only byte-change probe. The comparison exited 1 and retained the rejected query and all other requested rows. |
| Optimized parser and loopback worker TLS | **PASS** | Seccomp, file-descriptor and resource controls, 110 decode or rejection cases, and worker certificate and origin checks. |
| Optimized synthetic smoke | **PASS** | 100/100 exact and 100/100 near, 0/100 negative hits, 0.73 ms SQL p95, 8.73 ms HTTP p95 and authenticated HTML. |
| RustSec | **PASS** | `cargo-audit` 0.22.1 against advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b`. Zero reported vulnerabilities and three unmaintained transitive dependencies in the production lockfile. |
| External acceptance | **BLOCKED** | 1,000 approved indexed images and historical negative splits of 95 and 96. A new independent final cohort is pending. |

The first local verification run filled the workspace filesystem while
linking debug binaries after the 30 tests passed. The linker, fixture
checks and a later container start failed under disk exhaustion. Clearing
the task-generated debug caches and using one build job allowed the
affected checks to finish. The bundle retains initial failure logs and
successful retry exit codes.

Repository skills applied were `benchmark-integrity`,
`evidence-driven-review`, `complexity-reduction`, `root-cause-investigation`
and `release-verification`. The relevant code review covered fixture
eligibility and digests, cohort isolation, rank and threshold semantics,
failure retention, and the runtime dependency boundary. The verification
scope is C2.1 and the affected runtime paths.

## Research decision

Retain the production SHA-256/pHash path and its cutoff. ORB is the more
practical classical reference for spatial transforms in this pilot. Its
exhaustive scan took roughly half SIFT’s retrieval p95 and stored about
one fifteenth of the descriptor payload. Both were sensitive to landmarks
shared by independent works. PDQ’s overlay gain came with lower resize
and exact recall at the tested point. All methods fell below the 80%
extreme-transform research objective on both splits.

For the next decision, compare the authorized CPU-only learned descriptors
in C2.2 on the same frozen development protocol, including the shared-template
and flat stress cases. Require evidence on extreme edits and hard negatives
before spending time on a combined retrieval and verification experiment.
Reserve newly reviewed work families for the eventual final evaluation.
