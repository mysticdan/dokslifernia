# C2.4b curated 10,000-image research gallery

The frozen research gallery contains **10,000 distinct indexed originals**.
It combines 9,779 newly acquired NASA DSCOVR EPIC Earth observations with
221 exact originals from [the earlier C2.4b acquisition](../c2-4b/README.md).
All 10,000 were perceptually eligible in each of the five native descriptor
runs. Each run scored 14,784 first queries and 2,832 warm repeats with zero
query failures. The cohort is exploratory. Independent final validation
and production still require the human-approved tier.

| Source | Gallery originals | Media |
| --- | ---: | --- |
| NASA DSCOVR EPIC | 9,779 | Satellite natural-color Earth scenes |
| Wikimedia Commons | 153 | 152 ground photographs and one aerial photograph |
| USDA Agricultural Research Service | 66 | 65 ground photographs and one aerial photograph |
| USGS | 2 | Ground photographs |
| **Total** | **10,000** | **219 ground photographs and 9,781 remote-sensing or aerial observations** |

## Collection evidence and admission

NASA Goddard publishes a natural-color date inventory, per-date observation
manifests, and exact archived JPEG thumbnails. NASA's caption attributes
each selected image to its EPIC camera aboard NOAA's DSCOVR spacecraft.
The agency's media policy and Earthdata collection record supply the
rights and provenance basis for this federal imagery. EPIC views the
whole Earth from near the Sun–Earth L1 point, with kilometer-scale
resolution even at the instrument. The archived thumbnails used here are
120 × 120 pixels. The recorded collection scope and item IDs therefore
support automatic non-person admission. A representative sample of 24
archived views confirmed the expected subject and rendition.
[NASA EPIC instrument](https://epic.gsfc.nasa.gov/about/epic) ·
[NASA archive API and file layout](https://epic.gsfc.nasa.gov/about/api) ·
[NASA image and media policy](https://www.nasa.gov/nasa-brand-center/images-and-media/) ·
[NASA Earthdata EPIC Level 1B collection record](https://cmr.earthdata.nasa.gov/search/collections.umm_json?short_name=DSCOVR_EPIC_L1B)

The adapter read the official dated manifests in a seeded order and
selected natural-color observations at least two hours apart within each
UTC date. It used one rendition per acquisition identity. Downloaded
files were pinned by SHA-256 and validated offline within byte, dimension
and decoder bounds. Global checks rejected repeated capture families,
byte digests and decoded raster digests. A conservative near-duplicate
check combined the 128-bit difference hash with a central color-raster
distance. The color check prevents common globe outlines from alone
identifying a duplicate capture. Prior NGA digests were excluded. The
existing C2.4b admission and scoring interfaces consumed 500-row NASA
batches. [Exact rendition manifest](manifest.jsonl.gz)

The admission snapshot held 10,206 acquired NASA renditions. The first
9,987 eligible records in the seeded selection passed bounded validation
with zero admission exclusions. These supplied 9,779 gallery originals
and 208 held-out negatives. The other 363 retained families came from
earlier C2.4b batches, including 142 held-out negatives. There were zero
verified natural-copy pairs and zero new human approvals. The private
acquisition root contains the exact media, receipts and NASA metadata
snapshots. Acquisition finished with 12,306 JPEG downloads totaling
69,766,100 bytes and 1,536 daily catalog snapshots totaling 22,865,219
bytes. Only the frozen assignments contributed to the measurements.
[Acquisition counts, hashes and resources](execution.json)

USGS Landsat item metadata was accessible, and its listed browse media
required sign-in. The original PlantVillage release declares CC BY-SA 3.0.
The Snapshot Serengeti CC0 reference covers the associated metadata, and
the checked image archive declares CDLA permissive terms. These
collections did not contribute images. NASA acquisition used resumable
32-date batches, eight workers and paced requests separated by at least
170 ms after an isolated 503. The runner paused on service failures and
preserved completed receipts. [Landsat data access](https://www.usgs.gov/landsat-missions/landsat-data-access) ·
[PlantVillage release](https://huggingface.co/datasets/mohanty/PlantVillage) ·
[Snapshot Serengeti image archive](https://lila.science/datasets/snapshot-serengeti)

## Full-gallery results

The calibration panel contained 50 positive and 50 held-out negative
families. The evaluation panel contained 216 positive and 300 held-out
negative families. Previous C2.4b assignments were retained. New NASA
query families were allocated by seeded item ordering within separate
calibration and evaluation UTC date partitions. Negatives stayed out of
the gallery and were matched by source and stratum. Both sides received
all 24 existing C2.4 transformation and control cells in render batches
of 256, 256 and 104 sources. All methods queried the same gallery.
[Protocol inherited from the partial run](../c2-4b/protocol.md) ·
[Per-query results](raw-metrics.jsonl.gz) · [Full breakdown](summary.json.gz)

Raw Recall@1 and Recall@10 below are counts out of 216 evaluation
positives per cell. The last column is the pHash distance-5 accepted
Recall@10 and negative queries with an accepted candidate out of 300.
Spatial Luma was measured at raw ranks.

| Evaluation cell | pHash raw @1 / @10 | Spatial Luma raw @1 / @10 | pHash fixed @10 / negative returns |
| --- | ---: | ---: | ---: |
| Original | 216 / 216 | 216 / 216 | 216 / 52 |
| Resize + JPEG | 216 / 216 | 216 / 216 | 216 / 55 |
| Tiny JPEG 20 | 204 / 215 | 215 / 216 | 181 / 44 |
| Brightness | 216 / 216 | 29 / 89 | 214 / 54 |
| Crop | 47 / 83 | 97 / 108 | 0 / 0 |
| Rotation 90° | 0 / 0 | 7 / 29 | 0 / 4 |
| Rotation 15° | 16 / 45 | 99 / 115 | 0 / 0 |
| Reflection | 0 / 0 | 36 / 78 | 0 / 18 |
| Screenshot | 14 / 33 | 8 / 45 | 0 / 0 |
| Rotation + mask + JPEG | 8 / 24 | 22 / 60 | 0 / 0 |

pHash at distance 5 returned a candidate for 52 of 300 unmodified
negatives (17.3%). All 52 were among the 184 NASA negatives. The original
and ordinary-edit cells therefore exceed the 1% descriptive negative
screen. The tiny-JPEG cell had 181 accepted targets and 44 negative
returns. Luma improved raw retrieval for reflection and several geometric
edits. Its raw first candidate was wrong on 180 reflections and 187
brightness edits. The 10,000 observations share strong source
concentration and visual similarity. The evaluation provides exploratory
evidence about that gallery, with separate source and stratum results.

At their existing diagnostic cutoffs, RGB, DCT and Haar accepted 212,
210 and 202 tiny-JPEG targets. They also returned candidates for 119,
170 and 122 matched negatives in that cell. On crops their raw
Recall@10 was 112, 118 and 124, while the same cutoffs accepted zero, one
and one target. [Full breakdown with first-return and abstention metrics](summary.json.gz)

## Resources, replay and verification

The locked Rust 1.96.0 optimized example ran with a two-CPU quota and the
8 GiB cgroup limit. Acquisition started with about 5.6 GiB free. The gallery
occupied 70,076,231 bytes. Offline staging and rendering took 68.36 s
wall and 68.62 s CPU, and the three render batches occupied 924,901,669
bytes. The largest cgroup sample during a descriptor run was 1,904,259,072
bytes. No cgroup OOM event occurred.

| Method | Local p50 / p95 ms | Scan p50 / p95 ms | CPU / wall s | Peak RSS KiB |
| --- | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 0.957 / 3.011 | 0.273 / 0.416 | 34.68 / 35.19 | 76,208 |
| Spatial Luma | 1.016 / 2.704 | 0.383 / 0.563 | 36.31 / 36.89 | 76,332 |
| Spatial RGB | 1.190 / 3.091 | 0.563 / 0.808 | 40.17 / 40.86 | 77,208 |
| Continuous DCT | 1.050 / 2.754 | 0.478 / 0.645 | 37.03 / 37.70 | 76,244 |
| Full Haar | 1.269 / 3.094 | 0.693 / 0.921 | 41.85 / 42.56 | 76,140 |

Local latency includes digest verification, decoding, extraction and IPC.
Scan latency covers in-memory retrieval. The CPU and wall columns also
include each index build, warm repeats and evidence output. Acquisition
continued at its paced rate during these sequential offline runs.

The scored checkout was `5be2c90fc6c0726e16f29d62c161b7b742b09311`.
The frozen plan SHA-256 is
`38a675187903d55d72df5461092574d8d2c64f25860c1f17cb4037b1ba81231c`.
Run identities, benchmark and source digests, exact index diagnostics
and raw evidence digests are in the summary. An independent recount of
the compact published records reconciled 10,350 unique work families
and 88,080 first and warm observations with the published metrics.

Use a private root and the official archive to acquire verified
renditions for a fresh selection.

```sh
umask 077
python3 scripts/c2-4b-epic.py fetch "$private_root" --workers 8 --target 12200
python3 scripts/c2-4b-epic.py admit "$private_root" --target 9987 \
  --out "$nasa_admissions" --prior "$earlier_screens"/*/admitted.json
```

To reproduce the measured cohort, use the pinned earlier and NASA batch
manifests with the frozen role assignment. The published manifest records
the exact rendition digests and role for each source family. The 14,168
transient query edits were removed after scoring. Replay regenerates them
from the retained exact bytes. The full original rank files remain in
private staging. [Artifact checksums](SHA256SUMS)

```sh
python3 scripts/c2-4b-research.py freeze "$private_root" "$roles" "$stage" \
  "$benchmark" "$earlier_screens"/*/admitted.json "$nasa_admissions"/epic-*.json
mkdir "$results"
for method in phash luma rgb dct haar-v1; do
  python3 scripts/c2-4b-research.py run "$stage" "$results" "$benchmark" "$method"
done
python3 scripts/c2-4b-research.py summarize "$stage" "$results"
```

The locked workspace suite passed 31 Rust tests with disposable
PostgreSQL. The benchmark example passed 11 tests. Workspace formatting,
Clippy, the optimized benchmark build, seven C2.4b checks, and the Python
dataset, benchmark, transform, descriptor and quality regressions passed.
Tests confirmed research-only manifests are rejected by both the
production importer and the human-approved final-plan validator.
