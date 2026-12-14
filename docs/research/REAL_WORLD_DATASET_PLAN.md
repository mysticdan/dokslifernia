# C2.3b — Real-world dataset expansion and review plan

Reviewed baseline: `b68af24ac725a98e2a24b2a837fbd0a4c35a85f5`. Plan date: 2026-12-14 (UTC+07:00).
Status: source research and proposed curation protocol. No newly approved images, downloads or measured expanded-gallery results in this planning commit.

[C2.3b candidate collection and private review workflow](../../datasets/c2-3b/README.md)

**Current priority:** C2.4b below supersedes the historical development-only human-sign-off requirement. Historical stages and evidence are retained; independent final and production review remain unchanged.

## Objective and existing boundary

Replace reliance on a single museum-vessel stratum with a heterogeneous, authorized non-person copy-retrieval evaluation corpus. Real-world means actual photographs and digitized existing works, not rendered geometry or generated images. Digitized art, archival documents and photographs have different distributions and must be reported separately. Controlled edits remain useful but do not count as additional independent originals. Naturally occurring variants are separate evidence when their same-image relationship and rights are documented. Independent photographs of the same physical object are not automatically copies.

Preserve [dataset policy](../datasets.md), including CC0/public-domain only, tier-specific review of rights and depicted content, and authorization of the exact staged rendition. The original C2.3b–C2.4 workflow required human decisions; C2.4b adds a separate research-only path. No people, biometric data, personal photos, sensitive documents, arbitrary crawling, external reverse-image services or public upload. Metadata discovery is not image approval. Use official bounded catalog access where permitted, or locally supplied records. Do not collect unrelated personal metadata or expand the existing data authorization.

## Source research and disposition

