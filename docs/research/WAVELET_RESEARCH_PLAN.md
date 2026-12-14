# C2.3b — Wavelet descriptor research and implementation

Reviewed baseline: `b68af24ac725a98e2a24b2a837fbd0a4c35a85f5`. Plan date: 2026-12-14 (UTC+07:00).
Status: planned offline experimental work, not measured results or production approval.

[C2.3b execution record](../evidence/c2-3b/README.md)

## Research basis

C2.3 measured standalone continuous DCT and spatial RGB on the reviewed NGA vessel development gallery. Their extreme validation Recall@10 was 80/100 and 99/100, versus 40/100 for SHA-256/pHash. Matched negative hits were 1/96, 3/96 and 0/96 respectively. Neither candidate passed both development screens. Crop, overlay, screenshot and rotation remained weak. See [C2.3 evidence](CANDIDATE_EXPERIMENTS.md) and [C2.2c evidence](EVALUATION_INTEGRITY_REVIEW.md). Wavelet was deferred to isolate amplitude and color effects, not rejected by experiment.

| Reference | Research relevance | Limit |
| --- | --- | --- |
| [Jacobs, Finkelstein and Salesin, Fast Multiresolution Image Querying, SIGGRAPH 1995](https://pixl.cs.princeton.edu/pubs/Jacobs_1995_FMI/index.php) and [authors' project](https://grail.cs.washington.edu/projects/query/) | Haar multiresolution signatures for approximate, scanned and sketch queries; establishes a compact classical retrieval precedent. | Their task, metric, corpus and historical throughput are not Dokslifernia copy-attribution evidence. |
| [Ahmad Fauzi and Lewis, Query by low-quality image, Image and Vision Computing, 2009](https://www.sciencedirect.com/science/article/pii/S0262885608001674) | Pyramidal wavelets with binary matching for low-quality retrieval. | Abstract-level review; do not claim reproduced paper results or transfer their accuracy. |
| [PyWavelets stationary transform documentation](https://pywavelets.readthedocs.io/en/stable/ref/swt-stationary-wavelet-transform.html) | Undecimated transforms retain coefficients instead of downsampling, motivating study of shift sensitivity versus storage and work. | Translation behavior depends on boundary handling and representation; not proof of rotation/crop invariance or production fitness. |
| [C2.3 candidate results](CANDIDATE_EXPERIMENTS.md) | DCT and spatial RGB retain useful coarse signal in the pilot. | Changes in color, frequency support, distance and normalization confound attribution. |

Haar is the first bounded implementation because its basis is simple, separable and needs no learned weights or external framework. Decimated wavelets retain information by scale and position; they are shift-sensitive. Daubechies, stationary/undecimated transforms and other wavelet families remain follow-on candidates if measurements justify them. No claim of algorithmic novelty.

## Workstream A: implementation contract

Implement and execute at least one native Rust Haar-based descriptor in the offline benchmark example, with no production entry point or new mandatory dependency. Document the chosen transform convention, coefficient selection, normalization, quantization, eligibility, distance semantics and version. Use the existing bounded, digest-pinned, orientation-aware fixture path. Prefer a small fixed representation with auditable arithmetic and report actual payload, index allocation and CPU cost. Keep the existing exact identity path separate; do not claim that visual scores identify a source uniquely. A numerical reference on tiny arrays, constant/structured inputs, coefficient layout, arithmetic bounds, deterministic ordering and invalid-input behavior must be covered by focused tests. Document boundary/phase sensitivity and reconstruction limitations. No generative restoration as evidence.

Use frozen existing approved development data for the first complete run even if the parallel dataset expansion is blocked. Compare SHA-256/pHash, C2.3 DCT and RGB on the same input identities, cohort and scope; preserve all historical results. Where the prior methods are not rerun, label them historical and do not imply equal latency scope. Keep RDCD blocked until checkpoint rights are established.

## Broad evaluation and decision

Evaluate all existing historical transformation classes: exact, resize, JPEG, resize+JPEG, crop, rotation, overlay, screenshot and extreme degradation. Include the C2.2c paired full/tiny lossless and JPEG cells, ordinary held-out negatives, shared-template, flat and ambiguity controls. Use the existing authorized local fixture protocol. Report gaps rather than silently skipping classes. A separate C2.3c extends coverage to additional ordinary real-world edits (illumination, color, blur, geometric changes, aspect ratio and occlusion) and comparable negative conditions; do not claim these are already covered. Retain transformed positive and negative denominators and record failures.

Freeze method/version and evaluation protocol before scoring. Separate tuning from development validation and the untouched final cohort. Use comparable operating-point reporting, with the original production point retained as a control. Report per-transform and per-stratum Recall@1/10/100, query-level false hits, wrong first assignments, ties, ambiguity, abstention and precision conditional on query mix. Report uncertainty and group dependence. No threshold changes to production. The existing >=80% extreme research objective and <=1% observed negative screen are not release claims; all other research targets and P0-C gates remain intact. A measured negative result can pass the experiment, not the quality gate.

Use CPU-first sequential execution, 8 GiB resource envelope and record actual CPU quota, build profile, dependencies, timing boundaries, memory scopes, disk and index costs. Avoid new services or ANN until evidence warrants them. Keep experimental tests runnable without external image downloads where possible; include them in relevant verification rather than assuming workspace tests run examples. Record hashes of source revision, binary, inputs, configuration and raw rows; verify the published bundle and report reproducible commands. Keep data, credentials, descriptors and build outputs outside Git unless compact permitted numeric evidence.

## Handoff and acceptance

- A PASS requires real wavelet implementation, execution across the complete historical benchmark and paired quality controls, focused tests, raw numerical evidence and a retain/reject/defer recommendation. No literature-only completion.
- Report quality screen independently from research execution. No fabricated results, hidden failed rows or unapproved runtime changes.
- Workstream B is [real-world dataset expansion](REAL_WORLD_DATASET_PLAN.md); run it independently in the same iteration. No need to wait for new approvals to execute A.
- Read AGENTS.md, PLAN.md, datasets.md, the C2.3 evidence and benchmark code. Apply benchmark-integrity, evidence-driven-review, complexity-reduction and provenance-integrity-review; root-cause-investigation when needed and release-verification at handoff.
- Publish scoped commits to the designated development branch and verify remote SHA. No main merge, release, deployment or gate waiver.
