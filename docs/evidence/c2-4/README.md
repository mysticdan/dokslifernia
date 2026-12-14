# C2.4 descriptor ablation, hybrid retrieval and dataset readiness

The [protocol](protocol.md) was committed before rendering and scoring.
The scored checkout was `6ce0acd1f5fc86a8f10997b3a8ecbf750fb91421`. The locked release benchmark
SHA-256 was `6901bea9289e12b8f042e236fc4a4324db188e4b5ca21ab00b098118eb7e548f`. The [plan checksum](plan.sha256) pins
the query and gallery inputs. Two renders produced identical plans.
The overlapping encodings, target digests and decoded raster digests
matched the archived development plans. The study used 1,000 reviewed
NGA gallery vessels, 100 positive and 95 negative tuning families,
100 positive and 96 negative historical validation families, and a
separate 14-entry generated gallery with 26 query sources. There were
9,384 NGA and 624 generated first-pass queries across 24 encodings.
The transformed negatives use the same operations as the positives.
The independent final holdout stayed sealed.

## What the ablation isolates

The experimental RGB and luma descriptors share the 32 × 32 triangle
render and eligibility guard. Each pools 8 × 8 pixels per cell. RGB
stores three integer sums and luma stores one sum after image-crate
Rec. 709-weighted conversion of RGB8. Each sum lies in 0–16,320 and
squared distances accumulate in `i64`. Luma here is the weighted
encoded channel value. For a cell RGB difference vector `d` and
weight vector `w`, squared RGB distance decomposes into
`(w·d)² / ||w||²` and the residual squared chroma distance. Per-pixel
integer conversion can shift a pooled luma difference by less than 64
channel units. The ablation removes the residual chroma dimensions
while keeping cell layout. It changes both information and the score
scale. Each candidate therefore uses its own cutoff from the same
tuning rule.

Haar pools a finer 8 × 8 grid of 4 × 4 luma sums. For an orthonormal
Haar transform `H`, its DC coefficient represents the sample mean.
Removing DC and normalizing the surviving coefficients is equivalent
to transforming the centered unit-norm grid. Consequently
`||H x - H y||² = ||x - y||²` for centered unit vectors. The integer
implementation uses a common factor of eight across coefficients,
which cancels in normalization. The independent centered-grid oracle
agreed to the predeclared `1e-12` tolerance on 324 ordered pairs
of seeded, ramp and impulse grids. Constants and pooled checkerboards
exercise the zero-norm branch. Quantizing each coefficient at 16,384
allows an embedding-pair rounding error of at most `sqrt(n)/16,384`
in Euclidean norm, and at most `2*d*e + e²` in squared distance for
true distance `d` and that rounding bound `e`. The tests checked
63 Haar and 64 spatial dimensions. Numerical ties can change after
quantization.

The continuous DCT compares 35 non-DC coefficients of the low 6 × 6
frequency block on the 32 × 32 luma raster, normalized after
coefficient selection. It changes the subspace and normalization
relative to Haar. Haar's full-coefficient results measure a centered
normalized spatial representation of its pooled grid. A weighting
test would change that metric. The earlier evidence identifies no
specific band to weight, so C2.4 deferred that ablation.

## Ablation and hybrid results

These are accepted Recall@10 out of 100 positives and negative
queries with any accepted result out of 96 in historical validation.
Byte identity is enabled for the production baseline and both
hybrids. The per-query archive includes raw and accepted Recall@1,
@10 and @100, first result and unique assignment, precision, wrong
assignments, coverage, tie abstention, raster ambiguity, latency,
and paired wins/losses by cohort, source, stratum and edit.

