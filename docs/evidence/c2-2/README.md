# C2.2 learned image copy descriptors

SSCD was measured on both frozen NGA development splits and the generated
stress cohort. RDCD is **BLOCKED** pending checkpoint license confirmation.
The implementation is at `3b78170c55174b7ed5f1d49d68335c7ec0496ad9`, based
on the reviewed C2.1 branch head `08c6a1a524ef6d64bb327fa9754319b907a9c9f4`.
[Replay commands](../../../scripts/copy-research/README.md#c22-learned-copy-descriptor-replay) · [C2.1 results](../c2-1/README.md)

## Model availability

| Candidate | Source license and identity | Pretrained checkpoint and status |
| --- | --- | --- |
| SSCD | MIT at `95902662f2217a5f4aa45f2a3fc70a01dfd3b66a`. The authors provide a standalone TorchScript CPU inference path. [Source and license](https://github.com/facebookresearch/sscd-copy-detection/blob/95902662f2217a5f4aa45f2a3fc70a01dfd3b66a/LICENSE) | **MEASURED.** Official `sscd_disc_mixup.torchscript.pt`, ResNet-50, 512 float32 dimensions, 98,791,638 bytes. An SSCD maintainer confirms MIT for the weights. SHA-256 `9f26bd4c848cc19b73d2ae92eea6e04886f61a7b764ceb7a13aeee62e6a6db56`, computed from the official HTTPS download and checked before loading. [Checkpoint listing](https://github.com/facebookresearch/sscd-copy-detection/tree/95902662f2217a5f4aa45f2a3fc70a01dfd3b66a#pretrained-models) · [Weight license confirmation](https://github.com/facebookresearch/sscd-copy-detection/issues/12#issuecomment-1736328008) |
| RDCD | MIT repository license at `31d27104ae119c61eb7a48932b2de40608ec30a6`. [Source and license](https://github.com/juntae9926/RDCD/blob/31d27104ae119c61eb7a48932b2de40608ec30a6/LICENSE) | **BLOCKED.** The upstream README links EfficientNet-B0 64-, 128- and 256-dimensional checkpoints. The README, Drive listings, paper and public repository release/issue records provided no explicit terms for the weights. Checkpoint acquisition, compatibility validation and inference were **NOT RUN**. Resume when the rights holder confirms terms for an exact upstream artifact. [Upstream model listing](https://github.com/juntae9926/RDCD/tree/31d27104ae119c61eb7a48932b2de40608ec30a6#performances) · [Paper](https://openaccess.thecvf.com/content/WACV2025/papers/Kim_Relational_Self-Supervised_Distillation_with_Compact_Descriptors_for_Image_Copy_Detection_WACV_2025_paper.pdf) |

The local approved cache supplied the 1,000 NGA index images and 191
held-out negatives. The local-only staging command and locked benchmark
example reproduced the C2.1 plan and both query manifests byte for byte.
Each split contains 100 positive work proxies per transform, with 95
tuning negatives and 96 historical validation negatives. Both splits are
development data. The separate CC0 generated index has 24 items and 48
queries, divided evenly between flat fills and shared templates.
[Dataset review](../../datasets.md#nga-external-benchmark-review) · [C2.1 frozen protocol](../../../scripts/copy-research/README.md#frozen-protocol)

The SSCD run uses one CPU inference thread, batch size one, the authors'
320×320 skew recipe and a dense cosine scan. The primary threshold is
cosine ≥0.75, chosen before measurement using the upstream DISC example.
The predeclared 0.50–0.99 sweep and cutoff-free rankings show sensitivity
to that choice. Top-1 precision counts correct first results among all
accepted queries. A negative is a false match if any result passes the
threshold. Intervals in the summaries are conditional on independent
samples, and repeated queries from the same source across transforms
are dependent. The curated vessel sample and tiny generated strata give
limited evidence about negatives in broader collections.

## Comparative results

Each cell gives correct retrievals at **1 / 10 / 100** among 100 positives
per transform in historical validation. SSCD is the fresh run. The other
columns retain the C2.1 operating points and results. SHA-256/pHash uses
its production cutoff and 50-result cap.

| Transform | SHA-256/pHash | PDQ | ORB | SIFT | SSCD at 0.75 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact bytes | 100/100/100 | 96/96/96 | 100/100/100 | 100/100/100 | 100/100/100 |
| Resize | 100/100/100 | 89/89/89 | 99/99/99 | 100/100/100 | 100/100/100 |
| JPEG | 100/100/100 | 96/96/96 | 100/100/100 | 100/100/100 | 100/100/100 |
| Resize + JPEG | 100/100/100 | 89/89/89 | 99/99/99 | 99/100/100 | 100/100/100 |
| Crop | 0/0/0 | 0/0/0 | 100/100/100 | 100/100/100 | 100/100/100 |
| Overlay | 28/28/28 | 89/89/89 | 100/100/100 | 100/100/100 | 100/100/100 |
| Simulated screenshot | 0/0/0 | 0/0/0 | 100/100/100 | 100/100/100 | 92/92/92 |
| 90° rotation | 0/0/0 | 0/0/0 | 100/100/100 | 100/100/100 | 17/17/17 |
| Extreme resize + compression | 40/40/40 | 1/1/1 | 0/0/0 | 5/6/6 | 0/0/0 |

| Operating point | Tuning correct first / 900 | Tuning precision | Tuning negatives with hits | Historical validation correct first / 900 | Historical validation precision | Historical validation negatives with hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SSCD at 0.50 | 800 | 800/842 | 42/95 | 800 | 800/845 | 45/96 |
| SSCD at 0.75 | 693 | 693/694 | 1/95 | 709 | 709/712 | 3/96 |
| SSCD at 0.80 | 636 | 636/636 | 0/95 | 664 | 664/665 | 1/96 |
| SSCD at 0.90 | 398 | 398/398 | 0/95 | 415 | 415/415 | 0/96 |
| ORB at 16 correspondences, historical | 783 | 783/784 | 1/95 | 788 | 788/788 | 0/96 |

SSCD at 0.75 accepted 1.05% of tuning negatives and 3.13% of historical
validation negatives. The one-sided 95% upper bounds under independence
are 4.90% and 7.88%. The highest-scoring validation negative was
`27288-negative`, which matched indexed work `27290` at 0.810618.
At 0.90, the zero-hit bounds are 3.10% and 3.07%,
and historical validation recovered 31 crops and zero screenshots or
rotations. At 0.50, both splits recovered every rotation at rank 1.
At every tested threshold SSCD retrieved zero extreme edits. Without a
cutoff, it recovered 7/20/56 extreme edits at ranks 1/10/100 in historical
validation, compared with 100/100/100 for the other eight classes.
At the primary point the tuning split recovered 86 screenshots and
10 rotations. Training-set overlap with NGA is unknown.

### Generated stress

Each row has six queries. Positive rows report correct first results.
Negative rows report queries with at least one accepted result.

| Stratum and query | SHA-256/pHash | PDQ | ORB | SIFT | SSCD at 0.75 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Flat exact | 6 | 0 | 0 | 0 | 6 |
| Flat crop | 0 | 0 | 0 | 0 | 6 |
| Flat rotation | 0 | 0 | 0 | 0 | 6 |
| Flat negative | 0 | 0 | 0 | 0 | 1 |
| Shared-template exact | 6 | 6 | 6 | 6 | 6 |
| Shared-template crop | 0 | 0 | 6 | 6 | 0 |
| Shared-template rotation | 0 | 0 | 6 | 6 | 4 |
| Shared-template negative | 2 | 2 | 6 | 6 | 6 |

At 0.75, the unrelated `flat-12` matched `flat-10` at 0.756025 and
`shared-template-12` matched `shared-template-06` at 0.851765. The latter
two images have independently generated central motifs and reuse the same
frame and landmarks. Raising the cutoff to 0.95 reduced negative hits to
0/12 and recalled 24/36 positives at rank 10. All 12 shared-template edits
were missed at that cutoff. The upper bound under independence for 0/12
is 22.09%.

## Measured resource costs

The replay used AMD EPYC 9V74, x86-64 Linux 6.18.64, two CPUs of quota
(`cpu.max=200000 100000`), a `0-2` effective cpuset and an 8 GiB memory
limit. The workspace filesystem had 3,048,595,456 bytes available at the
start of the NGA run. The isolated environment used CPython 3.12.14,
PyTorch 2.12.1+cpu (AVX512 capability, MKL-DNN enabled), Pillow 12.2.0
and NumPy 2.3.5. The experiment ran sequentially. It left the filesystem
cache intact.

| SSCD cohort | First-pass queries | Extraction p50 / p95 (ms) | Retrieval p50 / p95 (ms) | Local query p50 / p95 (ms) | Warm local p50 / p95 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| NGA tuning | 995 | 237.46 / 283.65 | 0.41 / 0.73 | 238.47 / 284.47 | 243.57 / 275.12 |
| NGA historical validation | 996 | 235.68 / 277.01 | 0.41 / 0.84 | 236.63 / 278.40 | 238.47 / 272.68 |
| Generated stress | 48 | 242.46 / 300.09 | 0.11 / 1.02 | 242.86 / 301.54 | 225.36 / 355.48 |

Extraction includes decode, orientation, resize, normalization and
inference. Retrieval includes the linear scan and construction of the
sorted top 100. Local query includes the fixture read and digest check.
The first extraction in the NGA index took 452.98 ms and the first local
query after indexing took 233.88 ms. Warm samples use the C2.1 seed and
four rows per query class, giving 40 repeats per NGA split and 16 for
generated stress. All 96 repeated score lists matched their first pass
exactly. There were zero query failures across the 2,135 first-pass and
repeat requests.

| SSCD index | Verify checkpoint and load (s) | Index build (s) | Runner CPU (s) | Peak runner RSS (KiB) | Vector payload (bytes) | Uncompressed NPZ (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 NGA assets | 1.43 | 247.61 | 750.15 | 658,292 | 2,048,000 | 2,080,526 |
| 24 generated assets | 1.46 | 5.75 | 24.21 | 640,040 | 49,152 | 50,446 |

CPU and peak RSS cover each runner from startup through completed queries.
Each vector occupies 2,048 bytes. The NPZ size includes the digest map and
array headers. The 98,791,638-byte model is a separate disk cost. C2.1
historical validation local-query p95 was 2.40 ms for SHA-256/pHash,
6.80 ms for PDQ, 104.55 ms for ORB and 241.65 ms for SIFT. SSCD's own
278.40 ms local p95 was dominated by extraction. Its 0.84 ms retrieval
p95 compares with historical retrieval p95 of 0.11, 0.18, 99.62 and
207.33 ms respectively. These are offline measurements. Production SQL
and HTTP measurements retain their original timing scopes in C2.1.

## Evidence replay

The archive contains two run manifests, first-pass and warm-repeat query
rows, index extraction rows, derived summaries, frozen fixture hashes and
verification logs. Each run manifest ties both compressed raw files to the
exact implementation commit, checkpoint digest, frozen corpus and runtime
configuration. The archive holds approved fixture identifiers, digests and
numerical observations. Images, vectors and checkpoints stay in staging.
[Evidence bundle](results.tar.gz) · [Bundle checksum](results.sha256)

```bash
# Run from the repository root using the isolated C2.2 Python environment.
(cd docs/evidence/c2-2 && sha256sum -c results.sha256)
raw=$(mktemp -d)
baseline=$(mktemp -d)
tar -xzf docs/evidence/c2-2/results.tar.gz -C "$raw"
tar -xzf docs/evidence/c2-1/results.tar.gz -C "$baseline"
(cd "$raw" && sha256sum -c MEMBERS.sha256)
(cd "$baseline" && sha256sum -c MEMBERS.sha256)
rev=3b78170c55174b7ed5f1d49d68335c7ec0496ad9
for corpus in nga generated; do
  "$py" scripts/copy-research/learned.py summarize "$corpus" "$baseline/$corpus" \
    "$raw/$corpus-sscd" "$rev" "$raw/$corpus-rebuilt.json"
  cmp "$raw/$corpus-sscd/summary.json" "$raw/$corpus-rebuilt.json"
done
```

## Verification

| Check | Status | Evidence |
| --- | --- | --- |
| SSCD approved pilot and generated stress | **PASS** | Matching C2.1 fixture digests, 2,135 complete query rows, zero failures and 96 identical repeat rankings. |
| Historical evidence regression | **PASS** | Both C2.1 summaries reproduced byte for byte, including recorded production SQL parity. Git comparison confirmed identical C2.1 evidence, datasets, Rust sources, Cargo manifests and lockfile. |
| Experimental tooling | **PASS** | Six focused tests cover preprocessing, descriptor validity, ranking, checkpoint integrity and raw-row identity. The seven benchmark-gate tests and `pip check` passed. |
| Workspace verification | **PASS** | Formatting, strict Clippy, locked workspace and benchmark example builds, and 30 Rust tests against disposable PostgreSQL 16.16. Rust was 1.96.0. PostgreSQL reported the same shared two-CPU and 8 GiB limits. |
| Parser and worker regression | **PASS** | Resource and seccomp controls, 110 parser cases and loopback TLS certificate and origin checks. |
| RustSec | **PASS** | `cargo-audit` 0.22.1 and advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b`. Zero vulnerabilities reported. The scan reported the unmaintained transitive dependencies `basic-toml`, `chrono` and `proc-macro-error`. |
| RDCD measurement | **BLOCKED** | Checkpoint terms require confirmation. |
| External acceptance | **BLOCKED** | 1,000 reviewed index assets and historical development negatives. The 10,000-image approved index and independent final holdout are pending. |
| Production capacity and release checks | **NOT RUN** | The measured scope is the offline C2.2 experiment and local regressions. |

Verification ran `cargo fmt --all -- --check`,
`cargo clippy --offline --locked --workspace --all-targets -- -D warnings`,
`cargo test --offline --locked --workspace`, the locked offline workspace
and benchmark-example builds, `scripts/test-benchmark-gates.py`,
`scripts/copy-research/test-learned.py -v` and
`scripts/security-regression.py <debug-build-dir>`. The archive records
the command outcomes and logs under `verification/`.

Repository skills applied were `benchmark-integrity`,
`evidence-driven-review`, `complexity-reduction`,
`root-cause-investigation` and `release-verification`. Review covered
fixture approval and byte binding, the model license and file identity,
score/rank semantics, missing query detection and dependency isolation.
The replay reuses the C2.1 query ordering, sampling and metric functions.

## Research decision

Defer C2.3. The frozen protocol exposed a tradeoff between SSCD's
spatial-edit recall and false matches on unrelated works. Every tested
cutoff missed the extreme edits, and the cutoff-free top 100 missed 44/100
of them in historical validation. Keep ORB at 16 correspondences as the
classical development reference for spatial edits, with the documented
shared-template failure mode. Resolve RDCD checkpoint rights before
testing whether a compact model improves extreme-edit recall and
hard-negative rejection at a practical CPU cost. Reserve new reviewed work
families for the independent final evaluation.
