# C2.4b general-purpose gallery evaluation

**Composition failed.** The bounded decoder verified 315 distinct eligible
renditions. The gallery contains 234 originals, including 157 ground-camera
photographs, from four providers and five collections. The size shortfall
is 9,766 originals. Every category fell short of its 800-image minimum and
every category fell short of four qualifying subcategories. The full-gallery
freeze rejected the allocation before rendering. The historical NASA EPIC
stress run contributed zero originals or queries.
[Profile](../../../datasets/general-research-profile-v1.json) ·
[Actual composition and query shortfalls](composition.json) ·
[Historical stress results](../c2-4b-bulk/README.md)

| Category | Originals |
| --- | ---: |
| Architecture and infrastructure | 29 |
| Transport | 13 |
| Animals | 29 |
| Plants and fungi | 8 |
| Food and beverages | 21 |
| Electronics | 11 |
| Everyday objects | 4 |
| Landscapes | 35 |
| Industrial machinery | 7 |
| Non-person art | 77 |
| **Total** | **234** |

## Acquisition and admission

| Source | Fresh files retrieved | Fresh originals admitted | Gallery originals |
| --- | ---: | ---: | ---: |
| Wikimedia Commons | 0 | 0 | 127 |
| The Met Open Access | 140 | 56 | 56 |
| National Park Service park galleries | 144 | 28 | 28 |
| Smithsonian Cooper Hewitt and National Zoo | 94 | 23 | 23 |
| **Total** | **378** | **107** | **234** |