| Edit | SHA-256/pHash | DCT | RGB | Haar | Luma | Hybrid union | Hybrid corroboration |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 | 100 / 1 | 100 / 5 | 100 / 1 |
| Resize | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 | 100 / 1 | 100 / 5 | 100 / 1 |
| JPEG 65 | 100 / 0 | 100 / 3 | 100 / 5 | 100 / 1 | 100 / 1 | 100 / 5 | 100 / 1 |
| Resize + JPEG | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 | 100 / 1 | 100 / 5 | 100 / 1 |
| Full JPEG 20 | 94 / 0 | 99 / 1 | 100 / 3 | 100 / 1 | 100 / 1 | 100 / 3 | 100 / 1 |
| Tiny JPEG 20 | 40 / 0 | 80 / 1 | 99 / 3 | 75 / 1 | 98 / 0 | 99 / 3 | 99 / 1 |
| Brightness | 99 / 0 | 98 / 2 | 0 / 0 | 98 / 1 | 0 / 0 | 99 / 0 | 99 / 0 |
| Color cast | 100 / 0 | 100 / 3 | 0 / 0 | 100 / 1 | 0 / 2 | 100 / 0 | 100 / 0 |
| Grayscale | 100 / 0 | 100 / 2 | 1 / 0 | 100 / 1 | 100 / 1 | 100 / 0 | 100 / 0 |
| Crop | 0 / 0 | 0 / 0 | 3 / 2 | 0 / 0 | 2 / 1 | 3 / 2 | 3 / 0 |
| Rotation 15° | 0 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 1 |
| Rotation 90° | 0 / 0 | 0 / 0 | 5 / 2 | 0 / 0 | 2 / 0 | 5 / 2 | 0 / 0 |
| Reflection | 0 / 0 | 7 / 0 | 27 / 4 | 11 / 0 | 11 / 1 | 27 / 4 | 0 / 1 |
| Screenshot | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Center occlusion | 12 / 0 | 3 / 2 | 0 / 0 | 3 / 1 | 0 / 0 | 12 / 0 | 12 / 0 |
| Rotation + mask + JPEG | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Luma's fixed squared cutoff was 351,950. The nearest eligible
tiny-JPEG tuning negative was at 351,951 among 95 negatives. Luma
recovered 98 tiny-JPEG positives, with 59 paired wins and one loss
against pHash. It used one third of RGB's descriptor bytes and reduced
the three RGB negative returns to zero in that cell. Conditional Wilson
95% recall was 93.0–99.4%. Zero hits in 96 negatives still gives a
3.07% one-sided 95% upper bound under independent sampling.

Luma improved raw Recall@10 from 65 to 100 for grayscale and from
50 to 97 for color cast. The color-cast recovery stayed below its
acceptance point, with two wrong first assignments on positives and
two negative assignments. Brightness remained poor for both
uncentered methods (raw 5 for luma and 6 for RGB). This separates
chroma sensitivity from the effect of an uncentered intensity shift.
The normalized DCT and Haar retrieved 100 raw targets at ten for the
brightness cell. RGB retained more geometry information on this cohort
(84 raw at ten for reflection versus 75 for luma, and 80 versus 53
for 15° rotation). The study uses one source stratum, so these effects
need confirmation outside vessels.

The hybrid union kept RGB's 99 extreme hits and all three negative
returns. Corroboration kept the 99 hits and reduced negatives to one,
with 99% first-assignment precision, versus 100% for pHash and luma
on their smaller sets of accepted queries. One negative in 96 is
1.04%, above the 1% screen, with a conditional upper bound of 4.85%.
Neither arm improved on RGB's accepted extreme recall. Corroboration
also reduced RGB's 27 accepted reflections to zero. Interleaving
improved screenshot raw Recall@10 from 54 to 63 against pHash, with 16
wins and seven losses, but there were zero accepted targets. It lost
four raw occlusion targets from the pHash list. A passing but
conflicting branch led to one extra assignment abstention on
brightness. Both policies fail the frozen retain rule.

