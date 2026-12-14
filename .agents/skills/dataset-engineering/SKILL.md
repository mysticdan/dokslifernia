---
name: dataset-engineering
description: "Prepare or review authorized non-person corpus candidates, rights, human approvals, manifests and family-disjoint splits."
---

# Dataset Engineering

Read docs/datasets.md, docs/research/REAL_WORLD_DATASET_PLAN.md and current review README. Reuse scripts/dataset-review.py and staging/import contracts.

1. Define purpose, permitted sources, strata, media types, reproducible selection, budget and gaps. Separate photographs, digitized works, documented copies, controlled edits and synthetic controls. Prefer diversity to counts.
2. Verify record/rendition identity, item-specific CC0/public-domain rights evidence and snapshot version/digest. Metadata rights are not media rights. No bulk unreviewed acquisition or provider restriction bypass.
3. MUST keep candidates separate from approved inputs. Require actual human approval of rights, non-person depiction and exact rendition digest. Unclear rights/depictions/relations stay pending or excluded. Never invent approvals, flags, labels or rights. No people, personal identifiers or sensitive material. Use private review packets; no raw images, sensitive metadata or secrets in Git.
4. Independent photos of one subject are not image copies. Require curator-confirmed families and roles before scoring; unresolved relations stay unassigned. Separate historical/final cohorts. Derivatives and repeated transforms are not independent originals. Do not infer ground truth from retrieval scores.
5. Reconcile discovered, excluded, pending, staged, reviewed, approved, rejected, indexed and evaluated counts by source/stratum/role. Verify schema/digest association and candidate rejection by approved importer. Report concentration, gaps and approval blockers.

REPORT manifest/review artifacts, counts, rights/sampling limits and next curator action. Preparation and expanded evaluation have separate statuses. Use benchmark-integrity for measurement; provenance-integrity-review for report semantics. No unapproved access/publication.
