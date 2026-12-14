# C2.3b wavelet and dataset evidence

The native Rust **Haar experiment passed execution**. Its fixed development
operating point **failed the extreme quality screen** with 75/100 Recall@10
and 1/96 matched negative hits. Keep this implementation as an offline
comparator and defer advancement as a standalone candidate. Its full-size and
lossless tiny-copy results were strong on the vessel sample. Spatial edits
remained weak, false matches persisted on shared templates, and its gallery
cost was highest of the four methods tested.

The **dataset preparation passed** with 393 pending candidates across four
sources and ten subject strata, including a reproducible 100-item review
packet. Expanded evaluation is **BLOCKED** pending human approval of exact
renditions and a frozen new development split. The NGA-only run below used
no assets from the candidate queue.
[Review packet workflow and counts](../../../datasets/c2-3b/README.md)

## Frozen execution

The planning branch tip was `285d77e56e7ae5a5ac70448e60f05efd8e49f2e4`.
The descriptor, method version and protocol were committed before scoring
at `506f7dfcc0b6cf1f66b8df05f81cd6416ebf1581`. All four runs use that
revision, the same optimized benchmark binary with SHA-256
`1a076b93ddc24b6e43556674c45b954216f78aa5bfbfbece3a25a55915a853a0`, and
the regenerated C2.2c plan with SHA-256
`f4bf4f31903b6b91e02b78db9cc92cab54b40d0650d3a990216417314b575de1`.
The three comparator reruns matched all 12,738 prior C2.3 ordered query
rankings, eligibility flags and tie counts. The C2.3 archive still recounts
byte for byte. [Haar convention, bounds and commands](../../../scripts/copy-research/README.md#c23b-haar-comparison) · [Prior C2.3 evidence](../c2-3/README.md)

Each method indexed 1,000 historically reviewed NGA vessels and 14 generated
controls in separate galleries. The NGA cohorts contain 100 positive and
95 tuning or 96 validation negative groups. The standard replay requests
the nine historical positive classes and one held-out original per
negative. The paired replay crosses full/tiny resolution with PNG/JPEG
quality 20 and includes original bytes as its own control. Per method,
there are 1,991 historical queries, 2,085 paired or generated first queries
and 170 warm repeats. Across methods there were **16,984 query rows,
4,056 index rows and zero scoring errors**. The generated controls use
flat colors, similar templates and deliberately ambiguous observations.

The fixed selection rule took the closest distance among the **95 tuning
extreme negatives** and used the preceding integer as cutoff. Haar used
5,546,246, one below tuning query `18267-extreme`. The other cutoffs were
5 for pHash, 3,937,567 for DCT and 3,059,113 for RGB. The pHash production
point is independently retained in the report and coincides with its tuning
diagnostic. The same fixed policy applies to all cells. The cutoff returns at
most 50 ranks, so Recall@100 at the fixed point is within that cap. Raw
ranking retains 100, uses gallery digest order for leading ties and gives no
operating-point claim. Precision is the fraction of returned first results
that are correct within the stated query mix. The unique-first diagnostic
withholds a first assignment when the top score ties.

## Historical and paired validation

Hits are out of 100 positive groups per class. The three comparators in the
last columns show fixed-point Recall@10. The only historical negative cell
uses original bytes. The four spatial edits have no matched negative cells.

| Historical transform | Haar fixed Recall@1/10/100 | Haar raw Recall@1/10/100 | pHash @10 | DCT @10 | RGB @10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact bytes | 100/100/100 | 100/100/100 | 100 | 100 | 100 |
| Resize | 100/100/100 | 100/100/100 | 100 | 100 | 100 |
| JPEG | 100/100/100 | 100/100/100 | 100 | 100 | 100 |
| Resize + JPEG | 100/100/100 | 100/100/100 | 100 | 100 | 100 |
| Center crop | 0/0/0 | 34/62/94 | 0 | 0 | 3 |
| 90° rotation | 0/0/0 | 1/7/20 | 0 | 0 | 5 |
| Bottom overlay | 1/1/1 | 4/9/66 | 28 | 1 | 0 |
| Simulated screenshot | 0/0/0 | 5/18/71 | 0 | 0 | 0 |
| Extreme resize and JPEG | 75/75/75 | 100/100/100 | 40 | 80 | 99 |

Haar abstained on every crop, rotation and screenshot at the fixed point.
Absent a cutoff, these cells and the overlay had 66, 99, 95 and 96 incorrect
first results as listed by crop, rotation, screenshot and overlay. In the
extreme cell the 25 misses all had the target first in raw ranking and
fell outside the calibrated acceptance distance. At the fixed point Haar
had zero wrong-first positive assignments and zero leading ties in
historical or paired validation. Original-byte negative hits were
0/96 pHash, 2/96 DCT, 5/96 RGB and 1/96 Haar.

Each paired validation cell uses 100 positives and the same 96 held-out
negative sources. Each table entry gives Recall@10 hits and negative hits.
Haar's Recall@1 and @100 equal its Recall@10 in these cells.

| Paired transform | SHA-256/pHash | DCT | RGB | Haar |
| --- | ---: | ---: | ---: | ---: |
| Original bytes | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 |
| Full lossless PNG | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 |
| Full JPEG 20 | 94 / 0 | 99 / 1 | 100 / 3 | 100 / 1 |
| Tiny lossless PNG | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 |
| Tiny JPEG 20 | 40 / 0 | 80 / 1 | 99 / 3 | 75 / 1 |

In tuning, Haar returned 100/100 positives in the first four paired
cells and 65/100 on tiny JPEG. Negative hits in the same order were
1, 1, 1, 0 and 0 of 95. In validation, the same held-out `23452` Sugar
Bowl matched gallery `23449` Sugar Bowl in every cell. The frozen labels
treat them as separate object groups, and their underlying relationship
has no new independent review. Every one of those hits had a unique top
score. Haar's conditional first-result precision was 100/101 (99.01%) in
each non-extreme paired validation cell and 75/76 (98.68%) on tiny JPEG.
For the extreme negative fraction, 1/96 is 1.04%, with a one-sided 95%
exact upper bound of 4.85% under independent sampling. A Wilson 95%
interval for 75/100 recall under independent sampling is approximately
65.7%–82.5%. The sample is a curated vessel stratum and transformations
reuse source groups. Each reported fraction uses the denominator for a
single cell. Full per-cohort and per-stratum metrics and ranks are
in the archive.

Across the generated controls, Haar abstained on all 60 flat queries.
SHA-256 recovered the six flat originals. On shared templates, Haar had
6/6 correct first results and 6/6 false hits in each of the five cells.
Unique-first abstention removed none of those false hits. In the tiny JPEG
template cell RGB accepted zero of six negatives. The comparison changes
color, pooling and coefficient support together, so it leaves the individual
contribution of each design choice unresolved. On the collision
stratum, both gallery entries tied at the top on every Haar query, including the
two distinct original rasters. The two transformed rasters were identical
in the full JPEG and both tiny cells. Digest ordering yielded one correct
and one wrong first result per cell and 2/2 Recall@10. The unique-first
diagnostic abstained on all ten queries. The SHA-256 control recovered both
exact originals. These controls illustrate potential failures with six
negatives per shared-template cell and two positives per collision cell.

## Resource use

The four methods ran sequentially on Linux x86-64, AMD EPYC 9V74, pinned
Rust 1.96.0, CPython 3.12.14 and `image` 0.25.10. The cgroup quota was two
CPUs and 8 GiB. There was no GPU use or filesystem cache drop. Extraction
covers decode through the descriptor and includes the existing core
inspection for pHash. Retrieval covers the in-memory exhaustive ranking
and top-100 construction. Local timing includes file reads, digest checking,
IPC and parsing. Each row below uses the same 1,955 NGA paired first queries
and 80 warm repeats. These timings are offline.

| Method | Extract p50 / p95 ms | Retrieve p50 / p95 ms | Local p50 / p95 ms | Warm local p50 / p95 ms |
| --- | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 0.788 / 1.647 | 0.022 / 0.028 | 0.943 / 1.972 | 0.890 / 1.972 |
| DCT | 0.744 / 1.621 | 0.039 / 0.064 | 0.915 / 1.990 | 0.886 / 1.711 |
| RGB | 0.718 / 1.504 | 0.047 / 0.073 | 0.898 / 1.845 | 0.886 / 1.773 |
| Haar | 0.722 / 1.479 | 0.054 / 0.085 | 0.925 / 1.847 | 0.836 / 1.646 |

| Method | NGA index build s | Total CPU / wall s | Runner / helper peak RSS KiB | Descriptor bytes | NGA payload / reserved bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 1.245 | 7.039 / 6.975 | 79,336 / 79,336 | 8 | 8,000 / 48,000 |
| DCT | 1.051 | 7.101 / 7.045 | 79,596 / 79,596 | 70 | 70,000 / 104,000 |
| RGB | 1.034 | 6.985 / 6.913 | 79,596 / 79,596 | 96 | 96,000 / 130,000 |
| Haar | 0.979 | 6.888 / 6.788 | 79,468 / 79,468 | 126 | 126,000 / 160,000 |

CPU combines the runner and its reaped children across both galleries and
all 4,246 requests per method. Peak RSS describes each process scope. The
shared cgroup samples reached 1,941,729,280 bytes (1.81 GiB). The cgroup
lifetime peak was already 2,993,991,680 bytes before scoring and held
steady. No OOM events were recorded. Reserved gallery space includes
digests, eligibility and alignment. The NGA staging directory occupied
205,686,929 apparent bytes and generated controls occupied 594,410.
The optimized build target occupied 1,298,708,875 bytes when scoring started.
Haar's service latency and scaling capacity remain unmeasured.

## Evidence readback

The archive includes the frozen plan, four methods' run records, compressed
raw query and gallery rows, the complete summary, test logs and the
loopback production baseline replay. Raw results use zero-based gallery
positions. Exact pHash scores are 1. All perceptual scores are negative
integer distances or zero. Each method binds the checked-out source maps,
configuration and raw-file digests. Image bytes, descriptors and build
products stay in local staging. [Numerical archive](results.tar.gz) · [Archive checksum](results.sha256)

```bash
set -euo pipefail
stage=$(mktemp -d)
mkdir "$stage/archive" "$stage/prior"
for v in c2-1 c2-2c c2-3b; do
  (cd "docs/evidence/$v" && sha256sum -c results.sha256)
done
tar -xzf docs/evidence/c2-3b/results.tar.gz -C "$stage"
(cd "$stage" && sha256sum -c --quiet MEMBERS.sha256)
tar -xzf docs/evidence/c2-1/results.tar.gz -C "$stage/archive"
tar -xzf docs/evidence/c2-2c/results.tar.gz -C "$stage/prior"
(cd "$stage/archive" && sha256sum -c --quiet MEMBERS.sha256)
(cd "$stage/prior" && sha256sum -c --quiet MEMBERS.sha256)
mv "$stage/results/summary.json" "$stage/published-summary.json"
python3 scripts/copy-research/candidates.py summarize "$stage" "$stage/results" --protocol c2-3b
cmp "$stage/published-summary.json" "$stage/results/summary.json"
```

## Scoped handoff

| Gate | Status | Evidence |
| --- | --- | --- |
| Workstream A execution | **PASS** | The full frozen plan regenerated byte for byte. Four methods returned all requested ranks, and all warm-repeat rankings agreed. The raw bundle includes source, binary, manifest and run digests. |
| Haar quality screen | **FAIL** | 75/100 Recall@10 against a target of at least 80/100. One false hit in 96 matched negatives exceeds the 1% screen. Crop, rotation and screenshot had zero fixed-point returns on historical validation. |
| Workstream B preparation | **PASS** | Manifest regenerated byte for byte from the local snapshots, the private packet regenerated deterministically, and the actual production importer rejected the candidate schema with zero jobs queued. |
| Workstream B expanded evaluation and P0-C | **BLOCKED** | Zero new approvals and zero evaluated new assets. The separate pilot remains at 1,000 approved assets. The existing external verifier also requires a previously untouched validation cohort, 10,000 approved index images and at least 300 independently reviewed negative groups. |
| Rust correctness and build | **PASS** | Formatting, strict workspace Clippy, locked debug and optimized workspace builds, 30 workspace tests with disposable PostgreSQL 16.16 and six benchmark example tests. The example tests cover Haar arithmetic and bounds, input rejection and shared ranking. Five candidate, six paired quality and seven benchmark gate Python checks also passed. |
| Production baseline replay | **PASS** | Existing isolated parser and PostgreSQL search agreed on 1,955 matched and 1,991 historical pHash rankings. All 40 authenticated historical HTTP samples agreed with SQL. Both pilot acceptance checks exited 1 with the expected external BLOCKED verdict and no metric errors. |
| Parser and worker regressions | **PASS** | The optimized binaries passed Linux seccomp, descriptor and limit checks, 110 bounded decode/rejection cases and the trusted/untrusted loopback TLS controls. |
| Dependencies and frontend budget | **PASS** | RustSec 0.22.1 at advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b` found zero vulnerabilities and reported maintenance notices for `basic-toml`, `chrono` and `proc-macro-error`. The sparse index verified all 439 locked crates.io versions with zero yanks. Gzipped JavaScript was 16,979 bytes and CSS was 743 bytes. |
| RDCD | **BLOCKED** | Explicit checkpoint use terms are still required. |
| Release packaging, public edge and multi-host capacity | **NOT RUN** | C2.3b covers offline research and a disposable loopback control. |

For production pHash, matched quality SQL p95 measured 1.779 ms in tuning
and 1.708 ms in historical validation. Historical SQL p95 measured 1.411
and 1.557 ms, respectively. Historical HTTP full-query p95 measured
10.545 and 9.644 ms over 20 requests per cohort. PostgreSQL was 16.16 and
the replay database was 36,903,959 bytes. SQL excludes parser time. The HTTP
samples use the existing historical request mix on loopback. The first
readiness attempt preceded the listening socket, and the harness retry
succeeded. The default sandbox could not reach the Git proxy. The approved
Cloud command path reached GitHub and the Docker service.

Two auxiliary rejection assertions initially expected the wrong diagnostic
wording. Direct reruns confirmed the helper's changed-byte rejection and
the importer's unknown-schema rejection with an empty job table. The
verification logs preserve the initial mismatches and corrected results.
The published implementation and numeric measurements required no change.

Applied skills were benchmark-integrity for cohort isolation and denominators,
evidence-driven-review for source and row reconciliation, complexity-reduction
for the offline example and fixed linear scan, provenance-integrity-review for
approval and exact-digest separation, root-cause-investigation for rejection
and network diagnostics, and release-verification for the local gates and
remote branch handoff.
