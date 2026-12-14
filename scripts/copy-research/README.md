# C2.1 classical copy detection replay

Run from the repository root on x86-64 Linux with the locked Rust toolchain,
CPython 3.12, and disposable PostgreSQL. Use a new staging directory. The
data path is the local cache of the historical approved NGA JPEG renditions
documented in [datasets.md](../../docs/datasets.md#nga-external-benchmark-review).
The scripts perform no image downloads. Keep image bytes and descriptor
archives in staging. The evidence bundle needs only IDs, digests, scores,
timings, diagnostics and run metadata.

```bash
set -euo pipefail
stage=$(mktemp -d)
mkdir -p "$stage/nga/images"
# Copy only the renditions in the two historical approved review logs. The
# production importer requires real paths inside the manifest directory.
python3 - /path/to/local/approved/images "$stage/nga/images" <<'PY'
import json
import shutil
import sys
from pathlib import Path

source, output = map(Path, sys.argv[1:])
for name in ("nga-vessels-1000-review.json", "nga-vessels-validation-review.json"):
    items = json.loads((Path("datasets") / name).read_text())["items"]
    for item in items:
        image = f"{item['image']}.jpg"
        shutil.copyfile(source / image, output / image)
PY
python3 scripts/stage-nga.py "$stage/nga" --pilot --local-only

cargo build --release --locked --workspace --example benchmark -j 2
cargo build --release --locked --workspace -j 2
bin="$PWD/target/release"
"$bin/examples/benchmark" prepare-external "$stage/nga" tuning
"$bin/examples/benchmark" prepare-external "$stage/nga" validation

python3 -m venv "$stage/venv"
py="$stage/venv/bin/python"
"$py" -m pip install --only-binary=:all: --require-hashes -r scripts/copy-research/requirements.txt
"$py" -m pip check
export OPENBLAS_NUM_THREADS=1
"$py" scripts/copy-research/fixtures.py nga "$stage/nga"
"$py" scripts/copy-research/fixtures.py generated "$stage/generated"
sha256sum "$stage/nga"/{external,manifest,negatives,queries-tuning,queries-validation,copy}.json \
  "$stage/generated/copy.json" | tee "$stage/frozen.sha256"

bash scripts/copy-research/replay-production.sh "$stage/nga" "$bin" "$stage/production"

for corpus in nga generated; do
  manifest="$stage/$corpus/copy.json"
  manifest_sha=$(sha256sum "$manifest" | cut -d' ' -f1)
  mkdir "$stage/$corpus/runs"
  for method in phash pdq orb sift; do
    "$py" scripts/copy-research/compare.py "$stage/$corpus" "$manifest_sha" "$method" \
      "$stage/$corpus/runs/$method" --benchmark "$bin/examples/benchmark"
  done
done
"$py" scripts/copy-research/summarize.py "$stage/nga/copy.json" "$stage/nga/runs" \
  "$stage/nga/summary.json" --production "$stage/production"
"$py" scripts/copy-research/summarize.py "$stage/generated/copy.json" "$stage/generated/runs" \
  "$stage/generated/summary.json"
```

### Frozen protocol

- The byte-pinned pilot has 1,000 indexed vessels, 100 positives per edit in
  each historical split, and 95 and 96 held-out negatives respectively.
  Both splits are development data. The benchmark example generates the same
  [nine positive query classes](../../docs/benchmarks.md#p0-c-external-search-evaluation)
  from oriented originals with the historical sampling seed and ground truth.
- The separate CC0 generated stress cohort uses seed `271828`. It has 24
  indexed fixtures and 48 queries across two strata. Each stratum has six
  exact, six center crop (10% per side, rounded down), six clockwise
  90-degree rotation and six unindexed negatives. Flat grayscale fills
  test abstention. Independently generated central motifs with an identical
  frame and landmarks test overmatching. On the latter, only the same motif
  and its transforms are declared copies. The generators produce no people.
- SHA-256/pHash uses the locked production Rust decoder and core fingerprint
  and an offline linear ranking that respects exact priority, algorithm
  version and both low-information gates. The primary point uses cutoff 5
  and a 50-result cap. The separate production replay checks every ranked
  digest and distance through actual SQL plus 20 authenticated HTTP
  queries per historical split. The production verifier must record BLOCKED
  for external acceptance on the development pilot.
- PDQ uses one oriented RGB descriptor and the upstream minimum quality 50
  and maximum distance 31. It does one Hamming scan without rotated copies.
  ORB and SIFT use oriented OpenCV grayscale and up to 96 descriptors per
  image. They score each asset independently by the number of distinct
  train descriptors surviving a strict two-neighbor 0.75 ratio test,
  using Hamming and L2 respectively. The primary threshold is six. No
  geometry, learned models, candidate prefilter, combined logic or exact
  override is applied to the three candidate detectors.
- Larger scores rank first, then digest order. `index` position in `copy.json`
  is the zero-based ID in each raw `[index, score]` pair. Global hashes use
  negative Hamming distance, with score `1` reserved for exact SHA-256 in the
  combined baseline. The raw rows retain up to 100 eligible candidates
  before cutoffs. `ranking` in the summary reports their cutoff-free recall.
  `primary` and operating points count returns at the frozen cutoff. The
  baseline primary Recall@100 is capped at the actual 50 results. Query-level
  false matches are negatives with any returned result, and precision is the
  correct first result divided by the number of accepted queries, counting
  both wrong first results and negatives as errors. Grouped recall includes
  all requested positives. Failed requests are retained separately.
- Each process builds its index once and measures a sequential first pass
  plus a deterministic immediate repeat of up to four queries per class in
  each cohort. Record the first query after index construction and the warm
  repeat, with no forced filesystem cache drop. Time extraction from decode
  through descriptor. Time retrieval from comparison through sorted top-100
  construction. `local_ns` is the query wall time including local file read,
  digest validation and, for pHash, the persistent Rust helper round trip.
  Production SQL and authenticated HTTP latency have separate boundaries.
  CPU and peak RSS are process-lifetime measurements, recorded separately for
  the Python runner and any reaped Rust descriptor helper. The descriptor
  file is a measured uncompressed NPZ containing digests, descriptors and
  the eligibility flags or offsets needed to reconstruct the index.

### Implementation provenance

- `pdqhash` 0.2.10 uses the MIT Python binding at tag `v0.2.10` and the
  bundled Meta ThreatExchange C++ reference at `4af74a5ef94ff58b5744379a017b1f44be18bd3a`
  under its BSD license. The source distribution SHA-256 is
  `f97d3182702e97ce6646e949238f6cd777980c26aa285051bb8bbe0ed0ffc246`.
  The bundled hashing and downscaling sources matched the referenced
  upstream files byte for byte. [Binding and source link](https://github.com/faustomorales/pdqhash-python/tree/v0.2.10) · [Reference algorithm and thresholds](https://github.com/facebook/ThreatExchange/tree/4af74a5ef94ff58b5744379a017b1f44be18bd3a/pdq) · [ThreatExchange license](https://github.com/facebook/ThreatExchange/blob/4af74a5ef94ff58b5744379a017b1f44be18bd3a/LICENSE)
- ORB and SIFT use the `features2d` CPU implementations in OpenCV 4.13.0.
  The headless wheel includes the Apache-2.0 OpenCV license, MIT packaging
  license and bundled third-party notices. The NumPy 2.3.5 wheel includes
  its BSD and bundled library notices. OpenCV runs with one thread and
  OpenCL disabled. The run retains OpenCV build information and dispatched
  CPU capabilities, and the requirements file pins the exact wheels.
  [OpenCV source](https://github.com/opencv/opencv/tree/4.13.0/modules/features2d/src) · [Python wheels](https://pypi.org/project/opencv-python-headless/4.13.0.92/) · [NumPy source and license](https://github.com/numpy/numpy/tree/v2.3.5)

## C2.2 learned copy descriptor replay

Use the locked Rust benchmark example and the same local approved NGA
image cache as C2.1. Stage the pilot and run `prepare-external` for both
splits as above. Use a fresh directory and return to a clean, committed
checkout before running inference. The runner verifies the two C2.1
`copy.json` digests and checks each image against its frozen digest before
decoding. The starter commands above need only be followed through the
two `prepare-external` calls.

```bash
python3 -m venv "$stage/learned-venv"
py="$stage/learned-venv/bin/python"
"$py" -m pip install --only-binary=:all: --require-hashes \
  --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu \
  -r scripts/copy-research/requirements-learned.txt
"$py" -m pip check
"$py" scripts/copy-research/test-learned.py -v
"$py" scripts/copy-research/fixtures.py nga "$stage/nga"
"$py" scripts/copy-research/fixtures.py generated "$stage/generated"

weights="$stage/sscd_disc_mixup.torchscript.pt"
curl -fL https://dl.fbaipublicfiles.com/sscd-copy-detection/sscd_disc_mixup.torchscript.pt -o "$weights"
revision=$(git rev-parse HEAD)
for corpus in nga generated; do
  "$py" scripts/copy-research/learned.py run "$corpus" "$stage/$corpus" "$weights" "$stage/$corpus-sscd"
  "$py" scripts/copy-research/learned.py summarize "$corpus" "$stage/$corpus" \
    "$stage/$corpus-sscd" "$revision" "$stage/$corpus-sscd/summary.json"
done
```

SSCD uses the authors' DISC mixup ResNet-50 TorchScript checkpoint. The
standalone CPU runner takes batch size one and sets one inference thread,
one inter-op thread and one OpenBLAS thread. It applies EXIF orientation,
RGB conversion, bilinear 320×320 skew resize and ImageNet normalization.
It indexes the model's 512-dimensional unit float32 vectors and ranks by
cosine similarity with the C2.1 digest tie-break. The fixed primary point
is 0.75 from upstream's DISC example. The predeclared sweep ranges from
0.50 to 0.99 and retains cutoff-free rankings. Exact queries use the
same raw cosine scoring rule. [Upstream inference
recipe](https://github.com/facebookresearch/sscd-copy-detection/tree/95902662f2217a5f4aa45f2a3fc70a01dfd3b66a#inference-using-sscd-models)

Model verification and load are timed separately from index construction.
The first extraction includes the cold first forward pass. First-query
and warm-repeat timings follow C2.1's sequential protocol. The final
`run.json` records the clean source commit, model identity and hash,
environment, resource use, and hashes of the two raw row files.
Summarization verifies that binding and validates coverage and ranking.
Keep checkpoint, images and descriptor NPZ files in staging. The
[C2.2 evidence](../../docs/evidence/c2-2/README.md) records checkpoint
rights and the RDCD blocker.
## C2.2c quality-matched baseline

Use a fresh staging directory containing `nga`, the historical pilot
prepared through both `prepare-external` calls above. The `stage` path
must also be new for `generated`, `archive` and `results`. Use an optimized
locked workspace and benchmark build, CPython 3.12, the existing 8 GiB
budget, and sequential queries. This stage uses the Python standard library
and existing Rust dependencies. It needs no new collection, model or weights.

```bash
set -euo pipefail
mkdir "$stage/archive"
(cd docs/evidence/c2-1 && sha256sum -c results.sha256)
tar -xzf docs/evidence/c2-1/results.tar.gz -C "$stage/archive"
(cd "$stage/archive" && sha256sum -c --quiet MEMBERS.sha256)

"$bin/examples/benchmark" prepare-copy-quality "$stage/nga"
"$bin/examples/benchmark" prepare-copy-quality-controls "$stage/generated"
python3 scripts/copy-research/test-quality.py -v
python3 scripts/copy-research/quality.py freeze "$stage" "$stage/results"
sha256sum "$stage/results/plan.json"
python3 scripts/copy-research/quality.py score "$stage" "$stage/results" \
  --benchmark "$bin/examples/benchmark"

COPY_QUALITY_SQL=1 bash scripts/copy-research/replay-production.sh \
  "$stage/nga" "$bin" "$stage/production"
python3 scripts/copy-research/quality.py summarize "$stage" "$stage/results" \
  --production "$stage/production"
```

The last command can run without `--production` for an offline-only
replay. That report omits SQL parity. The SQL option uses a disposable
database, the approved index, bounded workers, and the production parser
isolation and search query. The 20 authenticated HTTP samples per cohort
are the original historical controls.

The original-byte controls are separate from the paired design. The
paired cells use orientation-normalized original dimensions or a
Triangle resize fitting inside 32 × 32, crossed with lossless PNG or
JPEG quality 20. The original-size PNG stores canonical RGB8. Raster
digests include big-endian width and height followed by decoded RGB8
pixels. Perceptual distances use the existing production fingerprint and
both eligibility guards. Cutoff 5 with the cap of 50 is the primary
point, distances 0, 2, 8, and 12 are existing diagnostic points with the
same cap, and cutoff-free ranking retains 100 eligible candidates.
Scores of `1` denote an exact-byte hit and other scores are negative
Hamming distances. Equal scores use ascending asset digest order.
A rank omitted from the raw top 100 has no recorded exact position.

All 1,955 NGA original and paired rows (plus 130 generated rows) are
frozen before scoring. The generated seed is `271828`. The stress strata
cover flat fills, related layouts with independent motifs, and
two distinct originals with one-level source detail that maps to the same
tiny raster. Known equivalent observations are labeled by raster digest
within each cell before ranking. The scan covers the selected query
sources and omits the gallery-only works. Exact controls and distinct work IDs
retain their own ground truth. Generated stress outcomes are reported
separately from ordinary NGA negatives.

The ranker also replays all 1,991 historical NGA ranked rows for first-pass
parity. Warm timing uses up to four paired queries per side, cell, split
and stratum, chosen by a deterministic ID hash. Offline extraction times
the locked core inspection, retrieval times the in-memory Hamming scan
and ranking, and local wall time includes file verification and helper
IPC. Any per-query failure gets a row and a nonzero scoring exit. A
setup, index, or manifest integrity failure invalidates the run. Keep
staged image bytes local. The [C2.2c review](../../docs/research/EVALUATION_INTEGRITY_REVIEW.md)
links to compact numeric evidence and verification.

## C2.3 independent DCT and spatial RGB candidates

Run from a clean checkout with the locked optimized Rust benchmark and
CPython 3.12. Stage the verified 1,191 original renditions offline and
follow C2.2c through `quality.py freeze`, including `prepare-external`
for both historical splits. Fetch no additional images. All staging
directories must be fresh. This comparison has no extra Python packages,
Rust crates, model weights or network requirement once the approved
inputs and locked build dependencies are staged.

```bash
set -euo pipefail
# stage and bin are the C2.2c staging directory and optimized build directory.
mkdir "$stage/prior"
(cd docs/evidence/c2-2c && sha256sum -c results.sha256)
tar -xzf docs/evidence/c2-2c/results.tar.gz -C "$stage/prior"
(cd "$stage/prior" && sha256sum -c --quiet MEMBERS.sha256)
python3 scripts/copy-research/test-candidates.py -v
cargo test --locked -p dokslifernia-server --example benchmark
for method in phash dct rgb; do
  python3 scripts/copy-research/candidates.py run "$stage" "$stage/results/$method" \
    --method "$method" --benchmark "$bin/examples/benchmark"
done
python3 scripts/copy-research/candidates.py summarize "$stage" "$stage/results"
```

This protocol measures 2,085 first-pass paired/original queries, 170
warm repeats and 1,991 historical queries per method. Each method builds
its own gallery, uses the same sequential Rust linear scan and digest
tie order, and retains up to 100 cutoff-free ranks. The baseline uses
exact priority, the production fingerprint and eligibility, and a
primary distance of 5. Neither candidate has an exact override. All
distance-cutoff policies return at most 50 ranks. The candidate policy
uses the largest integer cutoff strictly below the closest impostor on
the 95 *tuning* extreme negatives. Apply that same rule as a pHash
diagnostic. Use the resulting single cutoff for every other cell,
including historical validation and generated stress, without tuning on
them. A zero-distance tuning impostor yields cutoff `-1` and no
perceptual returns. The separate unique-first decision abstains when
the top accepted score ties. It never consults ground-truth collision
labels. The development screen is at least 80/100 extreme Recall@10
and at most 1% observed extreme negative-query hits in historical
validation. These development results cannot qualify as an independent
final evaluation.

The measured wall timings distinguish extraction, retrieval and local
IPC/file/digest work. Baseline extraction includes the core evidence
inspection. Candidates run only bounded, orientation-aware fixture
decode and descriptor extraction. The galleries use an in-memory vector
of fixed-size records. The reported allocation includes the raw
digests, descriptor, eligibility discriminant and padding. No descriptor
serialization or durable experimental index is used. The recorded
cgroup peak is shared with other processes and may predate a run.
See the [C2.3 evidence](../../docs/evidence/c2-3/README.md) for exact
source and binary digests, replay without images, results and limitations.

## C2.3b Haar comparison

Use the same clean, locked release build, local approved renditions and
C2.2c freeze as C2.3. The plan must retain SHA-256
`f4bf4f31903b6b91e02b78db9cc92cab54b40d0650d3a990216417314b575de1`.
Use the same C2.1 historical archive and C2.2c prior archive. Each candidate
uses the C2.3 tuning-only operating-point rule across all transformations.
Run each method sequentially, with no GPU and at most two build jobs in
the two-CPU, 8 GiB research environment.

```bash
cargo test --locked -p dokslifernia-server --example benchmark -j 2
for method in phash dct rgb haar-v1; do
  python3 scripts/copy-research/candidates.py run "$stage" "$stage/results/$method" \
    --protocol c2-3b --method "$method" --benchmark "$bin/examples/benchmark"
done
python3 scripts/copy-research/candidates.py summarize "$stage" "$stage/results" --protocol c2-3b
```

`haar-v1` uses orientation-normalized 32 × 32 Triangle RGB8 with the
same codec luma conversion and coarse luma range gate (>8) as DCT.
Non-overlapping 4 × 4 luma sums form an 8 × 8 grid. Three dyadic 2D Haar
steps split each 2 × 2 block into sum, left-minus-right, top-minus-bottom,
and diagonal detail. The forward 2D orthonormal convention divides each
step by two. The implementation instead retains integers and scales all
coefficients by eight. Horizontal, vertical and diagonal details occupy
top-right, bottom-left and bottom-right at each scale. The next step
operates on the upper-left low-pass block.

The descriptor reads the resulting array in row order, drops the DC
coefficient and abstains when all retained detail vanishes. Its 63
signed coefficients are L2-normalized and rounded to the nearest integer
(half away from zero) at scale 16,384. A block sum is at most 4,080,
the unscaled integer DC at most 261,120, and each detail magnitude at
most 130,560. Both the norm accumulator and summed squared distance use
i64. The distance is squared Euclidean in quantized units. The shared
ranker sorts by ascending distance and then by gallery digest, retaining
top-score tie counts before truncation. The SHA-256/pHash control supplies
exact identity separately.

Fixed resize and dyadic pooling use a top-left origin with no padding on
the 32 × 32 raster. Small shifts can redistribute detail across blocks,
and spatial edits can change both the pooled content and its phase.
The descriptor discards chroma, fine details, DC and original contrast
scale and introduces quantization, so it cannot reconstruct the input.
It adds no codec, dependency, persistent index or production entry point.

## C2.3c extended transformation replay

Use the locked release benchmark example, CPython 3.12 and the
[approved NGA cache workflow](#c21-classical-copy-detection-replay) through
`stage-nga.py --pilot --local-only`. The measurement needs those original
files only. The preparation command regenerates the separate small
synthetic cohort locally. Use a fresh private staging directory and the
scored source revision from the evidence report. Keep all decoded and
encoded image bytes in staging.

```bash
set -euo pipefail
# stage contains nga/images with the 1,191 byte-pinned approved originals.
cargo build --release --locked -p dokslifernia-server --example benchmark -j 2
benchmark="$PWD/target/release/examples/benchmark"
mkdir "$stage/prior"
(cd docs/evidence/c2-3b && sha256sum -c results.sha256)
tar -xzf docs/evidence/c2-3b/results.tar.gz -C "$stage/prior"
(cd "$stage/prior" && sha256sum -c --quiet MEMBERS.sha256)

python3 scripts/copy-research/transforms.py freeze "$stage" "$stage/results" --benchmark "$benchmark"
lock="$PWD/docs/evidence/c2-3c/plan.sha256"
(cd "$stage/results" && sha256sum -c "$lock")
for method in phash dct rgb haar-v1; do
  python3 scripts/copy-research/transforms.py run "$stage" "$stage/results" \
    --method "$method" --benchmark "$benchmark"
done
python3 scripts/copy-research/transforms.py summarize "$stage" "$stage/results"
```

The edit manifest records digest, oriented dimensions, encoded size and
canonical decoded RGB raster digest. The scorer retains 100 raw
positions, validates the frozen bytes and uses the same in-memory
ranker and fixed acceptance points as C2.3b. Historical scores can be
read from the archived evidence without rendering or rescoring the
older edits. The [frozen protocol](../../docs/evidence/c2-3c/protocol.md)
and [evidence report](../../docs/evidence/c2-3c/README.md) document the
operations, implementation limits, per-cell results and recount.

## C2.4 ablation, hybrid, and geometric replay

Use a private stage with the 1,191 approved NGA originals prepared
using the [C2.1 cache instructions](#c21-classical-copy-detection-replay)
through `stage-nga.py --pilot --local-only`. Fetch the approved
historical rendition cache separately when available. The following
commands reuse pinned plans and render local bytes.

```sh
set -euo pipefail
cargo build --release --locked -p dokslifernia-server --example benchmark -j 2
benchmark="$PWD/target/release/examples/benchmark"
for spec in c2-1:archive c2-3b:prior c2-3c:extended; do
  evidence="docs/evidence/${spec%:*}"
  destination="$stage/${spec#*:}"
  (cd "$evidence" && sha256sum -c results.sha256)
  mkdir "$destination"
  tar -xzf "$evidence/results.tar.gz" -C "$destination"
  (cd "$destination" && sha256sum -c --quiet MEMBERS.sha256)
done
results="$stage/results"
lock="$PWD/docs/evidence/c2-4/plan.sha256"
python3 scripts/copy-research/study.py freeze-history "$stage" "$results" --benchmark "$benchmark"
(cd "$results" && sha256sum -c "$lock")
for method in phash dct rgb haar-v1 luma hybrid; do
  python3 scripts/copy-research/study.py run "$stage" "$results" --method "$method" --benchmark "$benchmark"
done
python3 scripts/copy-research/study.py summarize "$stage" "$results"
```

Install the [pinned classical dependencies](#c21-classical-copy-detection-replay)
and [licensed CPU SSCD runner](#c22-learned-copy-descriptor-replay) in separate
environments. Use the hash-pinned weights from the historical SSCD
instructions. Run one detector at a time.

```sh
for method in orb sift; do
  "$classical_python" scripts/copy-research/study-geometry.py run "$stage" "$results" --method "$method"
done
"$sscd_python" scripts/copy-research/study-geometry.py run "$stage" "$results" --method sscd --weights "$weights"
"$classical_python" scripts/copy-research/study-geometry.py summarize "$stage" "$results"
```

The [C2.4 report](../../docs/evidence/c2-4/README.md) documents the
frozen protocol, decision metrics and numeric recount.
