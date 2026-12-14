# C2.3c frozen development protocol

Base revision `68b5b0348330fca43552cc50c77a9886446b5e4e`. This is a
fixed comparison on previously used development sources. The independent
final holdout is outside the experiment.

## Question and decision rule

Test whether the existing global descriptors retain correct copies after
ordinary edits at their existing operating points. Contrast and luma
descriptors may tolerate photometric edits better than absolute RGB pooling.
Spatial displacement may hurt raw ranking even where photometric edits
mainly move matches outside cutoff. Cross-method differences still confound
pooling, color and coefficient selection.

The four candidates are the C2.3b Rust SHA-256/pHash, DCT, spatial RGB and
Haar implementations. Retain fixed cutoffs 5, 3,937,567, 3,059,113 and
5,546,246 respectively, with the historical exact priority for pHash
only. No retraining, alternate cutoff selection, or family selection.
The descriptive development screen requires at least 90/100 Recall@10
and at most 1% observed negative query hits in every new validation cell.
With 96 negatives any hit exceeds that screen. Report its failures even
when candidate retrieval is good. The screen informs follow-up only.

## Cohorts and controls

Reuse the C2.3b frozen plan and its sorted galleries without adding works:
1,000 reviewed NGA vessels and a separate 14-entry generated gallery.
Use all 100 indexed positive and 95 off-gallery negative tuning groups
and 100 positive and 96 negative validation groups. The split names are
historical. Each edit runs on the same originals on both sides. Generated
control sources are the 12 flat, 12 shared-template and two single-pixel
collision controls from C2.3b. Both collision originals are indexed and
the center mask deliberately destroys their distinguishing information.
Report that only within the generated stress cohort. Compare the new
cells with the archived historical and quality-matched scores on the same
gallery, without re-running unchanged queries or pooling denominators.

Decode JPEG/PNG to EXIF-oriented RGB8. Coordinates are zero-based, x
increases right and y down. Dimensions remain unchanged except for
squeeze. Preserve the original field of view for rotation by using the
same output canvas. Encode edits as RGB PNG except the two compounds.
Apply channels independently unless the operation implies otherwise.

| Cell | Fixed definition |
| --- | --- |
| brightness | Add 32 to each channel and clamp to [0,255]. |
| contrast | Scale signed difference from 128 by 3/5 with nearest integer rounding, add 128. |
| color-cast | Add [24,-12,-24] and clamp to [0,255]. |
| grayscale | Replicate image crate RGB8 luma in all channels. |
| blur | image crate Gaussian blur sigma 2 pixels. |
| noise | Per-channel discrete uniform additive noise in [-20,20], clamped; SplitMix64 starting with 271828 XOR first eight SHA-256 bytes interpreted big-endian, rejection mapping modulo 41. |
| rotate-15 | Clockwise 15 degrees around pixel center, inverse bilinear sampling, each off-canvas tap RGB 128, nearest channel rounding. |
| mirror | Horizontal reflection. |
| squeeze | Triangle resize to max(1, floor(3w/4)) by original height. |
| occlude | Replace centered floor(w/3) by floor(h/2) rectangle (floor top-left) with RGB [32,32,32]. |
| tone-blur-jpeg | Brightness +32, then Gaussian blur sigma 2, then JPEG quality 60. |
| rotate-mask-jpeg | Rotate clockwise 15 degrees, then center occlusion, then JPEG quality 60. |

Calibration comes from the archived C2.3b development run. Freeze rendered
bytes, decoded raster digests and query labels before running any method.
Record same-cell identical raster digests as constructed/observed ambiguity,
independent of score ties. Keep source ground truth for recall and count
assignments of ambiguous observations separately.

## Endpoints and stopping rule

Keep raw top 100 eligible ranks and fixed-point results capped at 50.
Report requested groups, hit counts at 1/10/100, correct and incorrect first
returns, negative queries with any result, first-return precision, no
result and tied-first abstention. Also report the existing unique-first
diagnostic, which abstains on tied leading scores, with no ground-truth
input. Summarize each transform by cohort and stratum. Conditional 95%
Wilson recall intervals and exact one-sided 95% bounds for negative hits
are illustrative under independent within-cell sampling. Compare fixed
Recall@10 with pHash as matched wins/losses on the same source IDs.
Edits reuse source groups, the narrow sample is curated, and no aggregate
population, multiple-comparison, or cross-stratum claim follows. Smaller
generated cells are illustrative counts.

Use a locked optimized Rust example, sequential one-concurrency scoring
with up to four deterministic warm repeats per cohort/stratum/cell/side,
no cache drop, CPUs only, two build jobs and an 8 GiB environment budget.
Record extraction (decode through descriptor), retrieval (scan and sort),
local file/digest/IPC wall time, process CPU/RSS, cgroup measurements,
rendered and original bytes, gallery allocation and evidence size.
Per-query errors stay in raw evidence and invalidate completed comparison;
input, build and gallery failures are reported as operational failures.
One completed run per method is sufficient. Stop after evidence readback
and scoped verification, or document a concrete blocker.
