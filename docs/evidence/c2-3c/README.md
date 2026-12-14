# C2.3c extended transformations and dataset readiness

**Execution PASS.** Four existing methods scored 12 additional edits on
the reviewed NGA development pilot and separate generated controls.
**Quality FAIL.** Every method missed the fixed development screen on
at least four validation cells. pHash passed eight cells. **Review
tooling PASS.** The four-source queue can be resumed and frozen after
human review. **Expanded evaluation BLOCKED.** All 393 candidates
remain pending. [Frozen protocol](protocol.md) · [Private review workflow](../../../datasets/c2-3b/README.md#resumable-private-review-c23c)

## Frozen comparison

The scored revision was `e2c44b8dee3a2554f0f326138e95448405a5714b` and
the optimized benchmark binary SHA-256 was
`a1f5b9b3fc6e0a349220e5450a68bc3217509bc7a2f0f03ca57125ff1f87574e`.
The protocol and 5,004 first-pass query records were committed or
digest-pinned before scoring. The plan binds the archived C2.3b galleries
and labels, every edited file and decoded raster digest, dimensions,
method cutoffs, and timing and screen settings. The render manifests
from two preparations matched byte for byte for both corpora. No
cutoff was fitted with the new scores. [Frozen plan digest](plan.sha256)

The four methods indexed the same 1,000 NGA vessels and 14 generated
fixtures in separate galleries. Each edit used 100 positive sources and
95 held-out negatives in tuning, 100 and 96 in historical validation,
and the 26 generated control sources. There were 21,648 query rows
including 1,632 warm repeats, 4,056 gallery rows and zero scoring errors.
All warm rankings, eligibility decisions and leading tie counts matched
their first observations. The independent final holdout is reserved.

### Recall and false matches on historical validation

Each new-edit entry is fixed Recall@10 hits out of 100 and negative
queries with any return out of 96. A single negative hit is 1.04%.
The first-return precision denominator includes wrong first results on
positives and all accepted negatives. The raw top-100 and fixed top-50
rankings use digest order for ties. The pHash exact-byte control retains
SHA-256 priority.

| New edit | pHash | DCT | RGB | Haar |
| --- | ---: | ---: | ---: | ---: |
| Brightness +32 | 99 / 0 | 98 / 2 | 0 / 0 | 98 / 1 |
| Contrast ×0.6 | 100 / 0 | 100 / 3 | 0 / 0 | 100 / 1 |
| Color cast | 100 / 0 | 100 / 3 | 0 / 0 | 100 / 1 |
| Grayscale | 100 / 0 | 100 / 2 | 1 / 0 | 100 / 1 |
| Blur σ=2 | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 |
| Noise ±20 | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 |
| Rotate 15° | 0 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| Mirror | 0 / 0 | 7 / 0 | 27 / 4 | 11 / 0 |
| Width ×0.75 | 100 / 0 | 100 / 2 | 100 / 5 | 100 / 1 |
| Center occlusion | 12 / 0 | 3 / 2 | 0 / 0 | 3 / 1 |
| Brightness + blur + JPEG | 98 / 0 | 98 / 2 | 0 / 0 | 98 / 1 |
| Rotate + mask + JPEG | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Raw Recall@1/10/100 for the spatial and color failures below shows
what gets lost before any cutoff is applied. The full report includes
both policies for every cell and stratum.

| New edit, raw hits out of 100 | pHash | DCT | RGB | Haar |
| --- | ---: | ---: | ---: | ---: |
| Brightness +32 | 100 / 100 / 100 | 100 / 100 / 100 | 1 / 6 / 31 | 100 / 100 / 100 |
| Contrast ×0.6 | 100 / 100 / 100 | 100 / 100 / 100 | 9 / 24 / 49 | 100 / 100 / 100 |
| Color cast | 100 / 100 / 100 | 100 / 100 / 100 | 24 / 50 / 94 | 100 / 100 / 100 |
| Grayscale | 100 / 100 / 100 | 100 / 100 / 100 | 38 / 65 / 92 | 100 / 100 / 100 |
| Rotate 15° | 21 / 58 / 87 | 33 / 73 / 99 | 48 / 80 / 100 | 54 / 83 / 99 |
| Mirror | 0 / 0 / 1 | 41 / 60 / 79 | 68 / 84 / 94 | 50 / 67 / 84 |
| Center occlusion | 71 / 89 / 99 | 16 / 29 / 51 | 8 / 21 / 43 | 21 / 30 / 50 |
| Brightness + blur + JPEG | 100 / 100 / 100 | 100 / 100 / 100 | 1 / 6 / 31 | 100 / 100 / 100 |
| Rotate + mask + JPEG | 5 / 21 / 62 | 2 / 14 / 38 | 1 / 16 / 42 | 4 / 17 / 34 |

The frozen historical rows below supply the comparison for unchanged
edits. The archive was checksum-verified and its summary recounted
byte for byte. Positive counts are fixed Recall@10 out of 100.

| Historical edit | pHash | DCT | RGB | Haar |
| --- | ---: | ---: | ---: | ---: |
| Exact bytes | 100 | 100 | 100 | 100 |
| Resize | 100 | 100 | 100 | 100 |
| JPEG 65 | 100 | 100 | 100 | 100 |
| Resize + JPEG | 100 | 100 | 100 | 100 |
| Center crop | 0 | 0 | 3 | 0 |
| Bottom overlay | 28 | 1 | 0 | 1 |
| Simulated screenshot | 0 | 0 | 0 | 0 |
| Rotate 90° | 0 | 0 | 5 | 0 |
| Extreme resize + JPEG | 40 | 80 | 99 | 75 |

The archived quality-matched comparison gives full JPEG 20 hits /
negative hits of 94/0, 99/1, 100/3 and 100/1 for pHash, DCT, RGB and
Haar. At tiny JPEG 20 those counts were 40/0, 80/1, 99/3 and 75/1.
The archived spatial positive edits above lack matched negatives.
[C2.3b evidence](../c2-3b/README.md)

### Attribution, uncertainty and strata

- pHash kept 98–100/100 target hits with zero negative returns in the
  eight passing cells. At 15° it returned one wrong source on a held-out
  negative and abstained on all 100 positives. For center occlusion it
  retrieved 89/100 raw at ten, accepted 12/100 and abstained on the other
  88 positives. Tuning returned 6/100 on this same mask. At mirror and the
  rotated compound, all validation queries received no fixed result.
- Haar and RGB led raw 15° retrieval at 83/100 and 80/100 at ten. Both
  abstained on the 100 fixed-point positives. RGB's mirror policy had 27
  correct first returns, one wrong first on a positive and four negative
  assignments. Its first-return precision was 27/32 (84.4%). At fixed
  brightness and the brightness compound it gave one wrong first on a
  positive and zero correct returns in each cell. In those cells raw
  Recall@10 also dropped to 6/100. DCT had one wrong first on a mirrored
  positive and precision of 6/7 (85.7%). None of the fixed NGA returns had
  a leading tie.
- The same validation negative source `nga-23452` returned gallery
  `23449` for Haar in eight cells, consistent with the repeated pair in
  C2.3b. Two DCT source-target pairs each recurred in eight cells. RGB's
  19 negative query hits came from five sources. The per-cell false
  match denominators stay at 96. The source-level clusters make pooled
  edit counts unsuitable as independent trials.
- Every method abstained on all 144 flat generated fixed-point queries.
  On shared templates and blur, fixed negative hits were 6/6 pHash,
  6/6 DCT, 2/6 RGB and 6/6 Haar. Unique-first still gave three pHash,
  five DCT, two RGB and six Haar negative assignments. The distinction
  matters because withholding ties alone leaves uniquely wrong results.
- The center mask and rotated compound made all 14 generated template
  and collision sources in each cell decode to the same observation.
  Eight of those sources have indexed originals and six are held out.
  All four fixed policies abstained on these erased observations. Raw
  DCT, RGB and Haar nevertheless had uniquely ranked first results for
  some of them. On the separate collision pair in the blur cell, all
  four fixed rank lists recovered 2/2 within ten and gave one wrong
  digest-ordered first result each. Unique-first abstained on both.
- Conditional 95% bounds are reported for each NGA cell. Zero negative
  hits in 96 has a one-sided exact upper bound of 3.07%, and one hit
  gives 4.85%, assuming independent sampling. Wilson 95% intervals are
  approximately 0–3.7% for 0/100 recall and 96.3–100% for 100/100.
  Paired wins and losses against pHash use the same work IDs in each
  cell. The vessel strata are curated, edits reuse the same source
  families, and generated examples have small denominators. These
  measurements describe development performance at the tested strengths.

The complete `results/summary.json` in the evidence archive reports
raw and fixed Recall@1/10/100, incorrect first results, precision,
false-match fractions, ambiguity, tied abstention, and no-result counts.
Each transform is broken out for NGA tuning, NGA historical validation,
and the generated flat, shared-template and collision strata. Detailed
raw ranks and run metadata accompany the summary. [Numeric evidence](results.tar.gz)

## Resource measurements

The four sequential runs used Linux x86-64 on AMD EPYC 9V74, Rust
1.96.0, the locked `image` 0.25.10 and CPython 3.12.14. The enforced
cgroup limits were two CPUs and 8 GiB. Each query uses one runner and a
persistent Rust helper with one request in flight. The runs used the
existing filesystem cache. Extraction covers decoding through the
descriptor, including core inspection for pHash. Retrieval is the
in-memory scan and sort. Local time includes read, digest verification
and IPC. This is an offline timing scope.

| Method | Extract p50 / p95 ms | Retrieve p50 / p95 ms | Local p50 / p95 ms | Warm local p50 / p95 ms |
| --- | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 1.518 / 2.238 | 0.022 / 0.039 | 1.807 / 2.698 | 1.831 / 2.721 |
| DCT | 1.366 / 2.044 | 0.039 / 0.087 | 1.666 / 2.555 | 1.537 / 1.982 |
| RGB | 1.399 / 2.658 | 0.046 / 0.114 | 1.755 / 3.525 | 1.660 / 2.466 |
| Haar | 1.411 / 2.384 | 0.054 / 0.134 | 1.782 / 3.129 | 1.890 / 3.935 |

| Method | NGA index build s | Total CPU / wall s | Runner / helper peak RSS KiB | Descriptor bytes | NGA payload / reservation bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 1.229 | 12.174 / 12.142 | 47,496 / 47,496 | 8 | 8,000 / 48,000 |
| DCT | 1.098 | 12.365 / 12.432 | 47,624 / 47,624 | 70 | 70,000 / 104,000 |
| RGB | 1.247 | 13.943 / 14.049 | 47,540 / 47,540 | 96 | 96,000 / 130,000 |
| Haar | 1.284 | 14.480 / 14.557 | 47,496 / 47,496 | 126 | 126,000 / 160,000 |

Latency uses 4,692 NGA first queries and 192 NGA warm repeats per
method. CPU includes the runner and reaped children across both
galleries and all 5,412 requests. Peak RSS is the separate process
measurement. The maximum sampled shared cgroup usage was
2,920,607,744 bytes (2.72 GiB); the lifetime peak stayed at
2,991,046,656 bytes. There were zero OOM events. Approved NGA originals
consumed 28,664,338 bytes and generated originals consumed 229,289.
The new encodings consumed 576,168,376 NGA bytes and 5,932,504 generated
bytes. The in-memory gallery reservation includes digests, eligibility
and alignment. No durable experimental descriptor index was used.

## Dataset readiness and decoder compatibility

Of 756 discovered unique source records, the existing queue contains
393 pending candidates and 363 unselected. The private packets issued
all pending records. Zero candidate images were staged, human-approved,
rejected, indexed or evaluated during this milestone. The first three
batches contain presumed photographs only. The fourth completes that
queue and includes the available digitized artwork and remote sensing.
Prioritize the first three for source and subject diversity.

| Batch | Commons | USDA | USGS | Smithsonian | Presumed photographs | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 47 | 46 | 7 | 0 | 100 | 100 |
| 2 | 50 | 50 | 0 | 0 | 100 | 100 |
| 3 | 65 | 35 | 0 | 0 | 100 | 100 |
| 4 | 54 | 0 | 6 | 33 | 54 | 93 |

The metadata points to 216 Commons file versions and 33 Smithsonian
catalog renditions. Of those, 244 have a reported dimension beyond
480 pixels and five fit the experimental axis limit. Of 144 gallery
thumbnail records, 53 report dimensions within the limit, 13 exceed it,
and 78 have no dimensions. These metadata observations do not establish
rights, the dimensions of a reviewed rendition, decoder success, or
its digest. The thumbnail samples and original-size metadata describe
different rendition kinds.

The locked fixture decoder accepted generated JPEG and PNG at
480×480 and rejected 481 pixels on either axis, invalid/unsupported
inputs, and files greater than 10 MiB. The same decoder scored the
approved NGA JPEG originals and the study's JPEG and PNG edits. The
private cohort integration test independently checked a valid
generated PNG, a changed SHA-256, wrong dimensions and an out-of-root
path. The existing 4 MiB experimental decode allocation budget and
production 8,192-axis, 20 megapixel and 10 MiB importer gates still
apply in their respective paths. Actual new-rendition decode
compatibility is **BLOCKED** pending approved bytes. Seek a documented
eligible provider rendition when the original exceeds experimental
limits, and bind review to that exact file.

## Verification and evidence readback

| Check | Status | Evidence |
| --- | --- | --- |
| Extended offline execution and reproducibility | **PASS** | Committed plan digest, two matching render manifests, four methods with zero scoring errors, exact warm-rank parity, and reproducible summary from raw ranks. |
| Fixed development screen | **FAIL** | pHash passed eight of 12 validation cells. DCT, RGB and Haar passed zero. |
| Rust and Python implementation checks | **PASS** | Formatting, strict Clippy, locked release build, 30 workspace tests, nine Rust example tests and 28 Python tests. |
| Review workflow and parser eligibility checks | **PASS** | Six focused dataset tests including the real bounded probe with generated bytes. The production importer rejected the pending schema and queued zero jobs. The four private packets account for 393 pending candidates. |
| New approved development corpus evaluation | **BLOCKED** | Human rights and depiction decisions, exact reviewed bytes and a curated expanded split are missing. |
| P0-C corpus and independent holdout | **BLOCKED** | The development index remains at 1,000 approved NGA images. Independent final evaluation is **NOT RUN**. |
| Production offline/SQL parity replay, hosted performance, release and deployment gates | **NOT RUN** | Historical parity was reused for context. The new scoring ran through the offline example. |

The scoped implementation checks include `cargo fmt --all -- --check`,
`cargo clippy --release --locked --offline --workspace --all-targets -j 2 -- -D warnings`,
`cargo test --release --locked --offline --workspace -j 2`, and
`cargo build --release --locked --offline --workspace -j 2`. The
workspace suite passed 30 tests against a disposable PostgreSQL 16.16
instance, including four isolated parser tests. The optimized benchmark
example passed nine tests with
`cargo test --release --locked --offline -p dokslifernia-server --example benchmark -j 2`.
Python suites passed six dataset, four transform, five candidate, six
quality and seven benchmark-gate tests. The dataset integration used
`DOKSLIFERNIA_TEST_BENCHMARK=target/release/examples/benchmark`. The
commands and outcomes correspond to a scoped research handoff.

The first freeze stopped before scoring because the ambiguity check
expected exactly two indexed targets. The mask also erased the motifs
of the 12 shared-template controls. The corrected check requires the
two intended originals to share the raster and belong to the full
ambiguity class. The edit protocol and cutoffs stayed fixed. The fresh
preparation completed without a scoring or resource failure.

Read back the numeric evidence without loading any images. Run from
the repository root on the published development branch.

```bash
set -euo pipefail
audit=$(mktemp -d)
(cd docs/evidence/c2-3c && sha256sum -c results.sha256)
tar -xzf docs/evidence/c2-3c/results.tar.gz -C "$audit"
(cd "$audit" && sha256sum -c --quiet MEMBERS.sha256)
lock="$PWD/docs/evidence/c2-3c/plan.sha256"
(cd "$audit/results" && sha256sum -c "$lock")
mv "$audit/results/summary.json" "$audit/published-summary.json"
python3 scripts/copy-research/transforms.py summarize "$audit" "$audit/results"
cmp "$audit/published-summary.json" "$audit/results/summary.json"
```

The archive carries manifests, ranks, timings and run metadata. Each run
binds the tested commit, binary digest, frozen plan and raw file hashes.
The source file hashes in each run were checked against that Git
revision. A full render and scoring replay uses the
[local-cache commands](../../../scripts/copy-research/README.md#c23c-extended-transformation-replay).
Historical metrics can be independently recounted from the
[unchanged C2.3b archive](../c2-3b/README.md#evidence-readback).

## C2.4 recommendations

- Keep pHash as the ordinary photometric reference and retain RGB's
  tiny-JPEG and mirror results as comparators. Test a matched luma-only
  pooling ablation before attributing the color results to pooling or
  chroma. Brightness and the tone compound reduced RGB raw Recall@10
  to 6/100.
- Re-review recurring false assignments by work family, starting with
  the two DCT pairs, the Haar sugar-bowl pair and RGB's five held-out
  source groups. Use curator-confirmed independent photos, shared
  templates and explicit occlusion cases to measure the value of
  spatial verification and abstention.
- Compare candidate retrieval and any acceptance policy separately.
  Raw rotation recall has room for verification, and some erased
  observations have several indistinguishable sources. Resume the
  photographed subjects in the private queue before testing across
  real-world strata.
