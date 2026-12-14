# C2.4b exploratory comparison protocol

Compare SHA-256/pHash at distance 5 and Spatial Luma on newly screened
real-world renditions. The primary question is whether Luma improves raw
Recall@10 for severe downsampling plus compression and geometric edits,
and how often each method’s first candidate is wrong. Also measure ordinary
edits and all original controls. RGB, DCT and Haar reuse the same native
ranker and matched queries when feasible. Their historical fixed points
serve as diagnostics. Keep Luma raw-only for this experiment.

- Unit of selection and reporting is the independent work family. Keep one
  representative per recognized series, no historical NGA overlap, and no
  generated image input. Hold out negative originals and check that all
  calibration and evaluation families are disjoint. Real same-image variant
  pairs need documented rights and relationships.
- Before scoring, rank each source and stratum cell by SHA-256 of
  `c2-4b-source-stratum-v1:` plus the stable item ID. Cells with fewer than
  four eligible families contribute gallery-only items. For larger cells,
  reserve `max(1, floor(n/12))` positives and the same number of independent
  negatives for calibration. Set aside `max(1, floor(n/3))` evaluation
  negatives, then designate up to that many additional remaining gallery
  items as evaluation positives, leaving the rest gallery-only. Consume the
  sorted list in that order. Analyze both panels against the identical
  digest-ordered gallery. Full-scale cohorts may use a separately frozen role
  allocation to meet evaluation-panel targets.
- Match positives and negatives by source and stratum, then apply the same
  24 C2.4 cells and transformation parameters to both panels. Count each
  repeated edit only in its own cell. Let equal scores follow the existing
  deterministic digest order for raw metrics. Report incorrect rank-one
  results, ties, and acceptance behavior separately. A rank-only negative
  return indicates that the ranker offered a candidate and has no cutoff
  interpretation.
- Report Recall@1, Recall@10, Recall@100 and raw per-cell denominators.
  At fixed acceptance points report negative queries with any accepted
  candidate, first assignment errors, tie abstentions and coverage. For
  each descriptor report index counts and eligibility, phase latency
  p50/p95, CPU, wall time, and process peak RSS. The curated sample is
  exploratory and does not establish population error bounds.
- Keep exact bytes in private staging, use one decoder per run under the
  existing 10 MiB, 4,096-axis, 6 MP and 128 MiB allocation limits, and
  reuse the 400-pixel working rendition only for controlled edits. Maintain
  the 8 GiB cgroup limit. Record actual acquisition and scoring shortfalls.

The [historical C2.4 protocol](../c2-4/protocol.md) defines the render cells.
The [dataset policy](../../datasets.md) governs research admission.
