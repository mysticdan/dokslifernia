---
name: dataset-engineering
description: "Prepare or review authorized non-person corpus candidates, rights evidence, human decisions, source-family labels, manifests and evaluation splits. Not for automatic approval or arbitrary image collection."
---

# Dataset engineering

Read docs/datasets.md, docs/research/REAL_WORLD_DATASET_PLAN.md and the current dataset review README. Reuse scripts/dataset-review.py and existing staging/import contracts where applicable. Scope and human decisions govern access; this skill grants none.

1. Identify corpus purpose, eligible sources, target strata, media types, selection procedure, data budget and missing coverage. Distinguish actual photographs, digitized works, documented same-image variants, controlled edits and synthetic fixtures. Prefer diversity over raw candidate count.
2. Within authorized catalog scope, verify source/record/rendition identity, item-specific CC0 or public-domain rights evidence, snapshot version/digest and reproducible selection. A catalog or metadata license does not establish media rights. Reject unclear eligibility; no unreviewed bulk image acquisition or provider restriction bypass.
3. Keep candidate and approved data strictly separate. Only an actual human reviewer may approve the exact rights-eligible non-person rendition and its digest. Uncertain depictions, people, personal identifiers and sensitive material are excluded or pending. Do not fabricate flags, approvals, labels or rights. Use existing private review packets; no raw images, sensitive metadata or secrets in Git.
4. Distinguish independent captures of the same subject from copies of the same image. Record uncertain relationships as unresolved; require curator-confirmed source families and role assignments before evaluation. Keep historical and final cohorts disjoint; never count derivatives or repeated transforms as independent originals. Do not resolve disputed labels from candidate retrieval scores.
5. Reconcile discovered, excluded at discovery, pending, staged, human-reviewed, approved, rejected, indexed and evaluated counts by source, stratum and role. Validate manifest schema and digest association; ensure the candidate schema cannot be imported as approved data. Report missing approvals, availability and source concentration rather than lowering policy or gates.

Deliver the permitted manifest/review artifact paths, counts, sampling and rights limitations, review blockers and next concrete curator action. Preparation and actual expanded evaluation have separate statuses. For experiments use benchmark-integrity; for report semantics use provenance-integrity-review. Do not initiate network access or publication beyond the task authorization.
