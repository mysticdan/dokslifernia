---
name: provenance-integrity-review
description: "Verify exact/perceptual identity, EXIF, offline C2PA, observations, privacy and truthful report semantics."
---

# Provenance Integrity Review

Read relevant threat-model, datasets, benchmarks and PLAN.md. Inspect relevant core provenance/protocol and server search/collection/web/report paths.

- Separate byte identity from perceptual similarity. Verify orientation, fingerprint version, low-information guard, cutoff, ranking and source groups. Near matches do not establish identity/authenticity.
- Distinguish absent, indeterminate, invalid, valid and locally trusted C2PA. Verify signature/content binding, anchors, bounded diagnostics, offline configuration, time and pinned SDK semantics. No inferred live revocation or truth.
- Check allowlisted metadata, observation vs claimed publication time, source authorization, digest/dedup, unshared asset deletion and escaped report/export. No biometric indexing, arbitrary crawling, permanent query retention, raw manifest URLs, query data or secrets in logs.
- Use existing local generated status, rotation, low-information and exact/near fixtures. Cross-check HTML/JSON; use benchmark-integrity for accuracy.

REPORT evidence type, intended guarantee, verified path, positive/negative checks, caveats and unsupported claims. Valid credentials or matching hashes do not prove factual authenticity.
