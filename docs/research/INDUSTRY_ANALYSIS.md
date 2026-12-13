# Industry research: visual copy retrieval

Date: 2026-12-13. Reviewed repository baseline: 1a8224701bec8afbda0c14c67aa48489fd1b038b.
Status: literature and public engineering documentation, not a reverse-engineering report, production benchmark or implementation approval.

## Evidence classification

Historical production disclosures describe the systems at publication time, not necessarily their current internal stack. Corporate research papers establish research results only. Product documentation establishes supported behavior, not undisclosed algorithms. No service was queried or uploaded to during this review.

| Reference | Public evidence | Implication for Dokslifernia | Limitation |
| --- | --- | --- | --- |
| Google Lens / Cloud Vision | [Web detection](https://cloud.google.com/vision/docs/detecting-web) distinguishes full matches, partial matches and visually similar images. | Separate evidence categories in product semantics. | Web coverage and proprietary model details are unknown. |
| Google Research | [DELG](https://research.google/pubs/unifying-deep-local-and-global-features-for-image-search/) combines global and local features in a research model; [ScaNN](https://github.com/google-research/google-research/tree/master/scann) provides efficient nearest-neighbor search. | Measure representation quality and retrieval cost separately. | DELG research is not evidence that Lens deploys that model; ANN is not necessary for this pilot. |
| Meta | [SimSearchNet++ announcement](https://ai.meta.com/blog/heres-how-were-using-ai-to-help-detect-misinformation/) describes historical production image matching; [SSCD](https://github.com/facebookresearch/sscd-copy-detection) and [PDQ](https://github.com/facebook/ThreatExchange/tree/main/pdq) are public research/software. | Use explicit evaluation and distinguish candidate similarity from a reliable match. | Public implementations do not constitute Meta's production stack. No testing against moderation systems. |
| Microsoft Bing | [2017 visual search engineering](https://blogs.bing.com/search-quality-insights/2017/6/beyond-text-queries-searching-with-bing-visual-search/) describes visual features, quantized retrieval and ranking. | Avoid conflating inference cost, ranking cost and end-to-end latency. | Historical production description; not a current service specification. |
| Pinterest | [NearDup engineering](https://medium.com/pinterest-engineering/detecting-image-similarity-using-spark-lsh-and-tensorflow-618636afc939) describes candidate retrieval and classification. | Keep decision quality separate from retrieval quality; similarity is not transitive. | Near-duplicate definition and population differ from copy identity; do not transfer reported precision. |
| Amazon Science | [DTML, 2025](https://www.amazon.science/publications/towards-image-copy-detection-at-e-commerce-scale) studies distinguishing copies from semantically similar product images and reports improvement over SSCD and DINO on DISC2021. | Hard negatives matter; measure quality before choosing a model. | Research result, not confirmation of production deployment or performance on 32-pixel inputs. |
| TinEye | [Public FAQ](https://tineye.com/faq/) and [MatchEngine input requirements](https://help.tineye.com/article/208-image-requirements). | Publish supported input ranges and limitations. | Proprietary implementation; no claim of equivalent corpus or accuracy. |
| Adobe | [Content Authenticity](https://contentauthenticity.adobe.com/) provides provenance-related product context. | Keep visual correspondence, credential validity and factual truth separate. | No claim of recovering credentials for all edits or of knowing internal algorithms. |
| Yandex | Commercial visual search, proprietary implementation. | Product-level comparison only. | Insufficient algorithm disclosure for selection. |
| PimEyes | Biometric search product, outside project scope. | Privacy boundaries and transparent limitations only. | No face models, biometric indexing, person identification or external service integration. |

TinEye public search states that it works best with at least 300 pixels in either dimension and accepts inputs as small as 100 pixels in either dimension. MatchEngine recommends 600 pixels on the smaller side for optimal performance. These are distinct product recommendations, not a common minimum or an accuracy guarantee. Dokslifernia's historical 32-pixel maximum-dimension fixture is below TinEye's public stated minimum.

## Engineering conclusions

- Do not import hyperscaler infrastructure by analogy. Native Rust, PostgreSQL and the existing queue remain the production baseline.
- Keep research comparisons reproducible, with source and license references. Published quality numbers are not interchangeable across definitions, corpora and thresholds.
- State supported input quality and abstention explicitly. A visual match does not establish authorship, earliest publication, authenticity or identity.
- Distinguish retrieval coverage from match precision and operational capacity. External benchmark comparisons would also require accounting for unequal index coverage and service terms.

External black-box testing remains NOT RUN and out of the existing local-only research scope. Do not automate submissions or search third-party services. The review did not access proprietary algorithms, production datasets or internal systems. Public links are research references, not dependencies or authorization.
