# C2.3 offline copy descriptor experiments


**Decision.** Carry spatial RGB forward to a bounded hard-negative study.
Retire standalone continuous DCT from the next candidate round and retain
its numerical results as a comparator. In historical NGA validation,
extreme Recall@10 rose from 40/100 for SHA-256/pHash to 80/100 for
continuous DCT and 99/100 for spatial RGB. The candidates also produced
1/96 and 3/96 matched negative hits, respectively. Both exceed the
1% development screen. Production stays on SHA-256/pHash at distance 5.
[Run archive and verification](../evidence/c2-3/README.md)

## Candidate selection

The experiment tests whether preserving low-frequency luminance amplitudes or
coarse color improves separation between a degraded copy and an unrelated
vessel. C2.2c already retrieved all 100 extreme targets within ten with
uncut pHash ranks in each split. The question is whether a representation can
retain correct first results at an operating point that rejects degraded
negatives. Each candidate runs independently. Both are established descriptor
families implemented locally for this experiment. Algorithmic novelty is
unclaimed. [C2.2c evidence](EVALUATION_INTEGRITY_REVIEW.md)

| Direction | Evidence and decision |
| --- | --- |
| Continuous low-frequency DCT | Retain coefficient amplitudes to test information lost in median binarization. The DCT is established and Meta's PDQ reference also uses it, with different preprocessing, sign encoding and quality rules. Selected as a direct test of amplitude under severe compression. [Ahmed, Natarajan and Rao](https://doi.org/10.1109/T-C.1974.223784) · [Meta PDQ reference](https://github.com/facebook/ThreatExchange/tree/main/pdq) |
| Spatial color | MPEG-7 includes compact descriptions of color layout. A fixed RGB grid tests the value of chroma and location with integer arithmetic. It uses no MPEG codec or conformance claim. Selected because pHash discards chroma. [MPEG-7 Visual](https://www.mpeg.org/standards/MPEG-7/3/) |
| Multiresolution wavelets | Jacobs, Finkelstein and Salesin used significant wavelet coefficients for coarse image queries. A coarse Haar descriptor could retain local structure, with phase and shift sensitivity under aligned subsampling. Deferred so this experiment isolates amplitude and chroma. Low-quality artwork retrieval offers related evidence on its own data. [Jacobs et al.](https://pixl.cs.princeton.edu/pubs/Jacobs_1995_FMI/index.php) · [Ahmad Fauzi and Lewis](https://doi.org/10.1016/j.imavis.2008.07.007) |
| Other compact classical descriptors | C2.1 already exercised PDQ, ORB and SIFT. The 32-pixel fixture left ORB without keypoints, and prior local correspondences overmatched shared templates. Their spatial-edit results remain relevant, with the existing pinned implementations and license records. [C2.1 evidence](../evidence/c2-1/README.md) |
| Learned descriptors | Meta SSCD has an official CPU implementation and explicitly licensed MIT weights. Its measured local extreme results and extraction cost make a repeat low priority. RDCD's MIT source and compact variants are public, with checkpoint rights still unresolved. Amazon DTML addresses visually similar negatives in published research. No approved DTML checkpoint or implementation was selected. Google DELG's public research implementation and related Microsoft Research ResNet work establish useful architectures. They supply no evidence that models using those architectures improve this 32-pixel task. [SSCD paper](https://openaccess.thecvf.com/content/CVPR2022/html/Pizzi_A_Self-Supervised_Descriptor_for_Image_Copy_Detection_CVPR_2022_paper.html) · [SSCD code and weight terms](../evidence/c2-2/README.md#model-availability) · [RDCD paper](https://openaccess.thecvf.com/content/WACV2025/html/Kim_Relational_Self-Supervised_Distillation_with_Compact_Descriptors_for_Image_Copy_Detection_WACV_2025_paper.html) · [Amazon DTML](https://www.amazon.science/publications/towards-image-copy-detection-at-e-commerce-scale) · [Google DELG](https://research.google/pubs/unifying-deep-local-and-global-features-for-image-search/) · [Official implementation](https://github.com/tensorflow/models/tree/master/research/delf) · [Microsoft Research ResNet](https://www.microsoft.com/en-us/research/publication/deep-residual-learning-for-image-recognition/) |

Meta's SimSearchNet++ announcement and Bing's 2017 engineering description
document historical deployed systems. Bing describes visual words and
product-quantized retrieval. Google Cloud Vision documents separate full,
partial and visually similar result categories. Lens and TinEye internals
and current corpus coverage remain undisclosed. Published research metrics,
production disclosures and product behavior have separate scopes from the
Dokslifernia measurements below. The research used public text sources and
performed no queries against third-party visual search services. [Meta deployment report](https://ai.meta.com/blog/heres-how-were-using-ai-to-help-detect-misinformation/) · [Bing visual search](https://blogs.bing.com/search-quality-insights/2017/6/beyond-text-queries-searching-with-bing-visual-search/) · [Cloud Vision Web Detection](https://cloud.google.com/vision/docs/detecting-web) · [TinEye MatchEngine](https://help.tineye.com/article/208-image-requirements)

## Implemented representations

Both candidates normalize EXIF orientation, use the locked `image`
decoder, and resample to a 32 × 32 raster with the Triangle filter. Both
guard rasters with a luma range of eight or less. This guard also excludes
flat luminance images with purely chromatic structure. Skewing to a
square preserves box-relative position and can distort aspect ratio.
Crop, rotation, border and overlay invariance are outside both designs.

- **Continuous DCT.** On luma, use the separable orthonormal type-II basis
  $b_k(x)=\alpha_k\cos[\pi k(2x+1)/64]$, with
  $\alpha_0=1/\sqrt{32}$ and $\alpha_{k>0}=\sqrt{2/32}$.
  Retain the 6 × 6 low-frequency square without DC. For its 35 coefficients
  $c$, reject $\lVert c\rVert_2<1$ and compute
  $q_i=\operatorname{round}(16384\,c_i/\lVert c\rVert_2)$.
  Squared Euclidean distance on the signed 16-bit coefficients approximates
  scaled angular distance before rounding. Removing DC and normalizing
  amplitude suppresses uniform brightness and positive contrast changes
  in the linear ideal. Clipping, quantization, JPEG ringing and scene
  structure can change coefficient direction. The descriptor omits
  chroma and can overmatch objects with common coarse luminance layout.
- **Spatial RGB.** Partition the resampled image into 4 × 4 aligned
  cells of 8 × 8 pixels. Sum each stored RGB channel in each cell,
  giving 48 signed 16-bit values in the range 0 to 16,320. Each sum is
  exactly 64 times the sampled cell mean. Squared Euclidean distance
  weights each cell and channel equally in encoded RGB space. Background
  area, illumination and white balance can dominate it, and JPEG
  chroma subsampling and grayscale edits remove evidence. The grid
  discards all within-cell structure.

Digitized coefficients encode observed pixels only. Deterministic
resampling supplies no recovered detail. The candidate source is covered
by the repository's Apache-2.0 license and uses its existing locked
Rust dependencies. No external implementation code or weights is required.
The only reachable entry point is the offline benchmark example. Production
upload, authorized collection import, isolated parser, PostgreSQL search and
C2PA/EXIF reporting retain their existing paths. Candidate scores represent
visual distances. SHA-256 exact controls still provide separate evidence of
byte identity, and none of the visual scores proves source attribution,
authorship or authenticity. [License](../../LICENSE) · [Experiment code](../../crates/server/examples/benchmark/candidates.rs)

## Comparative results

The reviewed baseline was `e82dca31965b77a9fe3ff519acd4520bd4d1cb09`.
The experiments replayed the 1,000 approved NGA vessels and 191 held-out
negative originals, the C2.2c paired degradation grid, and the C2.1
historical transforms. Each method produced 2,085 first-pass quality
and original rows (1,955 NGA and 130 generated), 170 warm repeats and
1,991 historical NGA rows. Both historical splits are development data.
The generated flat, template and raster-collision controls share a
separate 14-image gallery. Images remained in local staging.
[Dataset review](../datasets.md#nga-external-benchmark-review) · [Protocol](../../scripts/copy-research/README.md#c23-independent-dct-and-spatial-rgb-candidates)

Each experimental cutoff was set by the nearest eligible negative among the 95
*extreme tuning* queries, with zero tuning hits in that cell by
construction. The cutoffs were 3,937,567 for DCT and 3,059,113 for RGB
in their respective squared-distance units. Applying that calibration
to pHash recovered the existing distance 5. The per-query candidates
use a 50-result cap at the cutoff and up to 100 for cutoff-free ranking.
No variant was tuned on historical validation or the generated controls.
The closest tuning impostor controls the cutoff, which makes the rule
sensitive to rare look-alikes in a small calibration set.

In the table, each triple is Recall@1/10/100 (counts out of 100 positives).
False hits count negative queries returning any candidate, out of 96
negatives in each historical validation cell. Precision is correct first
results divided by all accepted queries in that cell's mix, including
both incorrect first results and negative hits. There were zero incorrect
first assignments on accepted positives across these five NGA cells at
the stated cutoffs.

| Historical validation cell | pHash recall | DCT recall | RGB recall | False hits pHash / DCT / RGB | Precision pHash / DCT / RGB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original bytes | 100/100/100 | 100/100/100 | 100/100/100 | 0 / 2 / 5 | 100% / 98.0% / 95.2% |
| Full-size PNG | 100/100/100 | 100/100/100 | 100/100/100 | 0 / 2 / 5 | 100% / 98.0% / 95.2% |
| Full-size JPEG 20 | 94/94/94 | 99/99/99 | 100/100/100 | 0 / 1 / 3 | 100% / 99.0% / 97.1% |
| 32-pixel PNG | 100/100/100 | 100/100/100 | 100/100/100 | 0 / 2 / 5 | 100% / 98.0% / 95.2% |
| 32-pixel JPEG 20 | 40/40/40 | 80/80/80 | 99/99/99 | 0 / 1 / 3 | 100% / 98.8% / 97.1% |

On the 100 extreme validation positives, DCT recovered 41 targets missed
by pHash and lost one pHash hit. RGB recovered 59 pHash misses and kept
all 40 pHash hits. Positive abstentions were 60, 20 and 1 for pHash, DCT
and RGB, all below-cutoff returns. In tuning, extreme Recall@1/10/100 was
48/48/48 for pHash, 71/71/71 for DCT and 100/100/100 for RGB. In validation
without a cutoff, pHash scored 94/100/100 with six incorrect first
assignments, and both candidates scored 100/100/100 with zero incorrect
first assignments. Every negative had a cutoff-free candidate. The
observed extreme negative rates at the tuned distance were 0.00%, 1.04%
and 3.13%. Their one-sided 95% exact upper bounds, conditional on
independence, were 3.07%, 4.85% and 7.88%. The same source recurs across
quality cells. The curated stratum and catalog work proxies limit
inference, and precision depends on the evaluation mix.

The change in ranking supports retaining more of the coarse signal.
The independent contributions of chroma, coefficient amplitudes and
frequency support remain unresolved because the representations and distance
metrics also change. The original-byte negatives yielded more false hits than the
quality-matched extreme negatives for both candidates. The direction of
this difference can depend on the representation and decision rule. In
extreme validation, DCT incorrectly put `15630-extreme` with `19260`
at distance 3,225,746. RGB matched `18640-extreme` to `18643`,
`25884-extreme` to `23282`, and `26206-extreme` to `19653`. All
four false hits had a nonzero rank margin and survived the unique-best
diagnostic.

The historical validation resize, JPEG and combined transforms each
scored 100/100/100 for all three methods. For the spatial edits, the
fixed-cutoff results show little robustness. Historical spatial edits
have original-byte negative controls and no quality-matched negatives
for those transforms.

| Historical validation spatial edit | pHash Recall@1/10/100 | DCT Recall@1/10/100 | RGB Recall@1/10/100 |
| --- | ---: | ---: | ---: |
| Center crop | 0/0/0 | 0/0/0 | 3/3/3 |
| Bottom overlay | 28/28/28 | 1/1/1 | 0/0/0 |
| Simulated screenshot | 0/0/0 | 0/0/0 | 0/0/0 |
| 90° rotation | 0/0/0 | 0/0/0 | 5/5/5 |

RGB also made one incorrect first assignment on a historical validation
crop and three on tuning rotations. The archived historical rows expose
the per-query errors, and the frozen ORB and SSCD evidence supplies other
trade-offs for spatial edits. [C2.1](../evidence/c2-1/README.md) · [C2.2](../evidence/c2-2/README.md)

### Generated ambiguity and abstention

- All three approaches abstained on edited flat controls and flat
  negatives. SHA-256 returned all six flat originals. The two standalone
  descriptors abstained on them under the luma guard.
- In the shared-template extreme cell, pHash had 4/6 correct at rank one,
  two incorrect first assignments and 6/6 negative hits. DCT had 6/6
  correct first and 6/6 negative hits. RGB had 6/6 correct first and
  zero negative hits in this cell, with one original-byte negative hit
  and two tiny-PNG negative hits in the same stratum. At the same cutoffs,
  unique-best abstention left three pHash and five DCT negative hits.
  These six-negative stress samples are failure examples with limited
  coverage.
- The collision originals had distinct decoded rasters. Both candidates
  tied them even on original bytes. After
  either tiny transform and full-size JPEG 20, the two inputs in
  each cell became equal decoded observations. All methods returned
  both targets inside ten and tied the top score, so deterministic
  first-result counting gave one incorrect assignment per cell.
  The unique-best rule abstained on both observations in each of those
  cells. The known ambiguity labels played no part in decisions. pHash
  recovered both original-byte identities through SHA-256.

## Efficiency and operational scope

Sequential CPU runs used AMD EPYC 9V74, Rust 1.96.0, the locked release
profile, `image` 0.25.10 and CPython 3.12.14. The cgroup exposed a
two-CPU quota and 8 GiB memory. The first query followed indexing, with
no filesystem cache drop. Times below summarize the same 1,955
first-pass NGA rows and 80 warm repeats per method. Extraction runs from
decode through descriptor; pHash additionally uses the core inspection
path. Retrieval covers the exhaustive scan and top-100 construction.
Local wall time also includes digest-verified file reads, IPC and result
parsing. The numbers are offline latencies in this run.

| Method | Extraction p50 / p95 ms | Retrieval p50 / p95 ms | Local p50 / p95 ms | Warm local p50 / p95 ms |
| --- | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 0.816 / 1.751 | 0.022 / 0.033 | 1.002 / 2.218 | 0.960 / 1.879 |
| DCT | 0.706 / 1.482 | 0.039 / 0.068 | 0.892 / 1.824 | 0.848 / 1.629 |
| RGB | 0.706 / 1.553 | 0.045 / 0.083 | 0.895 / 1.862 | 0.877 / 1.697 |

| Method | NGA index build s | Total CPU s | Peak RSS runner / helper KiB | Descriptor bytes per record | NGA gallery descriptor / allocated bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 1.267 | 7.374 | 79,408 / 79,408 | 8 | 8,000 / 48,000 |
| DCT | 1.049 | 7.187 | 79,532 / 79,532 | 70 | 70,000 / 104,000 |
| RGB | 0.967 | 6.851 | 79,404 / 79,404 | 96 | 96,000 / 130,000 |

Total CPU sums the runner and its reaped Rust children across both
galleries and all 4,246 requests per method. Per-process peaks cannot
be added as a simultaneous system peak. Shared cgroup samples reached
2,054,676,480 bytes across the three windows, and the lifetime counter
held at 3,073,224,704 bytes from earlier work. The counters recorded
no new OOM events. The gallery allocation includes 32-byte digests,
descriptors, eligibility and alignment. The experimental index lives in
memory. The candidates' local p95 was lower in this run
with a narrower extraction path, while both paid more per retrieval and
held larger indexes. Service latency and capacity remain unmeasured for
the candidates. [Raw timings and resource counters](../evidence/c2-3/README.md)

## Next bounded milestone

Retain spatial RGB for an offline hard-negative follow-up. Its
validation recall and template result justify testing whether color
adds reproducible discrimination. Freeze a family-disjoint development
slice with explicitly reviewed look-alikes and generated controls for
shared backgrounds, small color changes and grayscale edits. Replay the
fixed RGB and pHash points first. Add one matched luma-only grid ablation
to isolate the value of color with the same spatial pooling. Assess
quality-matched negative hits, first-result errors and abstention before
wider scaling or any integration proposal. DCT used less index space and
accepted fewer ordinary negatives than RGB. Its 6/6 shared-template
negative hits and one missed pHash extreme hit weaken its case for the
next round. Preserve its results for comparison. The approved
10,000-image external gate and untouched final validation still require
their own evidence and approval. [Research roadmap](../IMAGE_COPY_RESEARCH_PLAN.md)
