# Dataset review and import

Use a locally staged set whose individual items are authorized for this
index. Examples of sources for manual review include Smithsonian Open Access
and the Art Institute of Chicago. Collection-wide eligibility does not establish
item eligibility. Review each item's rights statement and visual contents.
Use CC0 or public-domain material with no people or biometric data. Keep a
review log outside the image directory when appropriate.

## Dataset assurance tiers (maintainer decision, 2026-12-14)

This decision authorizes a bounded **offline research-development** path for real-world non-person images. It supersedes earlier development-only requirements for individual human sign-off; historical evidence and the human-approved paths remain unchanged.

| Tier | Allowed use | Admission |
| --- | --- | --- |
| Research development | Private offline exploratory comparison and tuning | Documented CC0, public-domain, CC BY or CC BY-SA media rights, exact rendition digests and reliable non-person eligibility, including authoritative curated collection manifests. Automated admission is permitted for a documented eligible collection. |
| Independent final validation | P0-C acceptance and confirmatory quality claims | Individual human review of rights, depiction, exact bytes and independent work families; untouched frozen cohort. |
| Production | Authorized collection ingestion and operation | Existing individual human approval, importer, authorization, privacy, parser and release requirements. |

Research eligibility is not human approval. Maintain a distinct research-only schema, status and storage root; never set human-review flags, fabricate review references, or send these records to an approved importer. No automatic promotion to final validation or production. Development results are exploratory and do not count toward the 10,000 human-approved P0-C gate. Historical NGA approvals remain valid.

**Research admission — collection-first (maintainer direction).** Prefer official, curated non-person research datasets or institutional collections with documented media rights and scope, versioned manifests, and authorized bulk downloads/exports. Admit all eligible images in the selected collection automatically after bounded file validation, exact digest checks and duplicate accounting. Where an authoritative manifest and documented curation establish eligibility of the actual media and subject scope, do not require repetitive per-image agent contact sheets or separate manual decisions. Record the collection evidence, inclusion rules, version, exact item identifiers and known exceptions. Audit representative samples and investigate anomalies. Sampling alone, generic catalog labels, metadata-only licenses, or a broad mixed-content collection do not establish eligibility. For collections without reliable non-person or media-rights assurance, use appropriate private item-level checks or exclude uncertain items; never admit known ineligible content. No people, personal identifiers, sensitive material, biometric processing, arbitrary crawling, external reverse-image services or public uploads. Respect provider terms, rate limits and access denials. Keep existing isolated decoding and resource bounds. Final validation and production retain individual human approval.

For CC BY and CC BY-SA, verify the license applies to the exact media. The offline reader accepts explicit unported 2.0, 2.5, 3.0 and 4.0 licenses with canonical Creative Commons URLs. Preserve creator and any required attribution parties, title where supplied, source URL, license link, supplied copyright and license notices, disclaimers and prior changes. Record whether the staged image came from an unmodified publisher file or a changed source rendition. Retain source attribution and identify each controlled edit in the private frozen plan. For any separately authorized redistribution, include these notices and the changes and apply the recorded same CC BY-SA license to each shared adaptation. Keep the license attached to each asset or adaptation in a collection and avoid additional restrictions on recipients' licensed rights. The research stage and Git evidence exclude public image redistribution. Exclude media with missing evidence, incompatible terms or attribution that cannot be preserved under the privacy policy.

Record source and rendition identity, evidence URL, rights basis and credit, exact byte digest, dimensions, media type, category, screening method/outcome, review type, work family, copy relation and assigned role. Keep pending, excluded, research-eligible and human-approved states separate. Discard ineligible staged bytes under the private retention policy; keep raw images and private review artifacts outside Git. Freeze disjoint development calibration/evaluation families and exclude prior pilot overlap. A documented derivative is not an independent original. Preserve unresolved natural-copy labels as unresolved; use known transformations of eligible originals for controlled positives. Report actual counts and limitations, not inferred eligibility or fictitious approvals.

