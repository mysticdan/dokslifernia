# Dokslifernia — P0-C2: robust image copy retrieval research

**Date:** 2026-12-13
**Reviewed baseline:** `fcbaa5a956e9d6f4db11a6158c40933488547765`
**Status:** classical, learned and quality-matched baselines plus C2.3 and C2.3b candidate measurements on development data.

## 1. Purpose and boundaries

Retrieve copies of approved non-person images within a reviewed collection, even after ordinary image editing or partial loss of visual information. Distinguish copy detection from semantic similarity: a different image of the same subject is not automatically a copy. Preserve exact file identity, observation history and provenance semantics. A match is not proof of authenticity, authorship or earliest publication. Abstain when evidence is insufficient.

P0-C benchmark tooling is accepted for progression, but external acceptance remains BLOCKED: 1,000 of 10,000 indexed reviewed assets and no new independent final holdout (62,721 metadata candidates are not approvals). P0-B is deferred, not waived. All existing deployment/security gates remain mandatory. Do not index people, biometric data, personal photographs or arbitrary web content. Experiments use tier-eligible authorized non-person assets and generated fixtures only, with research-only results separate from human-approved final acceptance; no remote search, face identification, public upload service or production query retention.

Read [benchmark evidence](benchmarks.md#optimized-nga-pilot-replay-2026-12-13), [dataset policy](datasets.md), [release evidence](RELEASE_VERIFICATION.md) and [production roadmap](PRODUCTION_READINESS_PLAN.md).

## 2. Measured starting point

The historical NGA vessels validation replay at implementation SHA `5ab23bca87ac18c3ca74348ee9b2761f90a98c19` reported 100 positive work IDs per transform, 96 negative groups and a 1,000-asset index. These are historical, limited-domain results from repository documentation; the planning pass did not replay raw artifacts.

| Query class | Historical Recall@10 | Proposed research objective |
| --- | ---: | ---: |
| Exact bytes | 100% | 100% |
| Resize | 100% | >=99% |
| JPEG | 100% | >=99% |
| Resize + JPEG | 100% | >=99% |
| Center crop (10% each side) | 0% | >=90% |
| 90-degree rotation | 0% | >=95% |
| Simulated screenshot | 0% | >=90% |
| Bottom overlay (15%) | 28% | >=90% |
| Extreme resize + compression | 40% | >=80% |

These objectives are experimental hypotheses for the documented transform definitions, not release claims. The pilot reported 0/96 negative matches (one-sided 95% upper bound 3.07% under independent sampling), search p95 1.62 ms and HTTP p95 15.27 ms over 20 requests. Do not compare that 1,000-image baseline directly with different corpus sizes or hardware.

## 3. Research sequence

One task per stage. Stop after the selected stage; do not implement all candidates in one run. Reuse the current external benchmark, keep experimental code and dependencies out of production binaries, and preserve all current acceptance checks.

| Task | Scope | Deliverable |
| --- | --- | --- |
| C2.1 | Classical copy detection on approved fixtures | Reproducible comparison of SHA-256/pHash, PDQ, ORB and SIFT |
| C2.2 | Learned copy descriptors | CPU-only SSCD and RDCD comparison where implementation/weights are authorized. [C2.2 evidence](evidence/c2-2/README.md) |
| C2.2b | Extreme degradation research review | [Completed evidence audit, candidate assessment and proposed follow-on](research/EXTREME_DEGRADATION_REVIEW.md) |
| C2.2c | Evaluation integrity | [Completed quality-matched baseline, coverage and ambiguity audit](research/EVALUATION_INTEGRITY_REVIEW.md) |
| C2.3 | Independent candidate experiments | [Completed continuous DCT and spatial RGB comparison](research/CANDIDATE_EXPERIMENTS.md) |
| C2.3b | Wavelet implementation and real-world dataset expansion (parallel workstreams) | [Executed wavelet experiment](evidence/c2-3b/README.md) and [multi-source review queue](../datasets/c2-3b/README.md). Expanded evaluation awaits human approvals. |
| C2.3c | Extended transformation evaluation | [Executed 12 matched transformation cells and added resumable dataset review](evidence/c2-3c/README.md). Broader real-world evaluation awaits approved renditions. |
| C2.4 | Development ablation and candidate selection complete. Expanded real-world evaluation blocked on human approvals. | Retain the existing SHA-256/pHash reference. Prioritize luma for severe-edit comparison and ORB for bounded geometric verification research. Reject both tested pHash/RGB policies. [Evidence](evidence/c2-4/README.md) |
| C2.4b | NASA-heavy stress benchmark complete; general-purpose composition FAIL, replacement gallery required. | [Historical stress evidence](evidence/c2-4b-bulk/README.md); acquire and score 10,000 eligible originals meeting the [general-purpose profile](../datasets/general-research-profile-v1.json). Do not proceed to C2.5 before the corrected corpus gate. |
| C2.5 | Architecture and performance decision, then independent final evaluation | Separate design and scaling checks before untouched cohort evaluation; proposed integration ADR; no automatic runtime replacement |

C2.1 classical measurements and C2.2 SSCD measurements are complete on development data. RDCD remains **BLOCKED** pending checkpoint rights. C2.3 compared both new candidates individually. On 100 extreme historical validation positives, DCT and RGB returned 80 and 99 targets within ten, versus 40 for pHash. DCT and RGB accepted 1/96 and 3/96 matched negatives, respectively. Both exceeded the 1% observed development screen. Retain spatial RGB for further study and DCT as a comparator. C2.3b added Haar and ran all historical transformations and paired controls. Haar returned 75/100 extreme targets within ten and accepted 1/96 matched negatives. Retain Haar as an offline comparator. C2.3c measured 12 additional transformations. At the fixed points, all methods missed the new transformation screen. The comparison identified gaps in spatial retrieval and photometric acceptance. [C2.3c evidence](evidence/c2-3c/README.md) Scaling depends on follow-up quality evidence. C2.5 requires untouched approved validation data. Production integration is a later, explicitly approved milestone after C2.5. The P0-C final corpus and P0-B remain open. [C2.3 results and decision](research/CANDIDATE_EXPERIMENTS.md) · [C2.3b evidence](evidence/c2-3b/README.md)

### Current priority and research references

C2.4b uses the offline research-only tier under the [dataset policy](datasets.md#dataset-assurance-tiers-maintainer-decision-2026-12-14). The collection-first run met the numerical count and stress execution targets but not the general-purpose objective. Its NASA-heavy gallery remains a separate stress benchmark. The next task is the existing C2.4b correction: acquire and score a category-balanced general-purpose 10K gallery using the required composition profile in docs/datasets.md. No further NASA EPIC acquisition for the main gallery, no additional algorithm family, no new milestone. Independent final validation and production require individual human approval. [Full-gallery evidence](evidence/c2-4b-bulk/README.md)

Read [industry analysis](research/INDUSTRY_ANALYSIS.md), [algorithm analysis](research/ALGORITHM_ANALYSIS.md), and [target architecture](research/TARGET_ARCHITECTURE.md) alongside [C2.1 evidence](evidence/c2-1/README.md) and [C2.2 evidence](evidence/c2-2/README.md).

C2.2b verified the frozen evidence and identified the gap in negative query quality. C2.2c reproduced the historical ranks, applied the same degradation to positive and negative sources, and measured ambiguity with generated controls. Cutoff 5 returned 40 of 100 extreme positives and zero of 96 matched negatives in historical validation. The distance-8 diagnostic returned 87 target matches within ten and accepted seven matched negatives. C2.3 used those observations to test two compact representations and measure standalone quality, ambiguity and prototype resource costs. [C2.2b review](research/EXTREME_DEGRADATION_REVIEW.md) · [C2.2c review](research/EVALUATION_INTEGRITY_REVIEW.md) · [C2.3 evidence](evidence/c2-3/README.md)

### C2.3b — execution scope

Read [wavelet research and implementation plan](research/WAVELET_RESEARCH_PLAN.md) and [real-world dataset expansion plan](research/REAL_WORLD_DATASET_PLAN.md). The two workstreams are independent within this task: implement and actually run at least one wavelet descriptor across the full existing transform benchmark, and prepare a concrete multi-source real-world dataset candidate/review batch. Report preparation and actual expanded evaluation separately. Never fabricate human approvals. Use only the existing approved data for experiments until more data is actually approved. Do not select a final architecture or enter subsequent milestones in this iteration. Keep all existing production gates and runtime unchanged.

### C2.1 — completed classical research task

Inspect `crates/server/examples/benchmark.rs`, `crates/server/examples/benchmark/external.rs`, `scripts/external_dataset.py`, `scripts/external_results.py`, `scripts/verify-benchmarks.py`, dataset and benchmark docs. Explicitly load `.agents/skills/benchmark-integrity/SKILL.md`, `.agents/skills/evidence-driven-review/SKILL.md` and `.agents/skills/complexity-reduction/SKILL.md`. Use root-cause-investigation when needed and release-verification at handoff.

* Reproduce existing SHA-256/pHash baseline against the same approved development cohort. Preserve the existing production cutoff and fingerprint version. Compare PDQ and reference ORB/SIFT implementations as research candidates, not mandatory production dependencies. Record versions, provenance, licenses and actual CPU backend. A bounded classical experiment is preferred to a new framework.
* Reuse the historical reviewed pilot for development; it is no longer an untouched final holdout. Generated fixtures may supplement it and must be labeled separately. Retain frozen manifest/digest, transform specification, seed, parameters and ground truth. Evaluate ordinary documented image transformations on these fixtures only. No new dataset approvals by automation.
* Evaluate individual methods first, including failures on low-information and visually similar but unrelated items. Document how candidate retrieval and verification differ; do not treat a global similarity score as proof of shared source. A proposed local verification stage must have evidence of added value before implementation.
* Record per-transform Recall@1/10/100 where meaningful, query-level false-match fraction, precision-recall operating points, failed queries, extraction and retrieval latency, CPU time, memory scope, descriptor bytes and disk costs. Distinguish search-only from end-to-end measurements. Use the same corpus, hardware, query cohorts and timing definitions across methods. Include cold/warm distinctions and repeated trials when feasible.
* Budget: CPU first, 8 GiB total target, two CPUs if that is the actual executor limit. Record enforced limits and disk capacity. Keep model/training dependencies out of this task. If a method cannot run with available resources or licensing evidence, record BLOCKED/NOT RUN and complete the remaining useful comparisons; do not invent measurements.

**Acceptance:** actual baseline and at least one additional classical method measured on the same frozen approved development cohort, or explicit BLOCKED for unavailable prerequisites; raw rows and reproducible commands with revision, versions and hashes; comparison report with tradeoffs, failures and recommended next experiment; existing runtime unchanged and relevant regression checks pass. Do not mark final external acceptance PASS. Keep artifacts containing only permitted data, and publish compact evidence or a durable permitted artifact link rather than only an ephemeral executor path.

### C2.2–C2.5 — follow-on decision gates

For learned descriptors, examine upstream source and weights separately for licensing, compatibility, integrity and permitted intended use. SSCD is a copy-specific research baseline; RDCD explores compact descriptors. No training from scratch or mandatory GPU. Report actual model size, CPU execution costs and any unmet requirements. No download or use of unapproved image corpora.

For combinations, compare each candidate against the best individual method and the original exact/perceptual baseline. Prefer the fewest components necessary to meet the declared quality and resource objectives. Preserve exact results and report which evidence type supports each candidate. Do not make uncalibrated scores look like probabilities. A new method must not be silently required for existing exact lookup.

For scaling, keep current PostgreSQL and native Rust architecture unless measured workload justifies changes. Measure at available authorized corpus sizes; separately label generated scale fixtures. Do not extrapolate 1,000-image measurements into a million-image capacity claim. Record descriptor/index overhead, extraction cost and retrieval latency separately. Any optional acceleration must have a tested CPU path.

For final evaluation, freeze work-family-disjoint approved cohorts before tuning. Keep historical data out of final validation. Retain original P0-C gates (10,000 distinct approved indexed assets, >=100 positive groups per mandatory transform, >=300 independent negative groups with 1,000 target). In addition to observed false-match fraction <=1%, report one-sided 95% exact upper bound and require <=1% for any claim that the sampled population meets that bound, conditional on justified independence. Keep conditional intervals and curated-sample limitations explicit. Do not reuse a holdout after tuning on its results. A final design recommendation must distinguish verified capabilities, limitations, proposed integration and remaining production gates.

## 4. Research references

These references motivate candidate selection, not claims of performance in Dokslifernia. Verify actual implementation and weight licenses before use.

- [PDQ reference implementation](https://github.com/meta/ThreatExchange/tree/main/pdq) — perceptual hashing baseline.
- [SSCD, CVPR 2022](https://arxiv.org/abs/2202.10261) and [upstream implementation](https://github.com/facebookresearch/sscd-copy-detection) — learned copy descriptors.
- [RDCD, WACV 2025](https://openaccess.thecvf.com/content/WACV2025/papers/Kim_Relational_Self-Supervised_Distillation_with_Compact_Descriptors_for_Image_Copy_Detection_WACV_2025_paper.pdf) — compact descriptor research; [upstream implementation](https://github.com/juntae9926/RDCD).
- [DISC2021 benchmark paper](https://arxiv.org/abs/2106.09672) — research methodology reference only, not approval to ingest its dataset.
- [OpenCV feature documentation](https://docs.opencv.org/4.x/db/d27/tutorial_py_table_of_contents_feature2d.html) — classical local features reference.

## 5. Handoff

Follow AGENTS.md and the existing production plan's evidence contract. Report skills actually loaded, experiments run, failures and blockers, raw artifact locations, measured comparison, changed files and next task. Commit verified research changes to the designated development branch and verify remote SHA. No main merge, tag, production deployment, security gate waiver, or unapproved runtime change.
