# C2.4b real-world research acquisition and evaluation

**Partial execution.** C2.4b indexed **221 of the required 10,000** newly
research-eligible originals in one frozen offline gallery. The shortfall is
**9,779**. SHA-256/pHash, Spatial Luma, Spatial RGB, continuous DCT and full
Haar all ran against that gallery. The gallery has 219 ground photographs
and two aerial camera views. There were no newly human-approved items or
verified natural-copy pairs. [Protocol](protocol.md) · [Acquisition ledger](acquisition.json)

## Acquisition and screening

| Source | Item rights or access checked | Renditions screened | Excluded at screening | Research-eligible | Indexed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Wikimedia Commons | 566 | 543 | 290 | 253 | 153 |
| USDA Agricultural Research Service | 249 | 234 | 126 | 108 | 66 |
| USGS | 17 | 10 | 8 | 2 | 2 |
| **Total** | **832** | **787** | **424** | **363** | **221** |

The original queue had 393 leads. We attempted its 354 photograph leads.
The other 39 covered Smithsonian artwork and USGS remote-sensing leads.
Seventeen successful fixed discovery pages returned 784 record occurrences
and supplied 478 distinct additional leads. These included USDA livestock
and laboratory photos, USGS hazards and Kīlauea gallery entries, and Commons
CC0 subject searches. Forty-five attempted records did not clear the rights,
provenance, supported format or access checks for their particular rendition.
The 787 fetched renditions used 51,722,549 bytes. Source evidence snapshots
used 12,207,488 bytes. [Acquisition ledger and public source URLs](acquisition.json)

Item-level checks used pinned Commons own-work CC0 file versions, individual
USDA gallery pages with matching image numbers and credits under the ARS
public-domain policy, and individual USGS public-domain declarations with
USGS photo credits. Rights records bind the exact provider-selected display
rendition. An assistant visually inspected 34 private contact sheets made
from the actual bytes, with conservative exclusions for people, partial
bodies, possible identifiers, ambiguous works, artwork or graphics with
unclear underlying rights, screenshots, and repeat photo sequences. An
additional EXIF check excluded renditions containing capture locations or
hardware serials and allowed two previously inspected clean renditions from
the same USGS episodes to replace the flagged views. Source records, known
series and depicted scenes supplied work-family evidence. Global checks
found unique record IDs, family IDs, selected byte digests and decoded
raster digests across the 363 selected items. A supplementary horizontal and
vertical difference-hash check flagged zero of 65,703 pairs at combined
Hamming distance ≤13. This diagnostic cannot resolve every copied crop,
rotation, or heavily edited work. [Rendition and rights manifest](manifest.jsonl.gz)

The gallery covers nine strata. It is concentrated in wildlife and botany
(61), food (49), and landscapes (42). Transport contributes 19, architecture
and infrastructure 17, electronics 13, industrial machinery nine, everyday
objects seven, and agriculture four. The gallery includes no document or
digitized artwork stratum. Commons contributes 69.2% of the gallery.

Twelve Commons search requests reported a temporary search-busy error
across their initial and continuation passes. The Smithsonian photograph
search returned HTTP 403. The bounded GBIF probe showed that occurrence
level CC0 can accompany non-CC0 image licenses, and the sampled plant leads
were community observations. The official ARS lab gallery contained many
people, and USGS photographs often repeated the same eruption episode.
The available reviewed renditions and reliable visual/family-screening
capacity fell short of a 10,000-image corpus. All acquired renditions had a
recorded disposition at handoff. Private acquisition receipts, provider
snapshots, decisions and eligible bytes support resumption. The 424
excluded image files, mixed screening previews and rendered query images
were removed after verification. Replay creates fresh renders from the
retained exact bytes.

## Held-out evaluation

The calibration panel had 26 positives and 26 held-out negatives. The
exploratory evaluation panel had 116 positives and 116 held-out negatives,
short of the 300-negative target by 184 families. Positives belong to the
one shared 221-image gallery. The two query panels share no families.
Negatives are independent originals matched by source and subject stratum.
USGS gallery items were left outside the query panels because their cell
lacked enough families to form both sides of both panels. There are no
explicitly linked hard-negative pairs. Both sides of both panels received
the same 24 ordinary, severe and geometric cells. Two render batches of
256 and 28 sources supplied a single gallery comparison per descriptor.
Each descriptor scored 6,816 first queries and 2,448 warm repeats with
zero query failures. All 221 gallery entries were perceptually eligible
for each descriptor. [Per-query ranks, outcomes and timings](raw-metrics.jsonl.gz)

