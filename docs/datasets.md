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
