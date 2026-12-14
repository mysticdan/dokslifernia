# C2.4 frozen development protocol

The reviewed baseline is 935f81e826bbdb05001e824ef3f5a9f31fbeabe0.
Freeze this protocol and the rendered manifest before collecting scores.
Historical validation is a reused development split. The independent
final holdout is excluded. Score the approved 1,000-entry NGA pilot
and the 14-entry generated stress gallery separately. The approved
multi-source run requires signed review decisions and a separately
frozen cohort. Development positives enter the gallery, negatives stay
outside, and approved natural variants query their indexed anchor.

## Hypotheses and evaluation rules

- Chroma helps explain RGB's severe degradation and mirror advantage
  but contributes to its failures under color and tone edits. Compare
  RGB and uncentered luma using 32×32 triangle preprocessing, the same
  eligibility gate and the same 4×4 block sum geometry. RGB sums R/G/B
  separately, luma sums the quantized image-crate luma at each pixel.
- Full Haar AC on a pooled 8×8 grid represents the same metric as
  centered unit-norm grid samples before quantization. Verify squared
  distances to 1e-12 and check the rounding bound for both quantized
  embeddings. Equal scores and ranks are not required after rounding.
  The 6×6 DCT discards higher frequencies before unit normalization.
  Haar weighting is deferred because full Haar already isolates the
  orthonormal rotation and the prior runs supply no target band.
- A pHash/RGB union might preserve ordinary photometric results and
  recover severe degradation. Compare both single methods before
  examining either hybrid policy. Use the two raw top-100 lists.
  Deduplicate in rank-interleaved order (pHash first), with exact SHA
  first. Cap the union at 100. Standalone acceptance keeps up to 50
  entries at the fixed distances below. Preserve digest order within
  each standalone rank.
- Hybrid union accepts the intersection of the union candidates and
  the two passing cutoff lists. For the source assignment diagnostic,
  abstain on tied best or conflicting branch assignments. Hybrid
  corroboration keeps passing pHash candidates and admits RGB-only
  candidates only when RGB is uniquely first within its cutoff and
  the same record appears in pHash's raw top ten. If a passing pHash
  best disagrees, the source assignment abstains. Exact SHA alone
  overrides either visual policy. Time candidate interleaving and
  verification separately from the two actual branch scans, in one
  persistent locked Rust helper. Neither policy uses transform labels
  or ground truth. Preserve ranks and decisions for readback.
- ORB and SIFT revisit strong historical geometric retrieval using
  the archived preprocessing, 96-feature cap and ratio test. SSCD
  uses the licensed, digest-bound C2.2 checkpoint and CPU settings.
  Use the full historical gallery and a bounded subset of historical
  validation (20 positive and 20 negative families ordered by SHA-256
  of UTF-8 work ID, within each side). Use the same families for every
  selected edit (crop, rotation, rotate-15, mirror, screenshot, squeeze,
  rotate-mask-jpeg) and the separate generated shared-template and
  collision controls for those edits. Compare ORB at 6 and 16, SIFT at
  6 and 16, SSCD at 0.75 and 0.80. The small cells are diagnostic only.

Use the original pHash distance 5 (with byte priority), DCT 3,937,567,
RGB 3,059,113 and Haar 5,546,246 cutoffs. For luma alone, take one less
than the closest raw top distance over all frozen NGA tiny-JPEG tuning
negatives, following the earlier calibration rule. If no eligible
negative exists, record the blocker. Report raw, cutoff, and unique
first assignment outcomes separately. A hybrid candidate is retained
only with at least five additional accepted target hits at ten over
both pHash and the relevant single comparator in a target cell,
no extra negative hits or wrong first assignments relative to pHash
in any cell, preserved pHash ordinary recall and no newly assigned
erasure ambiguity. Report raw gains even if acceptance fails.

## Observations and execution limits

Use exact/unmodified, resize, JPEG 65, resize+JPEG, crop, rotation 90°,
bottom overlay, screenshot and extreme resize (longest axis 32)
plus JPEG 20 from the historical edit recipes. Include full JPEG 20,
full PNG and tiny PNG controls and every C2.3c edit unchanged. Render
the same edits for negatives and generated controls. Reconcile
previously rendered byte digests for overlapping cells with the
archived plans. Keep byte identity separate from decoded raster
collisions. Same-raster ambiguity is counted within an edit group
across families, including on generated erased observations.

For approved expansion only, preserve exact originals and render
controlled edits from an EXIF-oriented RGB8 working rendition
bounded to 400 pixels on its longest axis, reducing only larger
inputs with triangle filtering. Record this distinct preprocessing
and never pool it with historical cells. Score with a shared gallery
and break out source, stratum, source×stratum, cohort, and edit. Use
one original per work family and keep natural variants separate.

CPU only, one in-flight query, locked release Rust, up to two build
jobs under 8 GiB. Use the established four warm repeats per
cohort/stratum/edit/side. Report raw and accepted Recall@1/10/100,
query-level false matches, precision, wrong first assignments,
ambiguity, abstention and coverage. Report paired wins/losses within
cells and conditional Wilson recall intervals and exact one-sided
negative bounds for NGA. Repeated edits and variants share work
families and are not pooled as independent samples. Record timing
boundaries, CPU, RSS, descriptor/index size and operational errors.
A failed query invalidates a completed comparison. Stop after one
complete run per comparison and a reproducible recount or a concrete
blocker. P0-C acceptance remains a separate gate.