| Source and primary reference | Proposed coverage | Review constraint |
| --- | --- | --- |
| [Smithsonian Open Access FAQ](https://www.si.edu/openaccess/faq), [developer tools](https://www.si.edu/openaccess/devtools) | Scientific specimens, technology, machinery, transport, objects, textiles | CC0 media only; metadata may be CC0 even if media is restricted or absent. API key may be needed; use official metadata snapshots where available. |
| [Wikimedia Commons reuse](https://commons.wikimedia.org/wiki/Commons:REUSE), [Commons API](https://commons.wikimedia.org/wiki/Commons:API) | Contemporary non-person photography: architecture, nature, transport, electronics, food, everyday and industrial objects | Individual file page, rights basis and version mandatory. Exclude CC BY/SA-only under existing policy; Commons does not warrant copyright status. Consider item-specific third-party rights and reject uncertain depictions. |
| [USDA ARS photo rights](https://www.ars.usda.gov/oc/images/copyright/), [Image Gallery](https://www.ars.usda.gov/oc/images/image-gallery/) | Real food, agriculture, plants, insects, equipment | Public-domain gallery photos unless otherwise marked; retain credits, reject exceptions and people. |
| [USGS citation policy](https://www.usgs.gov/information-policies-and-instructions/acknowledging-or-crediting-usgs) | Geology, landscapes, water, aerial imagery | Verify federal authorship/public-domain basis; third-party images are not automatically reusable. Keep aerial/remote-sensing separate from ground photos. |
| [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) | Space hardware and scientific imagery | Exclude restricted marks, third-party material, identifiable people and unclear rights. Separate photographs from visualizations. |
| [GBIF multimedia licensing](https://techdocs.gbif.org/en/data-publishing/multimedia-publishing) | Wildlife and botanical photographs | Media license can differ from occurrence-data license. Only individually verified CC0/public-domain media; no sensitive occurrence details in committed data. |
| [Library of Congress free-to-use sets](https://www.loc.gov/free-to-use), [Prints and Photographs catalog](https://www.loc.gov/research-centers/prints-and-photographs/researcher-resources/prints-and-photographs-online-catalog/) | Archival buildings, transport, maps, non-person documents | Use item-specific rights basis; "no known restrictions" alone is not sufficient for this policy. No personal information or identifying content. |
| [AIC Open Access](https://www.artic.edu/open-access/open-access-images), [AIC API](https://api.artic.edu/docs/), [Met Open Access](https://www.metmuseum.org/hubs/open-access), [NGA](https://www.nga.gov/open-access-images.html) | Artwork and non-person historic objects | Existing AIC adapter and NGA tooling are useful references; verify media rights and human-reviewed depictions. Limit museum dominance. |
| [DISC2021 findings](https://proceedings.mlr.press/v176/papakipos22a.html) | Copy-detection benchmark methodology | Literature reference only. No bulk dataset ingestion or presumption of rights/subject eligibility. |

Priority for first review batches: USDA/USGS and Smithsonian for documented institutional photographs, plus eligible Commons items to diversify contemporary ordinary scenes; other sources fill genuine coverage gaps. Source-level policies are eligibility hints, not item-level approval. This review checked public policy/technical documentation, not every record, image, availability, quota or jurisdiction. No API keys or network dependencies in production.

## Corpus targets and stages

The existing P0-C gate requires 10,000 distinct approved indexed assets and separate query cohorts. Keep the historical 1,000-vessel gallery frozen as a development comparator, not untouched final validation. Proposed long-term sampling targets are approximately 1,000 per category across architecture/infrastructure, landscapes, wildlife/botany, transport, electronics, everyday objects, food, non-person artwork, non-person public documents and industrial machinery. These are flexible diversity targets, not promises or mandatory balanced counts. Report unmet strata and source concentration. Assign a primary category and media type, with secondary tags if necessary. Prefer genuine photographs in the new development batches; record native-resolution distribution, scene/background diversity, camera versus scanned/edited origin, and actual approved source counts.

Stage 1 (this iteration): prepare a concrete bounded candidate queue across at least two permitted independent sources and at least four subject strata where available. Aim for an initial 300–500 reviewable candidates, with a first manually reviewed batch of up to 100 as availability and reviewer time permit; candidate counts are not approved counts. A smaller complete batch or source access limitation must be documented. Do not manufacture approvals to meet targets. Prepare a local review interface or contact-sheet workflow using only rights-eligible review material with no public publishing. Never include unapproved bytes in experiment inputs. Reuse locally staged approved assets if available; otherwise stop at metadata and review preparation and mark expanded evaluation BLOCKED. No bulk image download of unreviewed corpora.

Stage 2: expand approved development groups in batches and freeze each cohort before experiments. Include related-but-independent scenes, recurring backgrounds, similar objects and documented same-image variants. Keep original negatives out of the gallery; preserve known relationship labels and do not count independent photos of the same subject as copies. Report category-specific quality and hard-negative coverage. Treat unknown relationships as unresolved, not automatically negative.

Stage 3: reserve independently curated, previously unseen source families and complete the existing 10,000-asset external gate with >=100 positive groups per mandatory transform and >=300 independently reviewed negative groups (1,000 target). Keep final holdout sealed until candidate and threshold selection finishes; no reuse after tuning. Counts exclude duplicates, synthetic fixtures and derived copies. Do not silently pool repeated transformations as independent samples or redefine original gates.

## Review manifest and operational workflow

Record stable source record and rendition IDs, source page, media rights evidence and URL, capture/revision date, original/selected rendition digest, dimensions, media type, primary stratum, work-family label, copy relation if known, review reference and actual approval state. Preserve the existing production importer contract; a separate candidate manifest must never be accepted as approved import input. No secrets, personal metadata, raw image bytes or restricted data in Git. Record source revision or metadata snapshot digest and deterministic sampling seed. Use bounded local staging, provider-approved access and limits, and record unavailable resources instead of bypassing provider restrictions.

Review the exact image and rights evidence individually. Reject ambiguous rights, any depiction of people, personal identifiers, sensitive material and uncertain eligibility. Review source-family independence across categories and collections; exact digest alone does not establish distinct source families. Retain one gallery representative per approved group in accordance with the existing policy. Keep documented real variants only as appropriately authorized query evidence, not extra independent assets. Human reviewer signs off the exact bytes; an assistant may prepare review material but must not represent its own action as human approval.

Report discovered, eligible-for-review, staged-for-review, human-reviewed, approved, rejected, pending, indexed and evaluated counts by source, category and role. Keep local review staging separate from the approved gallery. Record total bytes and resource limits. Explicitly label controlled transformations, real-world variant pairs and synthetic controls, with independent denominators.

## Acceptance and parallel execution

Workstream B preparation PASS requires concrete candidate records and a reproducible selection/review workflow, with source evidence, count reconciliation and a reviewable deliverable or a precise BLOCKED status for unavailable prerequisites. A literature-only report is insufficient. Expanded-gallery evaluation PASS requires actual approved new inputs, frozen manifests and executed per-stratum results; otherwise BLOCKED/NOT RUN. Do not label preparation as corpus acceptance.

Workstream A [wavelet implementation](WAVELET_RESEARCH_PLAN.md) proceeds on the existing approved development data regardless of B. If additional assets are approved in time, run a separately labeled expanded development comparison on the eligible subset. Record resource scope, actual approvals and all remaining gates. No runtime change, production rollout or public exposure is authorized by this plan.

## C2.3c readiness

The existing 393 candidates can now be issued in four deterministic,
photography-first private batches. Issued packet membership and the
candidate manifest digest support resumption. Curator decisions identify
the exact rendition, item-specific rights evidence and family/copy
relationships. An explicit offline freeze validates reviewed bytes for
the assigned development cohort with the existing bounded decoder.
Selected original and rendition digests are checked against the
historical NGA review logs. Curators still have to review family overlap
across collections and assign each cohort before evaluation. The
expanded run awaits human sign-off and available exact bytes.
[Private workflow](../../datasets/c2-3b/README.md#resumable-private-review-c23c)


## C2.4 execution readiness

The private handoff stages a digest-pinned approved cohort directly
into the offline scorer. It supports variable gallery sizes, bounded
larger JPEG/PNG renditions, source and stratum reporting, and
curator-confirmed natural variants and independent hard negatives.
Generated fixtures verified the path. The queue still contains 393
pending candidates. Expanded real-world evaluation awaits the
curator's approved bytes and role assignments.
[Private workflow](../../datasets/c2-3b/README.md#score-a-frozen-c24-development-cohort)
· [C2.4 evidence](../evidence/c2-4/README.md)

## C2.4b acquisition and execution

Execution reached 10,000 distinct research-eligible originals and five
native comparisons against the same frozen gallery. The collection-first
run added 9,779 NASA EPIC observations to the earlier 221 originals and
used 300 held-out evaluation negative families per cell. The gallery is
predominantly remote sensing. Independent human-approved acceptance and
production requirements remain separate. [Full-gallery evidence and replay](../evidence/c2-4b-bulk/README.md)

Maintainer-approved policy change, 2026-12-14; reviewed baseline `28a3fde340b2225cc8a5b9da19228f55a23f3608`. The 393 pending records are metadata leads, not eligible images. Do not rerun the NGA-only study or build more general tooling as a substitute for acquiring data.

1. Use the current [collection-first research admission policy](../datasets.md#dataset-assurance-tiers-maintainer-decision-2026-12-14). Prefer directly downloadable, already-curated non-person image collections with documented CC0/public-domain media eligibility and official manifests over catalog-by-catalog discovery. Import every eligible image from selected collections up to the 10,000-gallery target, retaining all suitable categories without artificial quotas. Reuse the previously admitted images if their exact bytes can be recovered; do not re-review them. Do not require individual agent contact sheets for authoritative eligible collections. Exclude actual rights/content exceptions, corrupt files and duplicate originals. Preserve source provenance and report actual data.
2. Reuse the existing research-only admission and scoring implementation. Make only the minimal adapter changes needed to accept authoritative curated collection manifests, validate bytes and preserve the separate schema. No new general-purpose framework or review tooling. Keep existing human-approved commands and their rejection of research-only records unchanged. Preserve decoder/resource boundaries. No generalized crawler, arbitrary URL fetcher, biometric processing, public endpoint or invented human-review flags.
3. Acquire **10,000 distinct newly research-eligible real-world indexed originals in C2.4b itself** (maintainer-directed target, 2026-12-14), prioritizing genuine photographs across diverse categories and official eligible sources. The existing 393 leads are a starting queue, not a cap. Extend discovery through the permitted sources in this plan when needed. Do not count historical NGA originals, metadata, duplicate works, controlled edits, synthetic fixtures or held-out negatives toward the 10,000. Use the collection-first eligibility evidence defined in docs/datasets.md, item identifiers and exact rendition hashes. Reuse authoritative family/group identifiers where present; exclude known duplicate originals and do not claim unresolved relationships as independent ground truth. No manual decision per image when reliable collection-level curation and its item manifest already establish eligibility. Prefer varied photography across available collections, but do not delay acquisition to meet artificial category quotas. Record actual counts, media-type mix and exclusions. Use resumable bounded acquisition/staging batches within existing per-batch limits (1 GiB reviewed input, 2 GiB rendered output, 1,000 assigned items, 512 query sources); retain the 8 GiB research memory limit and existing decoder limits. Measure free disk space before acquisition and maintain a documented aggregate storage budget; preserve exact screened renditions privately and avoid unnecessary derived-image retention. Freeze one globally deduplicated gallery of 10,000 eligible originals. Extend only the necessary offline manifest/streaming interface to feed the existing bounded 10,000-entry scoring helper from multiple verified batches; verify global family and digest uniqueness and actual index count. Do not relax existing human-approved staging/import contracts. The 10,000 research-only originals remain separate from the human-approved P0-C gate.
4. Freeze source-family-disjoint calibration and exploratory evaluation query panels before scoring, against the same full eligible gallery. Aim for at least 100 distinct evaluation positive families per mandatory transformation and at least 300 distinct held-out evaluation negative families (additional to gallery assets); reserve separate calibration families. Select across available source/subject strata and report shortfalls. Partition query execution into bounded batches of at most 512 source records; keep the gallery, operating points and metric definitions fixed across batches. Reconcile per-query results and unique families without treating repeated edits as independent samples. Do not present separate smaller gallery scores as a full-gallery comparison. Record actual natural-copy pairs only when rights and relationships are documented; otherwise report zero. Mark uncertain negatives/families unresolved and exclude. Maintain historical NGA evidence separately.
5. Actually execute a bounded comparison of pHash and Spatial Luma against the full frozen 10,000-original research gallery across the existing relevant transformation families, including ordinary, severe and geometric edits with matched negatives. If a documented blocker prevents the full target, run a clearly labeled eligible partial-gallery comparison without claiming full completion. Compare other native descriptors using the existing scorer when resources permit; ORB geometry comparison is conditional on a valid approved research input path and comparable scope. Freeze any luma acceptance calibration separately, or report raw-only. Preserve historical results, report per-source/stratum results, first-return errors, resource scope and sample limitations. No new descriptor family or production integration in this milestone.
6. Deliver a compact reproducible manifest, source evidence, actual staging/screening and scoring counts, raw metrics, commands and focused tests. Keep images and private review evidence out of Git. Use dataset-engineering, benchmark-integrity, computer-vision-research and scientific-research as needed, with release-verification at handoff. If a source is inaccessible or lacks sufficient eligibility evidence, use another authorized curated collection; do not bypass access restrictions. Prioritize actual dataset bytes and benchmark over additional planning. Report precise blockers and complete any eligible subset.

**Acceptance:** C2.4b full completion requires 10,000 distinct newly eligible real-world indexed originals and executed pHash/Luma comparisons against that same frozen gallery. Report actual diversity, query-panel sizes and quality separately. Smaller eligible galleries are partial progress (size gate FAIL/BLOCKED as applicable), not completion. Do not stop merely because an intermediate 100- or 300-image batch succeeds. Stop on completed scope or a concrete rights, screening, access, storage, resource or execution blocker; publish truthful progress and resumable state. Metadata-only discovery, synthetic tests, or another NGA-only run do not satisfy acquisition/evaluation. Report acquisition, admission, cohort freeze, evaluation and quality separately. Human-approved final validation and production remain BLOCKED until their original gates are met. Stop before C2.5, main merge, release or public deployment.
