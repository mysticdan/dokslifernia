---
name: dataset-engineering
description: "Prepare authorized non-person corpora, research eligibility, human approvals, rights, manifests and disjoint families."
---

# Dataset Engineering

Read docs/datasets.md, docs/research/REAL_WORLD_DATASET_PLAN.md and current review README. Reuse scripts/dataset-review.py and staging/import contracts.

1. Define purpose, permitted sources, strata, media types, reproducible selection, budget and gaps. Separate photographs, digitized works, documented copies, controlled edits and synthetic controls. For general-purpose C2.4b enforce datasets/general-research-profile-v1.json and docs/datasets.md composition gates before full scoring. Assign exactly one genuine primary category/subcategory; enforce source/collection caps and keep NASA/remote-sensing stress assets separate. Do not fabricate categories or fill shortages with a single archive.
2. Apply docs/datasets.md assurance tiers. Verify media rights, record and rendition identity, and the exact digest. For research-only CC BY and CC BY-SA, capture the version, required credit, source, notices and changes. Carry license obligations into any authorized distribution of adaptations. Use bounded official sources. Respect provider restrictions.
3. Research-only: prefer authoritative curated non-person collections with documented media rights and item manifests. Admit all eligible bytes after bounded validation and deduplication; no individual agent contact sheet or human approval when collection evidence establishes eligibility. Audit samples and exceptions; mixed/uncertain sources need reliable item checks or exclusion. Exclude people, personal identifiers and sensitive content. Final/production: actual individual human decisions remain required. Keep tiers separate; no invented review flags or automatic promotion. No raw images, sensitive metadata or secrets in Git.
4. Independent photos of one subject are not copies. Record defensible families and roles; require human confirmation for final/production. Unresolved relations stay unassigned. Separate calibration and evaluation; keep final holdout untouched. Derivatives and repeated edits are not independent originals. Do not infer ground truth from scores.
5. Reconcile discovered, staged, screened, research-eligible, excluded, human-approved, indexed and evaluated counts by source/stratum/role. Verify digests and research-schema rejection by approved importer/final gate. Report coverage, screening limitations and blockers.

REPORT manifest/review artifacts, actual composition gate results, counts, rights/sampling limits and remaining blockers. For a curated eligible collection no redundant individual approval step. Preparation and expanded evaluation have separate statuses. Use benchmark-integrity for measurement; provenance-integrity-review for report semantics. No unapproved access/publication.
