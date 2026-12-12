---
name: provenance-integrity-review
description: "Review SHA-256, perceptual matching, EXIF, offline C2PA evidence, source observations, privacy and truthful report semantics."
---

# Provenance Integrity Review

Read docs/threat-model.md, docs/datasets.md, docs/benchmarks.md and PLAN.md. Inspect crates/core/src/lib.rs, provenance.rs, protocol.rs, crates/server/src/search.rs, collection.rs, web.rs and report templates as relevant.
- Distinguish exact byte identity from perceptual similarity. Check orientation normalization, fingerprint versions, low-information guard, distance cutoff, ranking and source grouping. Never treat near matches as identity or factual authenticity.
- Verify C2PA statuses separately: absent, indeterminate, invalid, valid and trusted under local policy. Review signature, content binding, configured anchors, bounded diagnostic codes, offline SDK configuration and verification time. Do not infer live revocation or truth of assertions. Check pinned SDK semantics rather than assuming a newer specification is implemented.
- Check allowlisted metadata, observation versus claimed publication time, source authorization, digest verification, deduplication, deletion of unshared assets and report escaping/export. No biometric indexing, arbitrary crawling or permanent query retention. Do not introduce raw manifest URLs, query data or secrets into logs.
- Use generated fixtures for missing/valid/untrusted/trusted/tampered/remote-only claims, rotation, low-information and exact/near search. Cross-check HTML and JSON semantics; evaluate accuracy with benchmark-integrity.

Report evidence type, intended guarantee, verified path, positive and negative cases, caveats and any claim that exceeds available evidence. A valid credential or a matching hash does not establish factual authenticity.
