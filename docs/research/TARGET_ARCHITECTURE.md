# Target architecture and technology decisions

Date: 2026-12-13. Baseline: 1a8224701bec8afbda0c14c67aa48489fd1b038b.
Status: conceptual architecture and decision constraints, not an approved runtime redesign.

## Product boundary

Resource-efficient visual copy detection and provenance for authorized non-person collections. Not a general web search or identity service. No biometric processing, face identification, personal image indexing, arbitrary crawling, anonymous uploads, external search or permanent query retention. Preserve the repository's privacy, authorization and isolated decoding requirements. A match is not proof of truth or authorship.

## Separation of responsibilities

| Responsibility | Current / proposed boundary |
| --- | --- |
| Input handling | Existing isolated decoding, validated bytes, collection authorization and resource controls. |
| File identity | Preserve SHA-256 exact matching independently of experimental visual methods. |
| Visual evidence | Preserve versioned pHash as the existing baseline. Other descriptors remain isolated research candidates until validated and approved. |
| Decision semantics | Distinguish confirmed byte identity, visual candidate, no match, ambiguous and insufficient evidence. Never present an uncalibrated similarity score as a probability. |
| Provenance | Keep offline C2PA and metadata evidence distinct from visual similarity and factual claims. |
| Reporting | Explain observed evidence, quality limitations and review status without unsupported conclusions. |

The proposed responsibility split is not a detailed implementation pipeline. The current runtime remains authoritative. Any new algorithm, schema change or public interface needs a separate reviewed decision and verified acceptance.

## Technology disposition

| Technology | Decision and reason |
| --- | --- |
| Rust / Axum / Askama / local HTMX | Retain production stack; no React, Vercel or Node dependency. |
| PostgreSQL | Retain current durable queue and database. Do not introduce a vector service, broker or distributed control plane without measured necessity and approval. |
| Native Linux | Retain runtime and parser isolation; Docker remains suitable for disposable testing databases. |
| SHA-256 / pHash | Retain existing exact and perceptual behavior, versions and acceptance. |
| PDQ / ORB / SIFT / SSCD | Keep research evidence, not automatic production dependencies. |
| RDCD | Blocked pending checkpoint rights. |
| Wavelet / color layout / low-frequency descriptors | Measured offline comparators. Spatial luma stays in the next severe-degradation comparison. |
| PyTorch / OpenCV / NumPy | Isolated research environments only. No runtime dependency additions. |
| ScaNN / Faiss / ANN | Defer; current pilot is not evidence that additional infrastructure is needed. |
| GPU and restoration models | No mandatory GPU; no generative output as evidence. |

## Quality and resource contract

Existing resource targets remain: CPU-first, 8 GiB research envelope, actual CPU quota recorded, and existing production performance and reliability gates. Report model storage, descriptor payload, actual index overhead, CPU and memory scope and end-to-end latency separately. Do not extrapolate 1,000-image benchmark results to million-image capacity.

Quality evaluation must distinguish development and final work families, include relevant negative cases and preserve failure records. Unknown quality or insufficient evidence must remain visible. No release or public exposure while security, independent validation and production operations gates are open.

## Decision sequence

Complete evaluation integrity and record candidate research decisions before selecting further experiments. C2.3 and later runtime integration are deferred pending evidence and maintainer approval. See [research plan](../IMAGE_COPY_RESEARCH_PLAN.md), [industry evidence](INDUSTRY_ANALYSIS.md), [algorithm analysis](ALGORITHM_ANALYSIS.md) and [production gates](../PRODUCTION_READINESS_PLAN.md).

This documentation commit does not change runtime, dependency locks, model weights, dataset approvals or deployment scope. No new build, inference or black-box benchmark was run.


## C2.4 decision for C2.5

Retain SHA-256 byte identity and versioned pHash at the existing
cutoff as the minimal retrieval design. Keep native Rust, PostgreSQL
and linear candidate lookup as the production reference. Treat
visual retrieval, acceptance and assignment as separate decisions.
Abstain on insufficient or ambiguous evidence and carry provenance
separately from visual scores.

Keep spatial luma as the compact severe-degradation comparator.
Keep ORB at 16 correspondences as the first bounded geometric
verification comparator. Its full-gallery result motivates research
on a shortlist only if independent candidate generation covers the
target. Both pHash/RGB policies missed the retention rule. Keep RGB,
DCT, Haar, SIFT and SSCD as archived comparators. Run the next comparison on eligible photographed scenes and independent near-lookalikes after freezing exact bytes and work families under the C2.4b research-only policy. Keep human-approved final validation separate.
Use the existing P0-C gates for final independent evaluation.
[C2.4 evidence and decisions](../evidence/c2-4/README.md)
