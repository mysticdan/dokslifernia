# C2.4b gallery and held-out acquisition

**Composition failed.** The allocation retains all 996 previous gallery
originals and adds 483 gallery originals and 116 held-out negatives.
The bounded decoder verified 1,676 distinct renditions, comprising
**1,479 gallery originals** and **197 held-out negatives**. The gallery
includes 1,347 ground-camera photographs. All categories remain below
the 800-image minimum, and the gallery is **8,521 originals short**.
The full freeze rejected the allocation before materializing a stage.
No benchmark ran. NASA EPIC and the historical pilot remain outside this
allocation. [Composition report](composition.json) ·
[Numeric profile](../../../datasets/general-research-profile-v1.json) ·
[Previous acquisition](../c2-4b-acquisition/README.md)

| Category | Gallery | Calibration negatives | Evaluation negatives |
| --- | ---: | ---: | ---: |
| Architecture and infrastructure | 44 | 4 | 11 |
| Transport | 30 | 2 | 8 |
| Animals | 223 | 5 | 30 |
| Plants and fungi | 394 | 5 | 30 |
| Food and beverages | 238 | 4 | 10 |
| Electronics | 54 | 5 | 17 |
| Everyday objects | 292 | 3 | 10 |
| Landscapes | 47 | 4 | 14 |
| Industrial machinery | 25 | 3 | 6 |
| Non-person art | 132 | 5 | 21 |
| **Total** | **1,479** | **40** | **157** |

All ten categories have five calibration-positive families. The 107
evaluation-positive families meet the total requirement. Transport has
eight, two short of its category requirement. The held-out panels
need 10 more calibration negatives and 143 more evaluation negatives.
The role allocation preserves every earlier role and samples new
independent families within categories. Five plant subcategories now
meet the 50-image threshold. [Roles and exact renditions](manifest.jsonl.gz)

## Acquisition and screening

| Source | Exact files staged | New gallery | New held-out |
| --- | ---: | ---: | ---: |
| iNaturalist Open Data | 517 | 336 | 49 |
| Cleveland Museum of Art Open Access | 119 | 54 | 26 |
| Amazon Berkeley Objects | 149 | 38 | 16 |
| Wikimedia Commons Quality Images | 130 | 54 | 25 |
| Open Images | 1 | 1 | 0 |
| **Total** | **916** | **483** | **116** |

- The iNaturalist publisher links individual source dimensions, creator
  credit and media licenses to the official large renditions. The audit
  excluded visible hands, ambiguous scenes, and 72 observations drawn
  from an overly broad monocot query. The follow-up used the verified
  Poaceae family ID. [Release and rendition documentation](https://github.com/inaturalist/inaturalist-open-data)
- Cleveland supplied CC0 records linking the study JPEG to its full
  master dimensions. The publisher URLs were used with pixel-dimension
  verification. Six returns differed from their recorded study dimensions.
  The content screen excluded figurative and unresolved works.
  [Cleveland Open Access](https://www.clevelandart.org/open-access)
- The ABO catalog-photo inventory complements the earlier turntable
  selection. The screen removed product variants, promotional overlays,
  and ambiguous renders. Wikimedia supplied individually licensed,
  publisher-resized photos. Its screen excluded people, repeated views,
  aerial imagery, and items outside the selected subject classes.
  [ABO release](https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/README.md) ·
  [Wikimedia reuse policy](https://commons.wikimedia.org/wiki/Commons:REUSE)
- Open Images supplied titles, photographer credits and a per-image
  license and native digest inventory. Of 619 attempted records, one
  had a matching native original and a qualifying study rendition.
  The other originals failed digest or byte checks, returned HTTP
  404 or 410, or timed out. [Open Images release](https://storage.googleapis.com/openimages/web/download_v7.html)

The candidate files totaled 336,528,305 bytes. Verified gallery and
held-out files totaled 465,013,138 bytes. Of the new eligible renditions,
534 have a long axis between 512 and 1,024 pixels. The composition check
used the existing isolated decoder under the 8 GiB memory limit and
reported zero item validation errors. [Counts and inventory hashes](acquisition.json)

The checked Geograph bulk sets include 224- and 255-pixel releases below
the profile’s short-axis floor. The cited 14 GB collection exceeded
available workspace space. The Ohio, Indiana, New Zealand and SWG
camera-trap releases use CDLA terms outside the research license list.
The AMMonitor public-domain constituents request individual owner
notification, so they were left out of this pass. [Geograph releases](https://data.geograph.org.uk/datasets.html) ·
[AMMonitor release terms](https://lila.science/datasets/ammonitor-camera-traps/)

## Recheck the allocation

The private `c2-4b-coverage` workspace contains the exact staged media,
rights snapshots, admission and audit records, and role assignments.
Set `stage` to that directory and `benchmark` to the existing release
example. The binary serves only as the bounded rendition decoder during
this check. The command exits with status 1 and writes the failed
composition report.

```sh
python3 scripts/c2-4b-research.py check-composition "$stage" "$stage/roles.json" \
  "$stage/recheck.json" "$benchmark" "$stage"/allocated/*.json
```

[Artifact checksums](SHA256SUMS)