The Met bulk CSV supplied candidates whose exact primary image and
public-domain status were confirmed in the official object API.
Smithsonian Open Access supplied unit metadata shards and exact assets
from its public S3 release. Admission required the media item's CC0
usage field. NPS supplied park image URLs and credits through its official
catalog. The image requests used cached catalog pages after the catalog
returned HTTP 429. Only NPS-credited items with documented federal rights
proceeded to screening.
[Met release](https://github.com/metmuseum/openaccess) ·
[Smithsonian release](https://registry.opendata.aws/smithsonian-open-access/) ·
[NPS catalog documentation](https://www.nps.gov/subjects/developer/api-documentation.htm) ·
[NPS media rights](https://www.nps.gov/aboutus/disclaimer.htm)

The new sources contain mixed content. The exact-file screen excluded
people, unresolved figurative content, private capture metadata, aerial
views and unresolved or repeated work families. The earlier C2.4b ledger
supplied 208 retained files with existing screening evidence, including
81 held-out negatives. The profile excluded 124 earlier renditions below
the minimum short axis, 4 excluded media and 27 records with excluded or
unresolved content, taxonomy or custody. The research gate checked work,
item, exact-byte and decoded-raster uniqueness before allocating roles.
[Acquisition totals and release hashes](acquisition.json) ·
[Exact admitted rendition manifest](manifest.jsonl.gz)

The 378 fresh image downloads totaled 905,928,009 bytes. The file header
preflight rejected 230 downloads under the existing dimension and pixel
bounds. Exact-image screening excluded 41 of the remaining 148. The
admitted staging input used 120,395,828 bytes. The composition gate
verified exact files using the existing decoder. No file exceeded its
10 MiB, 4,096-axis or 6 MP input bounds during the benchmark.

The Library of Congress HABS archive and Art Institute of Chicago image
endpoint returned HTTP 403. The Art Institute data archive was available
as metadata. The Smithsonian IIIF probe returned HTTP 503. The public S3
release provided an authorized route for selected CC0 assets. The checked
Fruits-360 and Nutrition5k food datasets require CC BY-SA 4.0 and CC BY
4.0 respectively. The earlier USDA food and agriculture candidates lacked
a qualifying exact rendition at the staged resolution. These checks left
especially large gaps in food, everyday objects, electronics and industrial
machinery.
[HABS catalog](https://www.loc.gov/pictures/collection/hh/) ·
[Art Institute data release](https://github.com/art-institute-of-chicago/api-data) ·
[Fruits-360 data card](https://www.kaggle.com/datasets/moltean/fruits) ·
[Nutrition5k release](https://github.com/google-research-datasets/Nutrition5k)

## Partial-gallery benchmark

The fallback used the same 234 originals. The retained panel contained
16 calibration pairs and 60 evaluation pairs per edit, matched by
provider and category. Five unmatched negative controls stayed out of
the fallback. Two panels covered all 24 existing original and edit
cells, with 3,648 first queries per descriptor. The plan pins the source
bytes and the expected relationship for every query.
[Protocol](../c2-4b/protocol.md) ·
[Frozen fallback composition](partial-composition.json) ·
[Frozen fallback plan](partial-plan.json.gz)

Raw Recall@1 and Recall@10 are counts out of 60 for each evaluation
cell. The last column shows pHash distance-5 Recall@10 out of 60
and held-out negative queries with an accepted candidate out of 60.
Spatial Luma uses raw ranking. The full tables include Recall@100,
wrong first returns, abstentions, and breakouts by source and category.
[Full metrics and run records](partial-summary.json.gz)

| Evaluation cell | pHash raw @1 / @10 | Spatial Luma raw @1 / @10 | pHash fixed @10 / negative returns |
| --- | ---: | ---: | ---: |
| Original | 60 / 60 | 60 / 60 | 60 / 0 |
| Resize + JPEG | 60 / 60 | 60 / 60 | 60 / 0 |
| Tiny JPEG 20 | 60 / 60 | 60 / 60 | 52 / 0 |
| Brightness | 60 / 60 | 13 / 34 | 59 / 0 |
| Crop | 27 / 47 | 48 / 54 | 0 / 0 |
| Rotation | 0 / 1 | 2 / 14 | 0 / 0 |
| Rotate 15° | 14 / 37 | 52 / 60 | 0 / 0 |
| Screenshot | 9 / 35 | 5 / 13 | 0 / 0 |
| Rotate + mask + JPEG | 8 / 25 | 11 / 35 | 0 / 0 |

Each descriptor indexed all 234 originals. The scorer recorded zero query
errors across both panels. Measurements used one scoring worker in an
8 GiB cgroup and 3,648 first queries plus 2,208 warm queries per descriptor.
Peak RSS below is the reaped scorer process peak. The 152 query sources
produced 515,344,210 bytes of temporary rendered edits.

| Method | Index time (s) | Wall time (s) | Child CPU (s) | Child peak RSS (MiB) |
| --- | ---: | ---: | ---: | ---: |
| pHash | 6.54 | 26.15 | 15.32 | 52.9 |
| Spatial Luma | 6.59 | 29.88 | 13.53 | 51.5 |
| RGB | 6.53 | 25.16 | 13.27 | 51.3 |
| DCT | 7.49 | 26.47 | 13.55 | 51.2 |
| Haar | 6.31 | 25.59 | 13.46 | 51.2 |

The highest sampled cgroup memory across scoring runs was 4.53 GiB.
The scorer revision was `21aa82a1a34972c09935fa480fd00200d8c03b87`. All five methods used
binary SHA-256 `053d05ff5e812e416f4c8251975a018b9e1fa0629d7373b5d60de22fe5b35ad5`.
The category imbalance and small panels limit these results to exploratory
research. The independent final-validation and production gates retain their
original human approval requirements.

## Reproduce or resume

The private C2.4b workspace retains exact bytes, rights snapshots,
admission batches, role allocations and per-query logs. From the repository
root, set `stage` to that private `c2-4b-general` directory and `benchmark`
to the existing release example. The audit below exits with status 1 and
writes the failed composition report. Use fresh output paths.

```sh
python3 scripts/c2-4b-research.py check-composition "$stage" "$stage/roles.json" \
  "$stage/recheck.json" "$benchmark" "$stage"/allocated/*.json

python3 scripts/c2-4b-research.py freeze "$stage" "$stage/partial-roles.json" \
  "$stage/replay-stage" "$benchmark" "$stage"/partial-allocated/*.json --partial
mkdir "$stage/replay-results"
for method in phash luma rgb dct haar-v1; do
  python3 scripts/c2-4b-research.py run "$stage/replay-stage" \
    "$stage/replay-results" "$benchmark" "$method" --partial || exit
done
python3 scripts/c2-4b-research.py summarize "$stage/replay-stage" "$stage/replay-results"
```

The exact manifest lists official rendition URLs, measured and native
dimensions, license records and SHA-256 hashes. The compressed plan
preserves the query specifications. Pin the recorded scorer revision and
verify source and binary digests when comparing performance runs.
[Artifact checksums](SHA256SUMS)
