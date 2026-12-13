# C2.2b extreme image degradation research review

Reviewed development baseline `cd86c83744d4133e47a4bfc9cb42d5fa83162e65` on 2026-12-13. C2.2b is a frozen-evidence and literature review. The next justified experiment is **C2.2c, a quality-matched evaluation of the existing pHash baseline**.

## Findings verified from frozen evidence

Both archive and member checksums passed. The audit joined first-pass rows by cohort, query ID and query SHA-256 against the frozen manifests. All 200 extreme queries had distinct encoded digests and none matched an indexed digest. The 191 ordinary negative queries were outside the index by object ID and digest. The manifests refer to the reviewed, public-domain NGA vessels pilot of 1,000 index assets. Each historical split contributes 100 works per positive transform plus 95 tuning or 96 validation negatives. Both splits are development evidence. The separately generated CC0 stress set has 24 index items and 48 queries. Its flat and shared-template strata include exact, crop, rotation and negative queries. The industry benchmark datasets were used as literature references. [C2.1 archive and implementation revision](../evidence/c2-1/README.md) · [C2.2 archive and implementation revision](../evidence/c2-2/README.md) · [Dataset review](../datasets.md#nga-external-benchmark-review)

The extreme fixture fits the oriented input within 32 × 32 pixels using Triangle resampling and encodes it at JPEG quality 20. The same target is an original 400-pixel-class NGA rendition in the index. The ordinary resize and recompression controls use 240 pixels and JPEG quality 65, respectively. The full-quality negative originals have no paired degraded counterparts. [Transform implementation](../../crates/server/examples/benchmark/external.rs) · [Frozen protocol](../../scripts/copy-research/README.md#frozen-protocol)

### Ranking, acceptance and failure attribution

Each method had 100 extreme positives in historical validation. The cutoff-free columns remove the score cutoff while retaining the method's eligibility rules and the raw top-100 cap. A wrong first hit is an accepted positive query whose first result is a different asset, even when the target appears later. The last two columns partition the empty responses. There were zero operational errors on these queries.

| Method and primary cutoff | Correct at 1 / 10 / 100, cutoff-free | Correct at 1 / 10 / 100, primary | Wrong first, primary | Empty before cutoff | Ranked, then no hit |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash, distance ≤5 | 94 / 100 / 100 | 40 / 40 / 40 | 0 | 0 | 60 |
| PDQ, distance ≤31 and quality ≥50 | 83 / 85 / 85 | 1 / 1 / 1 | 0 | 15 | 84 |
| ORB, ≥6 correspondences | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 100 | 0 |
| SIFT, ≥6 correspondences | 24 / 47 / 76 | 5 / 6 / 6 | 4 | 2 | 89 |
| SSCD, cosine ≥0.75 | 7 / 20 / 56 | 0 / 0 / 0 | 0 | 0 | 100 |

- **pHash cutoff effect, high confidence.** All 200 extreme queries passed the low-information guard in the archived replay. Cutoff-free rank 10 recovered 100/100 in each split, versus 48 tuning and 40 validation at cutoff 5. A cutoff of 8 recovered 83/100 and 87/100 at rank 10 and accepted 5/95 and 5/96 ordinary negatives. On validation it returned a wrong first hit on two extreme positives and multiple hits on six. Six validation queries tied for the highest score with the cutoff removed. Cutoff and score ties explain observed misses and uncertainty within this gallery. A cutoff change has no evidence of safety on equally degraded negatives.
- **PDQ eligibility and distance, high confidence.** Its query quality floor excluded 23 tuning and 15 validation extremes. Each remaining extreme retrieved its target within the first ten eligible ranks without the score cutoff. The primary distance accepted one target per split. A score threshold alone cannot recover queries suppressed by the quality floor.
- **ORB feature starvation and SIFT ambiguity, high confidence.** The tested ORB configuration found zero features on all 200 extreme queries. Varying the correspondence cutoff cannot recover them. SIFT found no features in four tuning and two validation extremes. It produced a top-score tie on 57/100 validation queries before applying the cutoff. Its current score counts distinct train descriptors passing a ratio test, with neither geometric verification nor a measure of whether matches cover distinctive content. Query `18240-extreme` returned only unrelated asset `29897` at six correspondences. These observations apply to the measured configurations.
- **SSCD score and ranking failure, high confidence.** The best score across all extreme queries was 0.309 in tuning and 0.262 in validation (rounded), below the lowest tested cutoff, 0.50. Without a cutoff, 44/100 validation targets were outside the retained top 100 and 93/100 first results were wrong. Lowering the threshold cannot improve the ranking. The 320 × 320 bilinear input expansion retains the observations of the tiny decoded image and introduces interpolated samples. Training overlap with NGA and the contribution of skew resize or the training distribution are unknown.
- **Information ceiling, established in principle and unresolved for the cohort.** Triangle downsampling discards fine structure, and JPEG quantization can erase more distinctions. If distinct sources produce the same observed raster, a visual-only rule given that raster and the same reference gallery cannot establish which source produced it. A constructed collision can show this limit. Distinct compressed byte digests do not establish distinct decoded rasters or reliable source identification. The frozen bundles contain scores, digests and metadata. They cannot establish a decoded collision rate or a human recognition ceiling. The pHash ranks show that useful coarse signal survives for many of these queries within this gallery. The fraction irreducibly ambiguous on broader data remains unknown.

The historic primary operating points all **FAIL** the exploratory ≥80/100 extreme Recall@10 objective. The objective is a research target. Ordinary resize, exact and deployment gates retain their established scope. [Ranker and diagnostic logic](../../scripts/copy-research/compare.py) · [SSCD preprocessing](../../scripts/copy-research/learned.py) · [Metric definitions](../../scripts/copy-research/summarize.py)

### False matches, ambiguity and provenance

On the 96 ordinary validation negatives, any returned hit counted as a false match. There were 0 pHash, 0 PDQ, 29 ORB, 85 SIFT and 3 SSCD hits at the historical primary points. These operating points have different false-match rates. pHash and PDQ's zero observations give a one-sided 95% exact upper bound of 3.07% if trials are independent. For SSCD, 3/96 gives a conditional upper bound of 7.88%. The six independent-source shared-template queries gave 2/6 pHash, 2/6 PDQ, and 6/6 each ORB, SIFT and SSCD false matches. The generated negatives share a template and support a failure example. Six samples give little information about the prevalence of that failure. SSCD also accepted 1/6 unrelated flat fills. At 0.95 SSCD dropped all 12 positive shared-template edits and accepted zero generated negatives across 12 queries. These comparisons expose a coverage and error tradeoff on the curated sets. [C2.1 hard negatives](../evidence/c2-1/README.md#generated-stress-cohort) · [C2.2 hard negatives](../evidence/c2-2/README.md#generated-stress)

Historical empty responses combine descriptor ineligibility, absent features and scores below a cutoff. They do not measure a calibrated ability to reject ambiguous queries. Digest order makes ties reproducible and says nothing about visual evidence. For evaluation, report target inclusion, wrong first result, ties, multiple accepted hits, accepted-candidate count, and reasons for abstention separately. Include wrong first results among positive queries when estimating decision risk. An indexed original can receive an exact-byte hit even where visual matching abstains. The production query and asset guards, version, cutoff 5, exact priority and authorized observation filter stay in force. Keep source observation dates, metadata claims and offline C2PA trust separate from visual evidence. A visual rank or a reconstructed detail cannot establish source identity, authenticity, authorship or publication chronology. [Production search](../../crates/server/src/search.rs) · [Threat model](../threat-model.md) · [Selective classification research](https://papers.nips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html)

## Candidate assessment

The papers below motivate hypotheses. They supply no measured accuracy, timing or safe cutoff for this 32-pixel copy-identification task. Coarse representations can retain object shape or color while confusing different works with a common silhouette, palette or frame.

| Candidate | Literature and testable hypothesis | Cost, rights and disposition |
| --- | --- | --- |
| Low-frequency DCT amplitudes | The existing pHash binarizes median-relative AC coefficients from an 8 × 8 luminance band. Continuous values from a small, fixed AC band could preserve distinctions lost to binarization and change tie behavior. Compression, contrast changes and shared silhouettes can still collapse separation. | Separable CPU transform and dense scan. Sixteen float32 values would occupy 64 bytes per asset. Reuse existing DCT math in an isolated comparator if the audit exposes ranking failures under quality-matched negatives. No additional implementation or weights are required by the mathematical design. [Current fingerprint](../../crates/core/src/lib.rs) |
| Multiresolution wavelets | Jacobs, Finkelstein and Salesin selected significant wavelet coefficients for coarse/sketch queries. Ahmad Fauzi and Lewis studied low-quality artwork retrieval using wavelet-based matching, as documented in the prior research note. Spatially localized coarse detail may distinguish layouts that collide under global DCT. Fine coefficients at this input size can chiefly represent codec artifacts. A critically sampled Haar transform is shift-sensitive and needs checks for small translations, crops and phase. | A bounded coarse Haar transform takes linear work in the fixed raster size and needs no model. Twenty-four signed 16-bit values would occupy 48 bytes per asset. Specify aligned coordinates, bands and normalization before any trial. A paper citation confers no implementation license. Publisher full text of the second paper was unavailable during this review. [Jacobs et al.](https://pixl.cs.princeton.edu/pubs/Jacobs_1995_FMI/index.php) · [Ahmad Fauzi and Lewis](https://doi.org/10.1016/j.imavis.2008.07.007) · [Prior assessment](ALGORITHM_ANALYSIS.md#relevant-literature-and-candidate-disposition) |
| Spatial color | A coarse grid of color means preserves position and chroma discarded by pHash. MPEG-7 Color Layout uses a coarse spatial color representation with DCT coding. A simple grid tests the color hypothesis without implementing the standard. Common palettes and background area may dominate, and JPEG chroma subsampling, white-balance shifts and grayscale edits can alter apparent color. | Fixed-size CPU pooling, dense comparison and no weights. A 4 × 4 × 3 array of 16-bit means would occupy 96 bytes per asset. A simple grid requires no external codec. Any adoption of a conforming implementation would need separate rights review. [MPEG-7 Visual](https://www.mpeg.org/standards/MPEG-7/3/) |
| PDQ | Useful classical quality-gated reference. Its weak primary extreme acceptance alongside strong cutoff-free ranking on eligible queries points to a quality/distance tradeoff. | Measured 32 bytes per asset in C2.1. Reference C++ and Python binding licensing are documented separately. The existing standalone evidence suffices for this decision. [Pinned implementation and licenses](../../scripts/copy-research/README.md#implementation-provenance) |
| ORB and SIFT | Keypoint descriptors use local structure. The archived ORB spatial-edit results remain useful where detail survives. Shared landmarks can produce unrelated candidates. Geometric consistency on a common frame would still leave the distinctive region unverified. | CPU OpenCV results cover pinned versions and notices. Their exhaustive local-feature retrieval costs exceed the hash scan on this pilot. Adding correspondence verification to the extreme path has no evidence of recovering absent keypoints. [SIFT paper](https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf) · [C2.1 resource evidence](../evidence/c2-1/README.md#resource-scope) |
| SSCD | Copy-trained embeddings establish a learned reference. DISC2021 results support testing varied edits and hard negatives, and the frozen NGA scores show weak extreme ranking. Learned low-resolution category retrieval studies a different target and does not supply copy-identification evidence. | Existing MIT code and confirmed MIT weights, with an exact checkpoint digest. Inference dominates the measured CPU cost. Retain the evidence and defer further inference. [SSCD paper](https://openaccess.thecvf.com/content/CVPR2022/html/Pizzi_A_Self-Supervised_Descriptor_for_Image_Copy_Detection_CVPR_2022_paper.html) · [DISC2021 findings](https://proceedings.mlr.press/v176/papakipos22a.html) · [Low-resolution category retrieval](https://doi.org/10.3390/app11156783) · [Checkpoint terms](../evidence/c2-2/README.md#model-availability) |
| RDCD and DTML | RDCD studies efficient distillation and hard-negative losses on DISC2021. DTML studies distinguishing copies from visually similar product images. Neither establishes separation on the frozen extreme case. | RDCD remains **BLOCKED** until the exact checkpoint has explicit terms. A 64–256 dimensional float32 vector is 256–1,024 bytes per asset if that representation is used. CPU and memory are unmeasured locally. DTML remains literature only, with no vetted implementation and weight set selected for this task. [RDCD paper](https://openaccess.thecvf.com/content/WACV2025/html/Kim_Relational_Self-Supervised_Distillation_with_Compact_Descriptors_for_Image_Copy_Detection_WACV_2025_paper.html) · [DTML paper page](https://www.amazon.science/publications/towards-image-copy-detection-at-e-commerce-scale) |

Generative restoration can supply plausible detail beyond the observation. It provides no original visual evidence and is out of scope. Deterministic resampling is part of a descriptor's preprocessing. It preserves the same underlying evidence limit.

### Resource and operational implications

| Frozen 1,000-asset pilot | Extraction p95 (ms) | Retrieval p95 (ms) | Local query p95 (ms) | Runner peak RSS (KiB) | Descriptor payload / NPZ (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 1.91 | 0.11 | 2.40 | 64,224 | 8,000 / 41,766 |
| PDQ | 6.32 | 0.18 | 6.80 | 80,712 | 32,000 / 65,766 |
| ORB | 5.06 | 99.62 | 104.55 | 84,812 | 2,967,072 / 3,003,844 |
| SIFT | 40.66 | 207.33 | 241.65 | 213,632 | 45,159,424 / 45,196,196 |
| SSCD | 277.01 | 0.84 | 278.40 | 658,292 | 2,048,000 / 2,080,526 |

The frozen runs were sequential on x86-64 AMD EPYC 9V74 under a two-CPU quota and 8 GiB cgroup limit. The latency columns are historical validation first-pass timings across 996 queries per method. The C2.1 runner loaded shared libraries, and pHash has a separate 64,224 KiB helper peak. Process peaks are not concurrent aggregate measurements. SSCD also needs a 98,791,638-byte checkpoint and took 750.15 CPU seconds including indexing and both splits. pHash used 4.86 CPU seconds across its runner and helper. C2.1's production validation replay measured 2.21 ms SQL p95 and 12.02 ms authenticated loopback HTTP p95 on a small HTTP sample. These scopes provide no estimate of live throughput or concurrent peak memory. [C2.1 measurements](../evidence/c2-1/README.md#resource-scope) · [C2.1 production replay](../evidence/c2-1/README.md#production-replay) · [C2.2 measurements](../evidence/c2-2/README.md#measured-resource-costs)

The illustrative 48–96 bytes for the simple candidate layouts would give 480,000–960,000 raw payload bytes for 10,000 assets. This arithmetic excludes index records, digests, alignment, database/MVCC overhead, decode buffers and service memory. It does not establish latency or capacity. A linear scan remains the simplest control. The measured SSCD bottleneck was extraction, so ANN would not address it. The evaluated local-feature searches have expensive per-asset correspondence work. C2.2b leaves production Rust, PostgreSQL, authentication, privacy, parser isolation and dependencies in place. No candidate has demonstrated an operational reason to change them. [Architecture](TARGET_ARCHITECTURE.md) · [Production readiness gates](../PRODUCTION_READINESS_PLAN.md)

## Industry disclosures and their limits

| Evidence type | Supported conclusion |
| --- | --- |
| Historical production engineering | Meta reported deployment of SimSearchNet++ in its upload matching system, including OCR verification for images with text. Bing described visual words, product-quantized scoring and multistage ranking in 2017. Pinterest's prior engineering reference describes candidate generation and classification for its near-duplicate definition. The Pinterest article returned HTTP 403 during this review, so that description relies on the existing industry note. These accounts are dated. They supply no verified current stack, local operating point, or extreme degradation performance for Dokslifernia. [Meta](https://ai.meta.com/blog/heres-how-were-using-ai-to-help-detect-misinformation/) · [Bing](https://blogs.bing.com/search-quality-insights/2017/6/beyond-text-queries-searching-with-bing-visual-search/) · [Industry note](INDUSTRY_ANALYSIS.md) |
| Public product behavior | Cloud Vision Web Detection documents full matches, partial matches and visually similar images. The API docs do not identify the Lens ranking stack. The prior industry review records 100 pixels in either dimension as the public TinEye minimum and at least 300 pixels in either dimension as its recommendation. MatchEngine separately recommends 600 pixels on the smaller side. Product input guidance supplies no accuracy guarantee at these sizes. [Google Web Detection](https://cloud.google.com/vision/docs/detecting-web) · [Prior industry review](INDUSTRY_ANALYSIS.md) · [MatchEngine](https://help.tineye.com/article/208-image-requirements) |
| Research and proprietary detail | DELG, SSCD, RDCD and DTML provide evaluated methods in papers with their own tasks and operating points. Their publication does not establish production deployment. Proprietary implementations and corpus coverage remain unknown. Adobe's provenance descriptions concern credential evidence, and the existing industry note treats Yandex as a product-level reference and biometric products as outside scope. [DELG](https://research.google/pubs/unifying-deep-local-and-global-features-for-image-search/) · [Industry note](INDUSTRY_ANALYSIS.md) |

## Evaluation gaps and the smallest follow-on

| Gap | Consequence and evidence needed |
| --- | --- |
| Full-quality ordinary negatives | A quality-correlated score or gate can appear to reject impostors simply by suppressing all tiny inputs. Measure positives and held-out negatives under identical transforms. Keep original negatives as controls. |
| One extreme mixture | Resampling and quantization contributions are confounded. Evaluate a paired two-by-two design with original-size and 32-pixel queries and lossless control versus JPEG quality 20. Preserve the exact original-byte fixture as a separate control. |
| Narrow cohort and proxy work groups | One vessel stratum with catalog IDs as work proxies cannot establish family separation or collection-wide performance. New approved strata and verified independent work families are needed for generalization. Tiny stress slices are useful for failure examples. |
| Unknown observational ambiguity | Encoded digests miss decoded-raster equivalence. Record decoded sizes, canonical raster digests, separately labeled known collisions and near-collisions, and representative failure examples from approved local data. Evaluate a distinction between an identified copy and an ambiguous candidate set. |
| Score-only decision and finite ranks | Low-information, empty ranking, filtered result, ambiguous return and operational error are different states. Track top-score ties and top-two margins before and after applying policy, target inclusion at 1/10/100, and the number of accepted candidates. A top-100 miss bounds ranking without making a claim about its exact rank. |
| Dependent observations and unequal thresholds | The same source recurs across transforms and synthetic templates share landmarks. Report by stratum, split and degradation cell. Use paired work-level differences or work-group resampling for uncertainty when justified, and show confidence limits and counts separately from curated-sample assumptions. Report conditional error among accepted queries alongside coverage. |

**Proposed C2.2c protocol.** Use the existing approved development gallery and both historical sets of 100 positive and 95/96 held-out negative works. Add only the missing paired degradation cells using the pinned decoder, orientation, Triangle resampling and JPEG encoder, with a canonical lossless copy of the decoded source for the unchanged-resolution lossless control. Reuse frozen extreme positive rows where the transformed bytes, baseline version and settings agree. Add generated flat/shared-template stress controls and a constructed collision pair whose distinct sources decode to the same degraded raster. Derive an ambiguity label for that known pair before scoring. Fix the protocol, digests, source-family labels or explicit proxy caveats, and any diagnostic operating points before scoring. Use pHash at cutoff 5 plus its existing diagnostic sweep points and cutoff-free top 100 in the offline harness. Keep hard negatives separate from ordinary degraded negatives. Run one method sequentially under the CPU-first 8 GiB limit. No new model, descriptor, dataset approval or production change is needed for the experiment.

**Proposed C2.2c acceptance.**

1. Freeze a versioned development-only manifest and generation recipe. Reconcile all original 100 positive sources in each split and 95/96 negatives across each of the four cells, plus the separate generated controls. Every expected row gets a result or an explicit error. Validate identities, target membership, absence of negative source digests in the gallery, transform parity and deterministic tied ordering. Report any work-family uncertainty. Keep raw image bytes out of Git.
2. Independently reproduce the original control metrics and matched extreme bytes or explain any mismatch before interpreting them. Report per-cell eligibility, empty raw ranks, below-cutoff outcomes, ambiguous cases, errors, Recall@1/10/100, wrong first assignments, query-level false-hit fractions, counts and uncertainty. Treat a known raster collision as ambiguous for source attribution, even if its true source is in the candidate set. Count false matches on the matched negatives at every reported operating point.
3. Record commands, revision, hashes, p50/p95 extraction and retrieval, CPU time, peak process and cgroup memory, actual CPU quota and disk cost. Log failures within the budget. A complete negative result can pass the evaluation task.
4. Keep the ≥80/100 extreme Recall@10 objective and ≤1% observed negative-hit screen as development decision aids at a preregistered point, on quality-matched samples. Document wrong first and ambiguous rates alongside them. A zero-hit result out of 96 still has the 3.07% conditional upper bound. If raw rank is strong and loosened cutoffs admit more unrelated work, keep the failure attributed to the decision operating point or ambiguity, and keep the production cutoff. If interference from unrelated candidates materially worsens ranking, document which errors a single cheap descriptor could plausibly fix for a separate decision. Defer any selection pending C2.2c review. External acceptance still requires the independently curated 10,000-asset index, untouched groups and existing production gates. [Research sequence](../IMAGE_COPY_RESEARCH_PLAN.md#3-research-sequence) · [External acceptance](../benchmarks.md#p0-c-external-search-evaluation)

## Verification and handoff

| Gate | Status | Evidence or scope |
| --- | --- | --- |
| C2.2b research and frozen evidence integrity | **PASS** | Both bundle and member checksums, manifest-to-first-pass identity joins, and SSCD recorded raw-file digests verified. Recounted archived outcomes with CPython 3.12.14 on x86-64 Linux under two CPU quota and 8 GiB. |
| Historical production external-verifier replay | **PASS** | Re-evaluated both saved SQL/HTTP artifact pairs. The verifier returned exit 1 as designed and reproduced both archived `BLOCKED` verdicts byte for byte. Seven gate tests passed with `python3 scripts/test-benchmark-gates.py` (exit 0). |
| Locked Rust regression and build | **PASS** | `cargo fmt --all -- --check`, `cargo clippy --offline --locked --workspace --all-targets -- -D warnings`, `cargo test --offline --locked --workspace` and `cargo build --offline --locked --workspace` exited 0 on the reviewed runtime tree. Rust 1.96.0, two build jobs, and 30 tests using disposable PostgreSQL 16.16 and Linux parser fixtures. The container reported the enclosing two-CPU and 8 GiB limits. |
| RustSec advisory scan | **PASS** | `cargo-audit` 0.22.1, `cargo audit --no-fetch --db <fresh-advisory-db> --json`, advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b` (exit 0). Zero reported vulnerabilities and three unmaintained packages (`basic-toml`, `chrono`, `proc-macro-error`). |
| Extreme recall objective at original operating points | **FAIL** | Best primary extreme Recall@10 was 48/100 tuning and 40/100 historical validation. |
| RDCD experiment / P0-C external acceptance | **BLOCKED** | Explicit checkpoint terms / 10,000 approved assets and untouched independent validation respectively. |
| New descriptor or degradation inference, external service tests, C2.2c and later stages | **NOT RUN** | Review used archived numerical rows and public text references. |
| Production capacity, release package and deployment | **NOT RUN** | C2.2b review scope. Existing production readiness gates remain active. |

Actually applied repository skills were `benchmark-integrity` for frozen identities and denominators, `evidence-driven-review` for tracing the fixture, ranking and reporting code, `complexity-reduction` for sizing and bounding the follow-on, `provenance-integrity-review` for evidence semantics and collection authorization, `root-cause-investigation` for separating eligibility, ranking and cutoff failure, and `release-verification` for scoped checks, diff review and branch publication.

### Reproduce the archived extreme outcome counts

From the repository root, extract and verify both archives into a new scratch directory. The recount uses only the Python standard library and the archived ranks.

```bash
set -euo pipefail
stage=$(mktemp -d)
for cohort in c2-1 c2-2; do
  mkdir "$stage/$cohort"
  (cd "docs/evidence/$cohort" && sha256sum -c results.sha256)
  tar -xzf "docs/evidence/$cohort/results.tar.gz" -C "$stage/$cohort"
  (cd "$stage/$cohort" && sha256sum -c --quiet MEMBERS.sha256)
done
python3 - "$stage" <<'PY'
import gzip
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
frozen = root / "c2-1/nga"
manifest = (frozen / "copy.json").read_bytes()
plan = json.loads(manifest)
targets = {item["sha256"]: index for index, item in enumerate(plan["index"])}
for method in ("phash", "pdq", "orb", "sift", "sscd"):
    run_dir = root / "c2-2/nga-sscd" if method == "sscd" else frozen / "runs" / method
    run = json.loads((run_dir / "run.json").read_bytes())
    assert run["manifest_sha256"] == hashlib.sha256(manifest).hexdigest()
    for name, digest in run.get("raw_sha256", {}).items():
        assert hashlib.sha256((run_dir / name).read_bytes()).hexdigest() == digest
    with gzip.open(run_dir / "queries.jsonl.gz", "rt") as stream:
        rows = [json.loads(line) for line in stream]
    for cohort, queries in plan["cohorts"].items():
        first = [row for row in rows if row["trial"] == "first-pass" and row["cohort"] == cohort]
        assert [(row["id"], row["sha256"]) for row in first] == [
            (query["id"], query["sha256"]) for query in queries
        ]
        sample = [(targets[query["expected"]], row["ranks"])
                  for query, row in zip(queries, first) if query["kind"] == "extreme"]
        assert len(sample) == 100
        for threshold in (float("-inf"), *run["points"]):
            cap = 50 if method == "phash" and threshold != float("-inf") else 100
            accepted = [(target, [index for index, score in ranks[:cap] if score >= threshold])
                        for target, ranks in sample]
            recall = [sum(target in hits[:k] for target, hits in accepted) for k in (1, 10, 100)]
            wrong_first = sum(bool(hits) and hits[0] != target for target, hits in accepted)
            empty_raw = sum(not ranks for _, ranks in sample)
            cutoff_empty = sum(not hits for _, hits in accepted) - empty_raw
            print(cohort, method, threshold, recall, wrong_first, empty_raw, cutoff_empty)
PY
```
