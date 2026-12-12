# Dataset review and import

Use a locally staged set whose individual items are authorized for this
index. Examples of sources for manual review include Smithsonian Open Access
and the Art Institute of Chicago. Collection-wide eligibility does not establish
item eligibility. Review each item's rights statement and visual contents.
Use CC0 or public-domain material with no people or biometric data. Keep a
review log outside the image directory when appropriate.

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