Across the 24 validation cells, pHash had one negative return from one
source, RGB had 59 from five, luma had 15 from three, the union had 60
from six, and corroboration had 13 from three. One source accounts for
14 RGB, 12 luma and 11 corroborated returns across repeated edits.
These totals describe recurrence. Each cell retains its own denominator.
pHash passed 15 of 24 cells under the descriptive 90% recall and 1%
negative screen. Luma passed one and each hybrid passed five.
No method passed the full screen. Exact, resize and recompression
still met their mandatory quality targets for historical pHash.
The P0-C population and deployment requirements have separate gates.

The generated shared frame produced six out of six pHash and four
out of six luma negative candidate returns under blur. Both hybrids
returned six. Occlusion and the rotated compound erased source
differences for 14 generated observations in each cell. The two hybrid
acceptance rules and all standalone fixed cutoffs abstained there,
while raw rankings were able to return a candidate for each of the
14. A unique assignment and branch agreement can still be wrong when
shared image regions dominate the available evidence.

## Bounded geometry comparison

The deterministic sample uses 20 positive and 20 negative NGA
validation families per edit against the full 1,000-image gallery.
The separate generated sample has eight positive and six negative
shared-template or collision sources per edit against the 14-image
gallery. Each runner scored 378 first queries and 126 warm repeats.
ORB and SIFT use the archived 96-descriptor limit and 0.75
nearest-neighbor ratio. Their counts are descriptor correspondences
with unique target indices. The experiment measures their geometric
tolerance without fitting a spatial model. SSCD uses the checked MIT
checkpoint and its own 320 × 320 input normalization. These are the
archived detector-specific pipelines on the same encoded bytes.
[SSCD model, digest and rights](../c2-2/README.md)

Each cell gives accepted Recall@10 out of 20 and negatives with
accepted candidates out of 20. The pHash and RGB columns use
the same sampled queries and their existing cutoffs.

| Edit | pHash | RGB | ORB at 16 | SIFT at 16 | SSCD at 0.80 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Crop | 0 / 0 | 2 / 0 | 20 / 0 | 20 / 0 | 20 / 0 |
| Screenshot | 0 / 0 | 0 / 0 | 20 / 0 | 20 / 0 | 9 / 0 |
| Rotation 90° | 0 / 0 | 1 / 0 | 20 / 0 | 20 / 1 | 0 / 0 |
| Rotation 15° | 0 / 0 | 0 / 0 | 20 / 0 | 20 / 0 | 2 / 0 |
| Reflection | 0 / 0 | 7 / 0 | 1 / 0 | 8 / 1 | 20 / 0 |
| Squeeze | 20 / 0 | 20 / 0 | 19 / 0 | 20 / 0 | 20 / 0 |
| Rotate + mask + JPEG | 0 / 0 | 0 / 0 | 3 / 0 | 11 / 0 | 0 / 0 |

ORB at 16 had 20 matched gains against pHash on each of crop,
screenshot and the two rotations, and lost one squeeze result.
Its lower cutoff of six recovered 13 compound and four reflection
targets but returned four rotation and five 15° negative matches
out of 20, among other errors. At 16 it still accepted four of
six generated negatives in each of screenshot and 90° rotation.
SIFT at 16 gained eight accepted compound targets over ORB and
accepted all six generated negatives in that cell. It uniquely
assigned seven of the eight positive erased observations to the wrong
source. Across the 14 indistinguishable generated observations it
assigned all 14. At cutoff six it returned 17–20 of the 20 matched
NGA negatives per tested edit. That pattern rules out an acceptance
rule based solely on local descriptor counts.

SSCD recovered every raw geometry target within ten in
six cells and 18/20 in the compound cell. Its fixed point accepted
all 20 mirrored targets but zero 90° and compound targets. At 0.75
the detector accepted 16 screenshots, ten 15° and two 90° targets,
with zero matched NGA negatives in these seven small cells. SSCD at
0.80 accepted all six generated negatives on crop, mirror and
squeeze. No zero-of-20 result supports a 1% population error claim.
Its conditional upper bound is 13.9%, and repeated edits share the
same underlying 20 families per side.

## Resource measurements