Raw results below are counts out of 116 exploratory positives per edit.
The first ranked image and Recall@10 are separate retrieval measurements.
The full summary includes Recall@100, fixed-point wrong assignments,
source and stratum cells, and paired wins and losses. [Full metrics](summary.json.gz)

| Edit | pHash raw @1 / @10 | Luma raw @1 / @10 | pHash accepted @10 |
| --- | ---: | ---: | ---: |
| Exact original | 116 / 116 | 116 / 116 | 116 |
| Resize + JPEG | 116 / 116 | 116 / 116 | 116 |
| Full JPEG 20 | 116 / 116 | 116 / 116 | 116 |
| Tiny JPEG 20 | 115 / 116 | 116 / 116 | 93 |
| Brightness | 116 / 116 | 29 / 89 | 114 |
| Crop | 58 / 93 | 97 / 109 | 0 |
| Rotation 90° | 1 / 5 | 7 / 32 | 0 |
| Rotation 15° | 24 / 63 | 99 / 112 | 0 |
| Reflection | 0 / 1 | 36 / 75 | 0 |
| Screenshot | 24 / 69 | 8 / 45 | 0 |
| Rotation + mask + JPEG | 12 / 44 | 22 / 60 | 0 |

Luma gained 74 reflected targets in the raw top ten, 50 rotation-15°
targets with one loss, and 19 cropped targets with three losses against
pHash. It lost 27 brightness targets and, on screenshots, gained 15 and
lost 39. It returned the wrong first candidate on 80 reflections, 87
brightness changes and 108 screenshots. Both methods put all 116 tiny
JPEG targets in the raw top ten. pHash at distance 5 accepted 93 of
those tiny edits. Luma was evaluated at raw rank only. The fixed pHash
point accepted zero of 116 matched negatives in every edit cell, while
raw Luma supplied candidates for all 116 in each cell by design. The
negative families recur across cells. The sample cannot establish a 1%
population error rate.

Among the additional descriptors, RGB achieved raw Recall@10 of 113/116
on crop, 86/116 on reflection and 89/116 on rotation plus mask plus JPEG.
Its historical fixed point accepted zero targets in all three cells. The
historical DCT, RGB and Haar points accepted 110, 112 and 102 tiny JPEG
positives respectively, with no accepted matched negatives in that cell.
The geometry findings justify further research into retrieval candidates.
The poor rotation, reflection and screenshot acceptance supports keeping
these results exploratory. ORB and learned descriptors were outside the
completed comparison. [Full native comparison](summary.json.gz)

## Resources and verification

Linux x86-64, Rust 1.96.0, an optimized locked build, a two-CPU cgroup quota,
and the enforced 8 GiB memory limit. Acquisition started with about 7.4 GiB
free before builds and staging. The staged originals occupied 22,656,876
bytes, including 14,589,567 gallery bytes. Rendered derivatives occupied
793,467,490 bytes across the two batches. Stage and render took 28.78 s
wall and 28.74 s CPU. The bounded decoder handled one image at a time.
The largest sampled cgroup usage during scoring was 2,684,628,992 bytes,
including filesystem cache. The overall cgroup peak was 3,554,381,824 bytes
and the OOM counter stayed zero. The ledger includes separate acquisition
wall, CPU, and RSS for the institutional expansion and Commons continuation.

| Descriptor | Local p50 / p95 ms | Scan p50 / p95 ms | CPU / wall s | Peak RSS KiB | Index descriptor bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 1.34 / 2.60 | 0.0057 / 0.0065 | 16.76 / 16.75 | 53,200 | 1,768 |
| Spatial Luma | 1.30 / 2.61 | 0.0077 / 0.0088 | 19.35 / 19.50 | 53,192 | 7,072 |
| Spatial RGB | 1.31 / 2.59 | 0.0113 / 0.0122 | 18.64 / 18.69 | 53,068 | 21,216 |
| Continuous DCT | 1.27 / 2.47 | 0.0096 / 0.0104 | 18.49 / 18.53 | 53,068 | 15,470 |
| Full Haar | 1.31 / 2.52 | 0.0140 / 0.0155 | 19.14 / 19.15 | 53,328 | 27,846 |

