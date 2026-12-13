# C2.3b real-world candidate review

The queue contains **393 pending metadata candidates** across four sources and
ten subject strata. The first review packet contains 100. The preparation gate
passes. Expanded-gallery evaluation is **BLOCKED** pending individual human
approval of exact renditions and cohort freezing. The separate Haar experiment
uses the historical approved NGA gallery and generated controls.
[Dataset plan](../../docs/research/REAL_WORLD_DATASET_PLAN.md)

## Discovery and counts

Selection used fixed searches on the Commons official API, the Smithsonian
Open Access API, and bounded USDA ARS and USGS gallery pages. The source and
subject choices came before any image scoring. Each metadata page was capped
at 2 MB. The selection file pins the 22 retained snapshots by SHA-256 with query,
capture time, source, stratum and an explicit selection of stable provider IDs.
The snapshots total 1,548,713 bytes and were captured on 2026-12-13 UTC. Exact
response bytes stay in local staging. The committed manifest is a sanitized
extract with a digest for each source snapshot. Current catalog queries may
return different records. [Selection](c2-3b-selection.json) · [Candidate manifest](c2-3b-candidates.json)

| Source | Discovered unique | Pending for item review | First packet |
| --- | ---: | ---: | ---: |
| Wikimedia Commons | 417 | 216 | 29 |
| USDA ARS | 184 | 131 | 29 |
| Smithsonian Open Access | 140 | 33 | 29 |
| USGS | 15 | 13 | 13 |
| **Total** | **756** | **393** | **100** |

The ledger has 762 catalog record occurrences across snapshots, 394 selection
occurrences and one repeated selected source ID. The other 363 unique records
were left out at discovery. No human rejection decision is recorded for those
records. Discovery filtered on subject and media metadata, excluding obvious
portraits, depictions of people, unrelated results, unsupported formats and
unsubstantiated license claims. Shared series, incidental people and document
content still need an image-level check. The seed
`c2-3b-catalog-review-2026-12` orders candidates within each stratum by SHA-256
and rotates sources and their strata for the first packet. No role was assigned.
All source/stratum combinations have zero staged images, zero human-reviewed
items, zero approved or rejected decisions, zero indexed candidates and zero
evaluated candidates. The queue has zero verified natural variant pairs.

| Proposed stratum | Commons | USDA ARS | Smithsonian | USGS | Pending total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Agriculture | 20 | 21 | 0 | 0 | 41 |
| Architecture and infrastructure | 31 | 0 | 0 | 0 | 31 |
| Electronics | 24 | 0 | 0 | 0 | 24 |
| Everyday objects | 32 | 0 | 0 | 0 | 32 |
| Food | 14 | 48 | 0 | 0 | 62 |
| Industrial machinery | 25 | 0 | 0 | 0 | 25 |
| Landscapes | 46 | 15 | 0 | 13 | 74 |
| Non-person artwork | 0 | 0 | 33 | 0 | 33 |
| Transport | 24 | 0 | 0 | 0 | 24 |
| Wildlife and botany | 0 | 47 | 0 | 0 | 47 |

There are 354 presumed photographs, 33 digitized artworks and six
remote-sensing candidates. Scene leads include outdoor bridges, rail vehicles
and tracks, mountains and water, tabletop objects and electronics, studio
specimens and farm scenes. Non-person public documents are a gap. Commons
accounts for 55% of the queue. Artwork comes from a single source. USDA's
wildlife and botany group leans toward plants and arthropods. The USGS
volcano candidates include multiple views of the same site and episode.
These and recurring Commons product series need relationship review before
independent group counts. Transport, electronics and machinery need source
diversification. Metadata cannot establish the camera, scan or editing history.

The Commons file records report a median longest axis of 3,984 pixels
(range 265–15,189). Smithsonian catalog artwork dimensions have a median
longest axis of 4,800 (range 2,560–8,000). USDA and USGS gallery dimensions
describe thumbnails where supplied. Native dimensions, staged bytes, and
exact image digests for reviewed renditions will come from the human review.
No candidate image bytes were retrieved or committed.

## Source checks