The locked release example ran on Linux x86-64, AMD EPYC 9V74,
Rust 1.96.0 and Python 3.12.14 under a two-CPU quota and an 8 GiB
cgroup limit. One query was in flight per run. Native extraction
includes decoding and feature calculation. The baseline also
includes core inspection and the experimental dimension preflight.
Retrieval is the in-memory scan and rank, including interleaving
for the hybrid. Local time includes file I/O, digest validation and
IPC. The filesystem cache was kept. The timing rows use 9,384 NGA
first queries per method. The evidence includes 384 NGA and 432
generated warm repeats per native method.

| Method | Extract p50 / p95 ms | Retrieve p50 / p95 ms | Local p50 / p95 ms | CPU / wall s | Peak RSS KiB | NGA payload / reserved bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 1.337 / 2.387 | 0.022 / 0.047 | 1.752 / 3.356 | 22.73 / 23.99 | 57,844 | 8,000 / 48,000 |
| DCT | 1.167 / 1.760 | 0.039 / 0.068 | 1.463 / 2.259 | 20.10 / 20.17 | 58,080 | 70,000 / 104,000 |
| RGB | 1.168 / 1.750 | 0.045 / 0.077 | 1.465 / 2.230 | 19.79 / 19.91 | 57,976 | 96,000 / 130,000 |
| Haar | 1.184 / 1.788 | 0.055 / 0.105 | 1.518 / 2.388 | 20.87 / 20.96 | 58,100 | 126,000 / 160,000 |
| Luma | 1.161 / 1.688 | 0.029 / 0.043 | 1.411 / 2.080 | 19.13 / 19.15 | 57,972 | 32,000 / 66,000 |
| Hybrid | 2.493 / 3.678 | 0.065 / 0.116 | 2.791 / 4.160 | 29.37 / 29.45 | 57,972 | 120,000 / 152,000 |

CPU includes the runner and reaped helpers across both galleries,
including index construction and evidence writing. Peak RSS is the
largest reported process maximum. Hybrid descriptor storage includes
the option fields and alignment of the two descriptors. The gallery
reservation includes digests and eligibility. The hybrid measured
4.36 µs interleaving p95, 3.65 µs union verification p95, and
3.05 µs corroboration p95. Its extra cost is concentrated in the two
descriptor extractions. The local timing includes both verifiers.
The experimental gallery exists in memory. The archive records raw
phase timings, index build durations and resource samples.

| Geometry method | Extract p50 / p95 ms | Retrieve p50 / p95 ms | Local p50 / p95 ms | CPU / wall s | Peak RSS KiB | NGA descriptor bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ORB | 3.88 / 11.04 | 90.36 / 150.05 | 95.38 / 175.69 | 37.47 / 37.41 | 78,584 | 2,967,072 |
| SIFT | 28.70 / 63.88 | 179.50 / 238.20 | 208.83 / 278.33 | 101.75 / 101.94 | 166,376 | 45,159,424 |
| SSCD | 224.53 / 269.05 | 0.38 / 0.65 | 225.65 / 270.98 | 362.77 / 364.08 | 642,912 | 2,048,000 |

Geometry latencies use the 280 NGA first queries per method. The CPU
and process RSS cover both galleries and the warm repeats. ORB and
SIFT spent most query time on full-gallery matching. SSCD spent most
on extraction and took 240.04 seconds to build the NGA index. The
MIT-licensed 98,791,638-byte checkpoint took another 1.74 seconds to
verify and load. The array payloads omit Python container overhead,
which contributes to process RSS. The largest sampled shared cgroup
usage across the study was 4,543,803,392 bytes (4.23 GiB), including
shared cache. No OOM event occurred. These offline measurements
cannot establish production SQL or HTTP latency.

## Dataset handoff and gates