The [C2.4b offline research workflow](evidence/c2-4b/README.md#resume-and-replay) uses a separate admission schema, screening packets and a private frozen plan. The production importer and final-acceptance validator reject these research records. Use the C2.4 approved-cohort commands for cohorts with explicit human decisions.

## General-purpose research gallery composition (C2.4b correction)

The NASA-heavy 10,000-image run is valid historical **specialized stress evidence**, not an accepted general-purpose gallery. Preserve it and its raw results; do not count any NASA EPIC, satellite, astronomical or aerial observations toward the replacement main gallery. The main gallery must represent everyday non-person image-copy retrieval, not repeated views of a single subject or instrument. This section supersedes earlier flexible category targets for C2.4b. The machine-readable [general research profile](../datasets/general-research-profile-v1.json) is the single numeric contract; it does not change P0-C human-approved acceptance.

| Primary category | Examples of distinct subject groups | Target |
| --- | --- | ---: |
| `architecture-infrastructure` — Buildings and built infrastructure | building exteriors; unoccupied interiors; bridges tunnels; roads stations; utilities public works; non person monuments | 1,000 |
| `transport` — Vehicles and transport equipment | passenger road vehicles; commercial road vehicles; rail vehicles; watercraft; aircraft; cycles small vehicles | 1,000 |
| `animals` — Animals in photographs | mammals; birds; reptiles amphibians; fish; insects other arthropods; other invertebrates | 1,000 |
| `plants-fungi` — Plants and fungi in photographs | trees; shrubs; flowers herbaceous plants; grasses cereal plants; ferns mosses; fungi lichens | 1,000 |
| `food` — Food and beverages | fresh produce; prepared meals; bread pastries; grains legumes; dairy eggs; beverages; other food products | 1,000 |
| `electronics` — Electronics and electrical devices | computers peripherals; electronic components; measurement instruments; audio video; communication devices; power electrical equipment | 1,000 |
| `everyday-objects` — Household and ordinary portable objects | kitchenware; furniture decor; unworn clothing accessories; stationery; sports leisure equipment; hand tools household items | 1,000 |
| `landscapes` — Ground-level natural scenes | mountains rock formations; forests woodlands; rivers lakes; coasts; deserts drylands; grasslands wetlands; snow ice | 1,000 |
| `industrial-machinery` — Industrial and specialist machinery | manufacturing machines; construction equipment; agricultural machines; mining material handling; pumps motors mechanical equipment; energy process equipment | 1,000 |
| `non-person-art` — Non-person art and crafted works | paintings; prints drawings; ceramics glass; non person sculpture; textiles patterns; decorative arts | 1,000 |
| Total | | 10,000 |

**Hard composition gates:** 10,000 unique eligible originals, 800–1,200 in each of the ten primary categories (target 1,000), at least four defined subcategories per category with >=50 images each, no subcategory >35% of its category, at least five genuinely distinct curated collections from at least three independent providers, no collection >2,000 and no provider >5,000. Count >=8,500 ground-camera photographs excluding digitized/art-work reproductions. Selected source renditions must have a native short axis >=256 pixels without upscaling; preserve native dimensions and report resolution distribution. Mixed or unknown categories, aerial/satellite/astronomical imagery, generated data, historical NGA pilot and unresolved duplicates do not fill quotas. Keep stress corpora separate. Use fixed taxonomy IDs and only one primary category and subcategory per image; optional secondary tags never count twice.

Assign by dominant depicted subject, not publisher or file format: vehicle rather than station if the vehicle dominates; landscape rather than plant when the scene dominates; growing plants rather than food; harvested edible produce rather than botany when presented as food; agricultural machinery rather than agriculture; electronic instrument rather than mechanical industrial equipment; catalogued art/craft work rather than an everyday object. Map prior combined wildlife/botany and agriculture labels from actual subject evidence, never relabel whole collections to fill gaps. For mixed scenes use the dominant subject or leave unassigned. Treat a collection as its actual dataset/curated archive, and a provider as its actual publishing institution/platform, not invented subdivisions. Different search pages, crops, dates, versions or download batches do not create new collections. Avoid repeated captures of the same instance/scene or series; keep one representative per known near-copy or work family. Independent views with unclear relationships cannot become verified negatives.

Check the profile counts from the frozen actual-byte manifest before a full benchmark. Report category, subcategory, provider, collection and medium counts and any shortfalls. Use the research licenses and collection-first admission policy above. Prefer publisher renditions around 512–1024 pixels, subject to the native resolution and decoder bounds. If the profile fails, retain admissible originals and report the shortfall. The acquisition-first phase defers scoring until the full composition passes.

## Production import (unchanged)

Provide a UTF-8 JSON manifest alongside the images. Use a stable UUID per
source record and SHA-256 of the original bytes. This example shows the shape
only. Its URLs and digest are placeholders.

```json
{
  "version": 1,
  "entries": [
    {
      "source_id": "8ac31ac7-1b0b-463a-97e6-07ef331676cd",
      "label": "Reviewed botanical plate",
      "source_url": "https://example.org/catalog/123",
      "rights_url": "https://creativecommons.org/publicdomain/zero/1.0/",
      "license": "CC0",
      "review_reference": "collection-review-2026-01",
      "non_biometric_reviewed": true,
      "publication_claim": null,
      "sha256": "0000000000000000000000000000000000000000000000000000000000000000",
      "file": "images/123.jpg"
    }
  ]
}
```

From an administrator-controlled host, run
`cargo run --locked -p dokslifernia-server -- import /path/to/manifest.json`.
Set `DATABASE_URL` and run workers before importing more than one queue's
capacity. The importer opens only staged local files. It commits each job
separately and can resume after interruption. Identical submissions for a
source resolve to the original job, including terminal jobs. Source deletion
with `delete-source SOURCE_ID` removes jobs and observations, and deletes
assets with no remaining observations. Backups retain their own history.
Re-importing after deletion requires a new explicit import.

The collection record's publication field is a source claim. The observation
timestamp is the first successful observation commit for that source and hash.
Neither establishes the earliest publication anywhere.

## Refresh legacy perceptual classifications

Legacy assets with a missing or malformed `low_information` field remain
eligible for exact digest matches. To restore perceptual eligibility, upgrade
the worker and parser, then use the collection-maintenance database login
to run `dokslifernia-server refresh-perceptual /path/to/manifest.json`.
Use the original reviewed manifest and staged bytes. The command validates
source metadata and the staged digest and feeds the existing bounded worker
queue. A completed job with an unclassified asset is requeued with an
incremented generation and a `job.refresh_perceptual` audit event. Pending
or leased jobs and assets with an existing boolean classification are
skipped. Entries without a digest-keyed job follow normal submission rules.
Failed jobs still use the separate administrative redrive. A successful
reclassification preserves existing observation timestamps and their sources.
If the original files are unavailable, leave their records exact-only.

## Art Institute of Chicago adapter

Save individual artwork API responses and the corresponding images for
reviewed items in one staging directory. The adapter reads the single-object
endpoint's response format and requires `data.is_public_domain=true`
and a collection `data.image_id`. Name each staged JPEG or PNG with that
image UUID as its stem. The file name check is an association check. Curators
must obtain bytes from the authorized source and verify that they depict
the selected non-person subject.

Provide a review JSON array with `response`, `file`, `review_reference`
and `non_biometric_reviewed` for each item. Paths are relative to the review
file. Generate the manifest in the same directory and import it.

```sh
cargo run --locked -p dokslifernia-server --example aic_manifest -- /staging/review.json > /staging/manifest.json
target/debug/dokslifernia-server import /staging/manifest.json
```

The adapter has no network client. It does not independently authenticate the
metadata or replace individual review. See the source's open access policy
and API documentation for the rights and metadata semantics.

- [Art Institute of Chicago Open Access](https://www.artic.edu/open-access/open-access-images)
- [Art Institute of Chicago API](https://api.artic.edu/docs/)

## NGA external benchmark review

The external benchmark uses primary 400-pixel IIIF JPEG renditions from
the pinned National Gallery of Art Open Access catalog. The existing
three review logs describe the historical pilot. The 1,000 indexed
images and the pilot's negative samples remain available for regression
and tuning. A new production validation cohort needs its own human
review and previously unseen work families.

Use a local copy of `objects.csv` and `published_images.csv` from the
pinned revision. The candidate tool verifies both Git blob hashes against
the pinned tree. It lists at most one open-access primary rendition per
catalog object, excludes previously evaluated object IDs and orders
candidates reproducibly by the supplied seed. The CSV includes catalog
classification, parent, portfolio and series fields for review.

```sh
python3 scripts/nga-review.py /staging/nga-catalog p0-c-nga-2026 > /staging/nga-unreviewed.csv
```

The CSV contains metadata only. Before inclusion, a human reviewer must
check each item's open-access rights and the exact image rendition for
people and ambiguous subjects. Record a traceable review reference and
the SHA-256 of those exact approved bytes. Assign one stable
`work_group` per underlying work or source family, checking alternative
views, recurring series, related source records and duplicates across
the new and historical sets. Use a single image per group and exclude
uncertain rights, depictions or group assignments. A contact sheet can
support this review. Keep original image bytes outside Git. Retain the
human review log and commit compact metadata where permitted.
[Pinned NGA catalog](https://github.com/NationalGalleryOfArt/opendata/tree/e7baa332e7e5bef08922101828ca07416694c627/data) · [Open Access policy](https://www.nga.gov/open-access-images.html)

Record the sampling protocol and the intended mix of non-person objects,
textures, artwork, backgrounds and hard negatives. Use a consistent
`stratum` identifier per reviewed item and retain counts by role and
stratum. Assign roles before any threshold experiments. Group identifiers
and strata use letters, numbers, dots, underscores and hyphens.

| Role | Included in index | Included in queries |
| --- | --- | --- |
| `index` | Yes | No |
| `tuning-positive` | Yes | All positive transforms in tuning |
| `validation-positive` | Yes | All positive transforms in validation |
| `tuning-negative` | No | One original in tuning |
| `validation-negative` | No | One original in validation |

The approved review JSON uses top-level `version` (1), `catalog_commit`,
`seed`, `sampling` (the review sampling protocol) and `items`. Each item supplies `object` (numeric catalog ID as a
string), `image` (rendition UUID), `title`, `sha256`, `role`,
`work_group`, `stratum`, `license` (`Public Domain` or `CC0`),
`review_reference`, `rights_reviewed` and `non_person_approved`. Both
review flags require explicit human approval. Stage verifies the
source-object association and open-access primary designation in the
pinned catalog, fixes the rendition and rights URLs, and rejects repeated
object, rendition, digest or work-group IDs. It also rejects known pilot
objects, rendition IDs and digests assigned to final validation.
Curators are responsible for tracing related works that catalog keys
alone cannot identify.

```sh
python3 scripts/stage-nga.py /staging/nga-external --approved /staging/nga-approved.json \
  --catalog /staging/nga-catalog --local-only
```

Place approved bytes in `images/<rendition UUID>.jpg` before staging.
Omitting `--local-only` permits fixed-endpoint downloads of already
approved, digest-pinned renditions. Staging rejects redirects and pauses
at least one second between requests. If the source rate-limits access,
honor its retry window before resuming. The staging directory contains
the frozen `external.json`, an importer `manifest.json` and held-out
`negatives.json`. Staging a changed plan requires a fresh directory.
Keep frozen review and query manifest digests with the results.

## Multi-source real-world development expansion (C2.3b)

Follow [real-world dataset expansion and review plan](research/REAL_WORLD_DATASET_PLAN.md) for the proposed source mix, candidate batches, review workflow and separate preparation/evaluation status. Candidate records, contact-sheet review and metadata discovery are not approvals. Preserve the existing human-reviewed CC0/public-domain non-person policy and approved importer contract. No new approved assets or revised acceptance gates are established by the planning document.

The [C2.3b candidate collection](../datasets/c2-3b/README.md) contains 393
metadata records from Commons, USDA ARS, Smithsonian and USGS. Its offline
review packet generator prepares item links and a pending decision sheet
for batches of up to 100 records. New-gallery evaluation awaits exact
rendition approval and cohort freezing.

For C2.3c, issue successive private batches, record exact reviewed
renditions and freeze an approved development cohort through the
[resumable review workflow](../datasets/c2-3b/README.md#resumable-private-review-c23c).
The cohort output uses a separate research schema and records the
human review references and exact-rendition checks.