- Commons candidates have a file-level CC0 metadata lead and a file-version
  timestamp. Check the exact version, original source, third-party material,
  identifiable people, and jurisdiction-specific rights on the file page. A
  CC0 label on a reupload warrants tracing the original.
  [Commons reuse](https://commons.wikimedia.org/wiki/Commons:REUSE)
- Smithsonian art candidates contain an explicit `usage.access=CC0` on the
  catalog image. The locomotive, engine and radio queries returned 105
  records with no immediately available CC0 media in the sampled responses.
  The botany query returned zero rows. Keep those leads outside the packet.
  [Smithsonian Open Access](https://www.si.edu/openaccess/faq)
- USDA uses the gallery's public-domain default as a review lead. Its rights
  page and the sample carrot/onion/garlic/cucumber item page returned HTTP
  200. Check the full item for exceptions and carry the required credit.
  [USDA media rights](https://www.ars.usda.gov/oc/images/copyright/) · [Sample item](https://www.ars.usda.gov/oc/images/photos/k7246-9)
- USGS provides gallery leads and item links. The sample Kīlauea and San
  Francisco Bay item pages displayed a Public Domain notice. Check the exact
  image credit and any partner terms. Two pagination probes returned the
  same latest image IDs, and the program-specific geology gallery URL returned
  HTTP 404. The remote-sensing leads remain their own media type.
  [USGS rights](https://www.usgs.gov/information-policies-and-instructions/acknowledging-or-crediting-usgs) · [Sample item](https://www.usgs.gov/media/images/satellite-image-san-francisco-bay)

Separate discovery probes returned HTTP 403 for the AIC API and HTTP 410 for
the Met API. NASA's library API returned metadata including partner credits and
artistic concepts. Those probes contributed zero records to the queue above.
The official four-source sample was sufficient for this stage.

## Private review workflow

Generate the same first packet from the committed manifest. The HTML contains
item and rights links. The CSV binds each pending record to the manifest digest.
Generation runs offline and does not fetch thumbnails or media.

```sh
python3 scripts/dataset-review.py review datasets/c2-3b/c2-3b-candidates.json \
  /path/to/new/private/review-packet --limit 100
```

With the original local snapshots named `<key>.snapshot`, the normalized
manifest is reproduced byte for byte. Use the selection's fixed metadata URLs
for any future bounded refresh, add an official Smithsonian API key locally
where needed, and create a fresh selection with fresh snapshot hashes if the
catalog changed. Follow rate limits and `Retry-After`. The raw responses may
contain unrelated metadata and should remain outside Git.

```sh
python3 scripts/dataset-review.py build datasets/c2-3b/c2-3b-selection.json \
  /path/to/local/snapshots /path/to/new/candidates.json
cmp datasets/c2-3b/c2-3b-candidates.json /path/to/new/candidates.json
```

1. Open the HTML locally. Read the official item page and its image-specific
   rights and credit. Record the evidence URL and rights basis. Reject
   unclear rights, unsupported licenses and unsuitable subject descriptions.
2. For an item with adequate rights evidence, the human reviewer may obtain
   one exact rendition at a time through the provider's documented workflow
   and inspect it in a private, bounded local viewer. For a review batch of
   at most 100, reserve up to 1 GiB of private storage. Use JPEG/PNG within the
   current 10 MiB, 20 megapixel and 8,192-pixel-axis importer limits if the
   rendition will be considered for eventual ingestion. If a published size is
   out of bounds, review a documented eligible rendition and bind approval to
   those exact bytes. The current C2.3b benchmark decoder has the smaller
   frozen NGA fixture bounds. Keep all candidate review files outside the
   approved gallery and Git.
3. Examine the full image for people, identifying information, sensitive
   documents and any uncertain depiction. Record the original SHA-256 when
   available, and the selected filename, provider/version ID, byte count,
   pixel dimensions and SHA-256 of the exact inspected bytes. Verify the
   license and relationship between versions even when two images look alike.
   Record explicit rights and non-person decisions, human review reference,
   time and reason in the private CSV. Use pending for unresolved cases.
4. Check work families across records, versions, captures, series and
   providers, including historical NGA overlap. Record stable family labels,
   documented same-image variants and related-but-independent examples.
   Unresolved relationships stay unassigned. Only a curator can assign roles
   and freeze disjoint groups. One approved gallery image per work group is
   eligible. Independent photos of the same object can supply hard-negative
   leads after review, and derived variants count as queries rather than new
   gallery originals.
5. Hand off signed decisions and digest-pinned bytes privately. Create the
   approved manifest through the existing source-specific or administrator
   workflow only after explicit approval. The candidate JSON has its own
   schema, and the review CSV starts with blank rights, subject, digest and
   role fields. Expanded evaluation requires the exact approved manifest,
   family-disjoint development roles, and separate per-stratum execution.
   [Importer and approval policy](../../docs/datasets.md)

The CSV is a review record, with no automatic promotion or copying into
benchmark inputs. The 10,000 approved external originals and untouched final
evaluation remain separate P0-C requirements.