The queue still contains 393 pending records across four sources and
ten strata, including 354 presumed photographs, 33 digitized artworks
and six remote-sensing candidates. There were zero new human approvals,
zero new approved renditions in staging, zero new real-world index
entries and zero new real-world evaluations. Existing priority goes
to photography and varied subject matter. The full packet-to-cohort
workflow ran with generated test fixtures. It covered two sources,
two strata, a curator-style independent hard-negative link, a
same-family natural variant, immutable byte identity, repeated staging,
one- and two-entry galleries and a 1,024 × 768 rendition. The full
offline CLI also completed all six native scoring methods and summary
readback on a generated two-entry gallery. These fixtures exercise
validation and contain only synthetic review labels.

The research decoder supports 4,096 pixels per axis and 6 million
pixels, with a 10 MiB file cap and 128 MiB decoder allocation budget.
Tests covered wrong digest/dimensions, out-of-root staging, exact
rendition and original-family conflicts, unsupported and truncated
formats, and above-limit bytes or pixels. The private stage keeps
reviewed bytes and explicitly derived edits in digest-pinned files.
A 400-pixel working rendition bounds the cost of controlled edits.
It preserves the original approved rendition as the exact input and
leaves natural variants individually bound to their reviewed bytes.
Production decoding and ingestion retain their existing isolated
boundary. [Private workflow and commands](../../../datasets/c2-3b/README.md#score-a-frozen-c24-development-cohort)

| Gate | Status | Evidence |
| --- | --- | --- |
| Private dataset handoff and variable gallery | **PASS** | Generated fixture workflow, larger-image tests, repeatable stage and scoring, and focused hosted CI steps. |
| Descriptor, hybrid and geometry execution | **PASS** | Frozen historical and generated panels, zero scored query failures, warm parity, and summary recounts. |
| Development quality | **FAIL** | No native method cleared every validation cell. Both hybrids violated the predeclared retention rule. Shared-template negatives constrain local and learned verification. |
| Expanded approved real-world evaluation | **BLOCKED** | Exact human-approved renditions and signed family/role decisions are missing. |
| P0-C acceptance | **BLOCKED** | The approved external index remains 1,000 of 10,000. The independent final corpus and negative-family gate remain open. |
| Independent final evaluation and production integration | **NOT RUN** | C2.4 studied the existing development cohorts. |
| Production SQL/HTTP replay, public deployment and release verification | **NOT RUN** | Local offline measurements and scoped workspace tests provide the C2.4 evidence. |

## C2.5 decision

| Candidate | Decision |
| --- | --- |
| SHA-256 and pHash at distance 5 | **Retain** as the minimal architecture. SHA-256 supplies byte identity. pHash carries the ordinary photometric reference and existing cutoff. |
| Spatial luma | **Retain as the severe-edit comparator.** Tiny JPEG recall nearly matched RGB with fewer observed false matches and a smaller descriptor. Tone and template failures prevent enabling an acceptance branch. |
| Spatial RGB | **Retain as an offline comparator.** Reflection and crop ranks justify comparison. Fixed-point false returns and tone regressions rule out a default component. |
| Continuous DCT and full Haar | **Defer integration.** Keep their normalized comparators for attribution. Neither exceeded luma's severe-cell quality. Haar rotation ranks did not translate to accepted targets. |
| ORB at 16 | **Retain as a geometry research comparator.** Test separately on a bounded candidate list after documenting shortlist ceiling and evaluating approved hard negatives. The shared-template returns prevent acceptance. |
| SIFT | **Reject as an additional component here.** It recovers more compound and reflected queries than ORB, with substantially greater descriptor cost and persistent template confusion. |
| SSCD | **Defer.** The model offers a comparison for geometry but its CPU and checkpoint costs require better acceptance evidence. |
| pHash/RGB union and corroboration | **Reject both policies.** Corroboration removes some RGB false returns but still adds errors over pHash and adds no tiny-JPEG recall over standalone RGB. |

Use native Rust and PostgreSQL with SHA-256, existing pHash and linear
lookup. Keep candidate retrieval, acceptance, ambiguity and abstention
explicit. The next comparison requires curator-approved photographed
scenes and independent near-lookalikes. Neither passing a threshold nor
agreement identifies a source or establishes factual provenance.

## Verification and reproducibility

Local checks passed with the locked toolchain and disposable
PostgreSQL 16. The workspace suite ran 30 tests, including four
isolated parser tests. The release benchmark example ran 11 tests.
Python passed seven dataset, four transformation, six quality, five
candidate, seven benchmark-gate and six learned-descriptor tests.
Both pinned Python environments passed `pip check`.
The existing ranker exactly reproduced 7,089 earlier first-pass
observations per method for pHash, RGB, DCT and Haar. The hybrid
summary independently reconstructs both Rust acceptance policies
from the standalone ranks and checks first and warm policy parity.

The generated RGBA16 probe decoded 4,096 × 1,464 pixels with
53,020 KiB peak RSS and 54 ms CPU. It rejected 4,096 × 1,465 and
4,097 × 480 pixels. The smaller 480 × 480 probe used 10,880 KiB peak
RSS and 6 ms CPU. The evidence includes fixture generation and
observed results. Actual new-rendition compatibility awaits the
approved byte handoff.

The initial Git fetch needed the managed Cloud proxy outside the
command sandbox. Intermediate Rust builds surfaced a Rust 2021
syntax restriction and missing type annotations. Those build errors
were corrected before the scoring runs. Rendering, scoring and
recount completed with zero query failures.

```sh
cargo fmt --all -- --check
cargo clippy --release --locked --offline --workspace --all-targets -j 2 -- -D warnings
cargo build --release --locked --offline --workspace -j 2
cargo build --release --locked --offline -p dokslifernia-server --example benchmark -j 2
cargo test --release --locked --offline --workspace -j 2
cargo test --release --locked --offline -p dokslifernia-server --example benchmark -j 2
DOKSLIFERNIA_TEST_BENCHMARK=target/release/examples/benchmark python3 scripts/test-dataset-review.py -v
python3 scripts/copy-research/test-transforms.py -v
python3 scripts/copy-research/test-quality.py -v
python3 scripts/copy-research/test-candidates.py -v
python3 scripts/test-benchmark-gates.py -v
"$sscd_python" scripts/copy-research/test-learned.py -v
```

For a full render and scoring replay use the
[replay commands](../../../scripts/copy-research/README.md#c24-ablation-hybrid-and-geometric-replay)
from the scored revision. For a numeric recount, use the following
commands in the checkout. The `classical_python` interpreter is the
isolated classical environment from the replay instructions.

```sh
set -euo pipefail
audit=$(mktemp -d)
lock="$PWD/docs/evidence/c2-4/plan.sha256"
(cd docs/evidence/c2-4 && sha256sum -c results.sha256)
tar -xzf docs/evidence/c2-4/results.tar.gz -C "$audit"
(cd "$audit" && sha256sum -c --quiet MEMBERS.sha256)
(cd "$audit/results" && sha256sum -c "$lock")
python3 "$audit/verification/check-revision.py" "$audit/results"
mv "$audit/results/summary.json" "$audit/native-published.json"
mv "$audit/results/geometry.json" "$audit/geometry-published.json"
python3 scripts/copy-research/study.py summarize "$audit" "$audit/results"
"$classical_python" scripts/copy-research/study-geometry.py summarize "$audit" "$audit/results"
cmp "$audit/native-published.json" "$audit/results/summary.json"
cmp "$audit/geometry-published.json" "$audit/results/geometry.json"
```

The [numeric archive](results.tar.gz) carries the frozen plan, index
diagnostics, query ranks, policies, phase timing, resource observations
and run identities. It also carries the decoder probes and executable
source-digest verification. The inputs remain in private staging.

Skills applied include scientific research, computer vision research,
dataset engineering, benchmark integrity, numerical correctness,
performance engineering, complexity reduction, evidence-driven
review, provenance integrity review, release verification and Cloud
Environment Runtime. The skills guided the frozen comparison,
curated handoff, distance oracle, paired replay, resource scope,
candidate selection and exact-revision publication.
