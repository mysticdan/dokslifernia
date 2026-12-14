# C2.4b acquisition-first evidence

**Composition failed.** The gate verified 1,077 exact eligible renditions,
including 81 held-out controls. The allocation contains **996 gallery
originals**, including 762 new originals and 918 ground-camera photos.
Eight providers and ten distinct collections contributed gallery originals.
The gallery is 9,004 originals short. All ten categories remain below the
800-image minimum. The full freeze rejected the allocation before staging
any score inputs. No full or partial benchmark was executed in this pass.
NASA EPIC contributed zero gallery originals or controls.
[Machine-readable composition](composition.json) · [Numeric profile](../../../datasets/general-research-profile-v1.json) ·
[Previous acquisition evidence](../c2-4b-general/README.md) · [Separate NASA stress evidence](../c2-4b-bulk/README.md)

| Category | Originals |
| --- | ---: |
| Architecture and infrastructure | 36 |
| Transport | 23 |
| Animals | 31 |
| Plants and fungi | 248 |
| Food and beverages | 231 |
| Electronics | 23 |
| Everyday objects | 272 |
| Landscapes | 41 |
| Industrial machinery | 13 |
| Non-person art | 78 |
| **Total** | **996** |

## Exact acquisition and rights

| Publisher release | Fresh staged candidates | New gallery originals |
| --- | ---: | ---: |
| Amazon Berkeley Objects | 292 | 274 |
| Nutrition5k | 337 | 181 |
| PlantVillage | 240 | 240 |
| Fruits-360 original-size | 29 | 29 |
| Wikimedia Commons Featured Pictures | 35 | 28 |
| Smithsonian Open Access | 27 | 10 |
| **Total** | **960** | **762** |

- **Amazon Berkeley Objects.** The official listing shards and turntable
  CSV identify individual product captures. The selection kept one view
  per product family and excluded near-identical variants, including several
  cable and notebook variants. The image credit is Amazon.com. The
  manifest retains the separately required archive credits. [Official CC BY 4.0 release](https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/README.md)
- **Nutrition5k.** The official bucket supplied native 640 × 480 RGB
  photographs and plate metadata. A representative audit found worn shoes,
  capture codes, an equipment-only frame and repeated compositions. The
  full selected batch received an exact-file content screen. Conservative
  capture-time and ingredient-family exclusions kept one representative
  of related plates. [Official CC BY 4.0 release](https://github.com/google-research-datasets/Nutrition5k)
- **PlantVillage and Fruits-360.** PlantVillage supplied raw color JPEGs
  selected by the publisher's explicit leaf groups. Fruits-360 supplied
  one original-size photograph per broad produce group, with the
  publisher's backdrop processing recorded. All selected bytes matched
  Git blob digests. Eight additional Fruits-360 downloads fell below
  the native short-axis floor before staging. [PlantVillage CC BY-SA 3.0 release](https://huggingface.co/datasets/mohanty/PlantVillage) ·
  [Fruits-360 CC BY-SA 4.0 release](https://github.com/fruits-360/fruits-360-original-size)
- **Commons and Smithsonian.** Each featured Commons work retained its
  exact file license, revision, creator credit and provider-resized
  rendition. Smithsonian provided CC0 media using the same published
  asset IDs and native dimensions as its archive, with the official
  960-pixel rendition replacing previously oversized files. Both mixed
  collections received item-level content screening. [Commons reuse policy](https://commons.wikimedia.org/wiki/Commons:REUSE) ·
  [Smithsonian Open Access](https://registry.opendata.aws/smithsonian-open-access/)

The 762 new originals comprise 462 CC BY, 290 CC BY-SA and 10 CC0
images. Of those, 386 used a rendition with a 512–1,024-pixel long axis.
The 960 staged candidates totaled 170,498,895 bytes. The verified
gallery and held-out files totaled 225,718,371 bytes. The decoder ran
within the existing per-file limits in an 8 GiB cgroup and reported
zero item-level validation errors for the final allocation.
[Acquisition records and source inventory hashes](acquisition.json) ·
[Exact rendition and attribution manifest](manifest.jsonl.gz)

The catalog supply remained concentrated in single subjects. For example,
ABO's eligible turntable objects skewed toward furniture and PlantVillage
provided three qualifying plant subcategories. The checked iNaturalist
competition archive and University of Washington RGB-D collection impose
noncommercial or redistribution restrictions. ObjectNet's custom terms
forbid parameter tuning. The Library of Congress HABS request returned
HTTP 403. [iNaturalist competition terms](https://github.com/visipedia/inat_comp/tree/master/2021#terms-of-use) ·
[University of Washington RGB-D dataset](https://rgbd-dataset.cs.washington.edu/dataset.html) ·
[ObjectNet terms](https://objectnet.dev/download.html#license) ·
[Library of Congress HABS catalog](https://www.loc.gov/pictures/collection/hh/)

## Recheck the allocation

The private `c2-4b-licensed` research directory retains exact staged bytes,
rights snapshots, admission batches and role assignments. The published
manifest records the official rendition URLs and exact digests. Use the
existing release benchmark binary only as the bounded rendition decoder
for this check. The command exits with status 1 and writes the failed
composition report.

```sh
python3 scripts/c2-4b-research.py check-composition "$stage" "$stage/roles.json" \
  "$stage/recheck.json" "$benchmark" "$stage"/allocated/*.json
```

The policy change applies to offline research. Production import and
independent final validation retain their existing human approval and
CC0/public-domain requirements. No image bytes are in the evidence bundle.
[Dataset policy](../../datasets.md) · [Artifact checksums](SHA256SUMS)