Local time includes digest checks, decode, extraction and pipe IPC. Scan
time is the native in-memory retrieval. CPU and wall include index
construction, first queries, warm repeats and evidence output. These
are offline measurements with one query in flight.

The scored checkout was `95222b86a957b636cf91c608fcf095e37a83294c`.
The frozen plan SHA-256 is
`4c2162fd34e3ba43690758a41e0e43d1576f3a6dfe60192b808124fc1d247835`.
The five run identities, benchmark SHA-256, source hashes and raw result
hashes are in the compressed summary. An independent enumeration of the
published records reconciled 363 unique families, 46,320 query rows and
240 method/panel/edit groups with the summary. The scorer also validated
complete gallery scans, source parity, file digests and warm rank parity.

Passed `cargo fmt`, workspace Clippy and release-profile builds, the locked
workspace suite with disposable PostgreSQL 16 (31 tests), and the locked
benchmark example suite (11 tests). Passed the existing Python dataset,
benchmark-gate, candidate, transform and quality regressions and five
focused C2.4b checks. The production manifest deserializer rejected the
research admission schema. The independent final-plan validator rejected
the distinct research plan. Production parser and application runtime
paths retain their original contracts.

| Gate | Status |
| --- | --- |
| Acquisition and offline indexing of 10,000 new originals | **BLOCKED**, 221 of 10,000 |
| Partial-gallery evaluation and matched transformation coverage | **PASS**, pHash, Luma, RGB, DCT and Haar |
| Descriptive quality | **Mixed**, geometric and tone failures remain |
| Independent human-approved P0-C acceptance and production approval | **BLOCKED**, unchanged gates |
| Production SQL/HTTP benchmark, public deployment and release | **NOT RUN** |

## Resume and replay

Keep the private acquisition receipt root and accepted screened bytes. The
catalog adapter resumes from receipts. `--topic` selects a fixed Commons,
USDA or USGS discovery query. Run `--discover` before acquisition for a new
topic and page. The screening command accepts earlier packet JSON paths via
`--previous`. The decision JSON contains `packet_sha256`, a screening
`method`, and an `items` array in packet order. Each item contains the
packet's `id` and `sha256`, its `state` (`excluded` or
`research-eligible`), and the observed `observation`. Eligible items also
need `family`, `family_basis`, and `media_type`. A changed corpus needs
a fresh freeze and result directory.

```sh
umask 077
python3 scripts/c2-4b-acquire.py "$private_acquisition" usda --offset 0 --limit 100
python3 scripts/c2-4b-acquire.py "$private_acquisition" commons --topic wildlife --discover
python3 scripts/c2-4b-acquire.py "$private_acquisition" commons --topic wildlife
python3 scripts/c2-4b-research.py screen "$private_acquisition" "$new_screen_batch"
python3 scripts/c2-4b-research.py admit "$private_acquisition" "$new_screen_batch/packet.json" \
  "$new_screen_batch/decisions.json" "$new_screen_batch/admitted.json"
python3 scripts/c2-4b-research.py assign "$roles" "$private_screens"/*/admitted.json
python3 scripts/c2-4b-research.py freeze "$private_acquisition" "$roles" "$stage" \
  "$benchmark" "$private_screens"/*/admitted.json
mkdir "$results"
for method in phash luma rgb dct haar-v1; do
  python3 scripts/c2-4b-research.py run "$stage" "$results" "$benchmark" "$method"
done
python3 scripts/c2-4b-research.py summarize "$stage" "$results"
```

The original rendition bytes, unabridged native rank files and item review
records remain outside Git. The compact manifest records public source and
rendition identifiers, licensing evidence and the exact screened digest.
The numeric artifacts carry each query’s top result, target rank, cutoff
outcome where applicable, and phase timings. [Artifact checksums](SHA256SUMS)
