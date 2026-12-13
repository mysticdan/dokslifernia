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
0.50 to 0.99, and the cutoff-free results are separate. Scores are
similarities. There is no score normalization across the cohort, no
fitting, no SHA equality override and no reranking. [Upstream inference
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
