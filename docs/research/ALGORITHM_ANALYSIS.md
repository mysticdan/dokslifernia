# Algorithm research: quality limitations and severe image degradation

Date: 2026-12-13. Baseline: 1a8224701bec8afbda0c14c67aa48489fd1b038b.
Status: historical evidence synthesis and proposed local research; no new experimental measurements.

## Existing evidence

Sources: [C2.1](../evidence/c2-1/README.md), [C2.2](../evidence/c2-2/README.md), [frozen protocol](../../scripts/copy-research/README.md). The numbers below are reported by those experiments, not independently replayed here. All use the historical 1,000-vessel development index and 100 positive queries per transform; the historical validation cohort is no longer a final holdout.

| Method | Crop R@10 | Rotation R@10 | Screenshot R@10 | Extreme R@10 | Negative queries with accepted hit (of 96) | Local p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SHA-256/pHash | 0% | 0% | 0% | 40% | 0 | 2.40 |
| PDQ | 0% | 0% | 0% | 1% | 0 | 6.80 |
| ORB | 100% | 100% | 100% | 0% | 29 | 104.55 |
| SIFT | 100% | 100% | 100% | 6% | 85 | 241.65 |
| SSCD | 100% | 17% | 92% | 0% | 3 | 278.40 |

Primary thresholds from the original reports; these operating points are not equal-false-positive comparisons. Latencies come from separate offline CPU experiments with comparable protocols, not production HTTP benchmarks. The extreme fixture combines a resize fitting within 32x32 and JPEG quality 20. No candidate met the proposed 80% research objective. RDCD remains BLOCKED pending explicit checkpoint terms; source-code MIT licensing alone is not proof of weight rights.

The local methods also accepted all six shared-template hard negatives at their primary threshold. SSCD exhibited the same failure on this tiny stress set. Zero observed hits among 96 ordinary negatives does not establish a population rate below 1%. Existing historical negatives are not equivalently degraded, and the curated single-stratum collection limits generalization.

## Relevant literature and candidate disposition

| Research | What it establishes | Decision |
| --- | --- | --- |
| [Jacobs, Finkelstein, Salesin, SIGGRAPH 1995](https://pixl.cs.princeton.edu/pubs/Jacobs_1995_FMI/index.php) | Multiresolution wavelet-based querying of images including coarse inputs. | Candidate family for future controlled study, not a demonstrated fix. |
| [Query by low-quality image, 2009](https://www.sciencedirect.com/science/article/pii/S0262885608001674) | Low-quality artwork retrieval research using pyramidal wavelets and binary matching. | Relevant to museum-image benchmark domain. |
| [MPEG-7 Visual](https://mpeg.chiariglione.org/standards/mpeg-7/visual.html) | Standardized visual descriptors include spatial color layout. | Consider coarse color representation as a research comparator. |
| [Revisiting Low-Resolution Images Retrieval, 2021](https://doi.org/10.3390/app11156783) | Learned low-resolution retrieval research. | Different task and datasets; do not transfer reported mAP to copy detection. |
| [DISC2021 findings, 2022](https://proceedings.mlr.press/v176/papakipos22a.html) | Large-scale copy detection evaluation with edited images. | Adopt rigorous evaluation principles, not the corpus without review. |
| [SSCD](https://arxiv.org/abs/2202.10261), [RDCD](https://github.com/juntae9926/RDCD), [DTML](https://www.amazon.science/publications/towards-image-copy-detection-at-e-commerce-scale) | Research on learned copy representations and discrimination. | Retain SSCD evidence; RDCD blocked; DTML literature reference only. |

Low-frequency DCT, wavelet and spatial color families are hypotheses from prior research, not production selections. Do not assume that a larger representation or newer model improves source-copy discrimination. Generative restoration can introduce invented details and must never be treated as observed evidence. No new model training or restoration integration is approved by this document.

## Evaluation integrity and fundamental limits

Distinguish loss of spatial resolution from compression distortion and distinguish retrieval failures, incorrect acceptance and ambiguous information. Different originals can map to the same degraded observation; no algorithm can uniquely recover information that is absent. Treat insufficient information as a supported outcome.

The next work is an evaluation audit of existing approved local data and synthetic fixtures: document per-quality-class denominators, coverage of negatives with comparable quality, shared-template limitations, uncertainty and abstentions. Preserve the frozen historical protocol; do not relabel it as independent validation. No fabricated approvals or numerical results. The original 80% extreme objective is a research hypothesis, not a reason to relax decision thresholds.

For a simplified single-decision model, at 1% true-copy prevalence, 90% recall and 1% negative acceptance, expected precision is 900/(900+990), about 47.6%. This ignores wrong identifications on positive queries and is illustrative, not a measured Dokslifernia result. Report incorrect positive identifications separately and justify any future deployment risk budget. Keep mandatory P0-C gates intact.
