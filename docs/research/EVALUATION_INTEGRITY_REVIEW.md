# C2.2c evaluation integrity and quality-matched baseline

**Reviewed baseline** `7a2b1fd560d4b230e8bb8c9e004a76da407cf12b` on `feat/dokslifernia-mvp`.

**Decision.** Keep the existing SHA-256/pHash decision at Hamming distance 5.
The paired NGA extreme queries put the target in the cutoff-free top ten
100/100 times in each historical development split. Distance 5 returned it
48/100 times in tuning and 40/100 in historical validation. Distance 8
reached the 80/100 development recall objective in both splits and exceeded
the 1% observed negative-hit screen in both. It also added incorrect first
assignments. Shared-template and equal-raster fixtures expose risks outside
the single NGA stratum. Review decision and abstention evidence before
selecting a C2.3 candidate. [Research plan](../IMAGE_COPY_RESEARCH_PLAN.md)

## Data and protocol

The gallery contains the same 1,000 individually reviewed public-domain
non-person NGA vessels from the [historical pilot](../datasets.md#nga-external-benchmark-review).
The held-out negatives were checked against the gallery by object,
rendition, original SHA-256 and proxy work-group ID. Catalog object
IDs cannot establish that alternative views, related series or common
source families are independent. Both historical splits remain development
data. The run used the existing approvals, locally staged digest-verified
bytes and generated geometry. Image bytes stayed in local staging.

| Development set | Gallery | Positive sources | Negative sources | First-pass rows |
| --- | ---: | ---: | ---: | ---: |
| NGA tuning | Shared 1,000 | 100 | 95 | 975 |
| NGA historical validation | Shared 1,000 | 100 | 96 | 980 |
| Generated flat fills | 6 of 14 | 6 | 6 | 60 |
| Generated shared template | 6 of 14 | 6 | 6 | 60 |
| Generated collision pair | 2 of 14 | 2 | 0 | 10 |

For each source, score the original bytes and a two-by-two grid of
orientation-normalized original dimensions or a 32 × 32 bounding box
with Triangle filtering, crossed with lossless PNG or JPEG quality 20.
The lossless original-size cell gives a byte-distinct canonical RGB
control. Matching the transform and encoder settings controls the imposed
degradation. Residual variation in source dimensions, contrast, detail and
prior JPEG history remains. The historical pilot positives and negatives
are drawn from the same reviewed stratum.

The primary operating point is the existing cutoff 5 and 50-result cap.
The predeclared diagnostic points are 0, 2, 8, and 12 under the same cap.
Cutoff-free results retain 100 eligible ranks, with exact SHA-256 matches
first and ascending digest order for equal scores. The manifest labels
decoded-raster equivalence across distinct sampled sources within a cell
before scoring. It excludes the 800 gallery-only works from that
equivalence check. A tied score, several accepted candidates and a known
shared raster describe different uncertainties. The latter makes visual
attribution to one source underdetermined. Exact SHA-256 proves byte
identity. A perceptual candidate, an observation timestamp and offline
C2PA status provide different evidence about a file or source. Factual
authenticity remains undetermined. [Frozen protocol and replay commands](../../scripts/copy-research/README.md#c22c-quality-matched-baseline)

## Acceptance, ranking and abstention

Counts use all requested queries per group. Any returned hit on a
negative is a false hit. Positive Recall@k measures target inclusion.
A wrong first assignment counts an accepted positive with a different
work first, including those that still retrieve the target. An empty
eligible ranking, an eligible ranking with all hits above the distance
cutoff, and an operational error are counted separately. Conditional
first-result error uses the sum of false-hit negatives and wrong-first
positives divided by the number of accepted queries in the stated mix.
That diagnostic treats the first candidate as a decision and depends
on prevalence. The app reports candidates as visual evidence.

| Query cell at distance 5 | Tuning Recall@1/10/100 of 100 | Validation Recall@1/10/100 of 100 | Tuning false hits of 95 | Validation false hits of 96 |
| --- | ---: | ---: | ---: | ---: |
| Original bytes | 100/100/100 | 100/100/100 | 0 | 0 |
| Full-size PNG | 100/100/100 | 100/100/100 | 0 | 0 |
| Full-size JPEG 20 | 95/95/95 | 94/94/94 | 0 | 0 |
| 32-pixel PNG | 100/100/100 | 100/100/100 | 0 | 0 |
| 32-pixel JPEG 20 | 48/48/48 | 40/40/40 | 0 | 0 |

All 1,955 NGA rows had an eligible query, a nonempty raw rank list and
zero query errors. At cutoff 5 every positive miss was an empty
post-cutoff return, and every accepted positive was correct at rank one.
There were 52 and 60 extreme positive abstentions (tuning and historical
validation), no accepted extreme ties, and zero known raster collisions
across the tested NGA source IDs. Pairing by work, relative to full-size
PNG, JPEG 20 lost 5 and 6 targets at original size and 52 and 60 at tiny
size. The tiny PNG lost zero. This ties the observed loss to the
interaction of downsampling and JPEG quantization on this pilot. It
leaves other resamplers, quality levels, sequential encodes and
degradation families unmeasured.

| Extreme point | Tuning R@1/10/100 | Tuning false hits / 95 | Tuning wrong first of 100 | Validation R@1/10/100 | Validation false hits / 96 | Validation wrong first of 100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 3/3/3 | 0 | 0 | 4/4/4 | 0 | 0 |
| 2 | 18/18/18 | 0 | 0 | 21/21/21 | 0 | 0 |
| **5** | **48/48/48** | **0** | **0** | **40/40/40** | **0** | **0** |
| 8 | 82/83/83 | 6 | 1 | 85/87/87 | 7 | 2 |
| 12 | 95/96/96 | 39 | 1 | 93/96/96 | 44 | 3 |
| No cutoff | 97/100/100 | 95 | 3 | 94/100/100 | 96 | 6 |

At distance 8 the original-byte negatives yielded 5/95 and 5/96
hits. Matched extreme negatives yielded 6/95 and 7/96, so the
historical negatives undercounted accepted hits in this cell. Distance
8 accepted multiple extreme candidates on 11 tuning and 6 validation
positives. The combined extreme first-result error among accepted
queries at distance 8 was 7/89 (7.9%) in tuning and 9/94 (9.6%) in
validation. At distance 5 those rates were 0/48 and 0/40, with coverage
of 48/195 and 40/196 over this positive/negative mix. The positive raw
top scores tied on six extreme queries per split. For example, at
distance 8 validation query `25857-extreme` ranked object `25858`
first at distance 6, tied with its target. Held-out validation negative
`19222-extreme` accepted object `23028` at distance 6.
[Per-cell operating points, candidate counts, margins and raw ranks](../evidence/c2-2c/README.md)

At the primary point, each 0/95 and 0/96 negative result has a one-sided
95% exact binomial upper bound of 3.10% and 3.07%, respectively,
conditional on independence. At distance 8 the matched extreme upper
bounds are 12.08% and 13.26%. Under the same independence assumption,
Wilson 95% intervals for extreme Recall@10 at distance 5 are 38.5–57.7%
in tuning and 30.9–49.8% in historical validation. The pilot is a curated
vessel stratum, its work groups are proxies, and each source recurs
across cells. The paired differences are descriptive work-level counts.
Pooling cells would overstate the sample size. Independent population
validation remains open.

### Generated controls

- All 6 flat exact controls survived perceptual ineligibility at distance
  5. The 24 edited flat positives and 30 flat negatives had empty raw
  rankings. The low-information guard abstains on these fixtures.
- The six held-out shared-template sources all returned unrelated
  candidates in every cell at distance 5. In the extreme cell all six
  positives returned a candidate, with 4/6 correct first and 6/6 within
  ten. Two had tied best scores, and all 12 positive and negative extreme
  queries returned multiple candidates. There were 8 first-result errors
  among 12 accepted in this constructed mix. The common template and
  tiny gallery make this a failure example with limited coverage.
- The two distinct collision originals produced identical decoded
  observations in both tiny cells and in full-size JPEG 20. Both
  originals led their own exact queries. In the extreme cell, both
  targets appeared among the accepted candidates for both queries and
  the same source led both tied results. That yields 2/2 Recall@10 and
  one wrong first assignment alongside two pre-labeled ambiguous
  observations. The full-size lossless rasters remained distinct, and
  pHash still tied their leading candidates. This separates descriptor
  ambiguity from loss of information in the input itself.

## Research recommendation

The paired data support retaining pHash as a retrieval baseline and
keeping distance 5 for production. At the measured points, loosening
the distance rule trades missed copies for more unrelated candidates.
The sample provides no ranking-recall justification for adding
infrastructure or a descriptor merely to recover extreme top-ten
candidates in this gallery.

For the next research decision, first define a source-attribution outcome
with explicit abstention and agree on a hard-negative development slice
with manually checked families and varied non-person strata. Use the
current ranks and known ambiguity controls as the comparator. Give
priority to distinguishing ambiguous candidate sets from credible single
matches and check whether any evidence beyond rank is needed for that
discrimination. Keep C2.3 subject to explicit maintainer approval and
reserve an untouched, family-disjoint, independently reviewed cohort
for C2.5 and the separate P0-C acceptance gate. The approved gallery is
still 1,000 of the required 10,000 external index assets.

## Timing, resource use and verification

The offline process ran sequentially on x86-64 AMD EPYC 9V74 with Rust
1.96.0, locked optimized binaries, image 0.25.10 and CPython 3.12.14.
The executor cgroup exposed two CPUs and an 8 GiB memory limit. The
first query followed index construction without a filesystem cache drop.
Warm repeats are fixed samples of 80 NGA and 90 generated queries.

| NGA timing boundary | p50 ms | p95 ms |
| --- | ---: | ---: |
| Offline first-pass extraction, 1,955 queries | 0.835 | 1.785 |
| Offline first-pass retrieval, same queries | 0.271 | 0.397 |
| Offline first-pass local wall time | 1.236 | 2.336 |
| Offline warm local wall time, 80 queries | 1.189 | 2.306 |
| Production SQL, tuning-cohort paired and original cells, 975 queries | 0.752 | 1.056 |
| Production SQL, validation-cohort paired and original cells, 980 queries | 0.772 | 1.094 |
| Authenticated loopback HTTP, historical tuning sample, 20 queries | 7.184 | 9.274 |
| Authenticated loopback HTTP, historical validation sample, 20 queries | 8.533 | 10.561 |

Offline extraction uses the existing core inspection helper with
digest-pinned approved and generated fixtures. Offline retrieval includes
Python Hamming comparison and sorting. Local time adds digest-checked
file I/O and helper IPC. SQL starts after the production isolated parser returns.
The HTTP samples cover the historical transform mix on loopback.
Matched-cell end-to-end and public-edge latency remain unmeasured.

The NGA offline index built in 1.136 s with 8,000 bytes of raw pHash
payload (eight per asset, plus in-memory digests, flags and Python
overhead). The full offline score, including both galleries, warm repeats
and historical replay, took 7.92 s wall. Linux reported 2.75 s CPU and
79,940 KiB peak RSS for the runner and 5.86 s CPU and 79,940 KiB maximum
child RSS for reaped children. The executor's CPU usage increased 7.85 s
over the sampled window. These counters have different accounting scopes.
The maximum sampled aggregate cgroup memory was 1,996,943,360 bytes.
The cgroup lifetime peak stayed at 2,927,824,896 bytes across the run
and includes prior build activity. There were no new cgroup OOM events.
Generated paired files occupied 330,528 bytes of encoded data. NGA
paired files occupied 58,851,088 bytes, in addition to the 28,664,338
bytes of approved originals. The fresh PostgreSQL 16.16 database
occupied 36,928,535 bytes. Its container was requested at one CPU
and 512 MiB, with the same shared 8 GiB and two-CPU limits visible
inside the container. Only executor-wide cgroup memory was observable.
[Run counters, timings and binary hashes](../evidence/c2-2c/README.md)

| Gate | Status | Scope and evidence |
| --- | --- | --- |
| Cohort and transform integrity | **PASS** | 1,191 approved originals checked by digest, 2,085 first-pass rows, 170 warm rows, zero per-query errors. The 200 paired extreme positive encodings matched the historical digests. |
| Historical baseline replay | **PASS** | All 1,991 archived first-pass SHA-256/pHash rank lists and eligibility flags reproduced. Historical evidence files remain frozen. |
| Production baseline parity | **PASS** | Fresh disposable PostgreSQL, two workers and the production isolated parser. All 1,955 quality and original NGA query results agreed with the offline ranker at cutoff 5. The original historical SQL/HTTP verifier observed no disagreement or metric failure. |
| C2.2c tests and evidence readback | **PASS** | Six focused Python tests, seven benchmark-gate tests, bundle and member checksums, and byte-for-byte reconstruction of the bundled summary. A post-freeze generated-byte mutation exited 1 with explicit errors in its first and warm requests and retained all 4,246 trial rows. |
| Locked Rust checks | **PASS** | `cargo fmt --all -- --check`, `cargo clippy --offline --locked --workspace --all-targets -- -D warnings`, `cargo test --offline --locked --workspace`, and workspace and example builds exited 0. All 30 tests passed with disposable PostgreSQL 16.16, two Cargo jobs and debug info disabled for the local dev and test builds. |
| Optimized parser and worker controls | **PASS** | `python3 scripts/security-regression.py <release-build-dir>` passed syscall denials, seccomp and resource controls, 110 decode or rejection cases, and worker trust, origin and redirect checks. |
| Extreme development objective | **FAIL** | The production cutoff fell short of 80/100 Recall@10. Distance 8 met recall and exceeded the 1% observed matched-negative screen. No tested point met both goals. |
| RustSec | **PASS** | Fresh advisory revision `9af89d8dc6de67777f9d58b78106c8add835ea2b` with `cargo-audit` 0.22.1. Zero reported vulnerabilities and three unmaintained transitive packages (`basic-toml`, `chrono` and `proc-macro-error`). |
| Frontend budgets | **PASS** | Existing static assets gzip to 16,979 bytes of JavaScript and 743 bytes of CSS (limits 50 KB and 20 KB). |
| P0-C external acceptance | **BLOCKED** | Both historical verifier runs exited 1 with the expected BLOCKED status. The 10,000-asset approval, independent family-disjoint validation, and at least 300 independently reviewed negative groups remain open. |
| Independent validation, capacity and public deployment | **NOT RUN** | C2.2c addresses an offline development evaluation. Public edge, multi-host durability, release packaging and independent final validation require their own scope and evidence. |

The first freeze check compared regenerated gallery entries in catalog
order against the archive's digest order and stopped before scoring.
The query manifests agreed byte for byte. Applying the existing digest
order before comparison reconciled the gallery. A readback scope check
also initially included the extracted historical bundle when checking
file types for the new bundle. Checking the new archive before historical
extraction passed, and checksums and summary reconstruction agreed.

Repository skills applied were `benchmark-integrity` for frozen
coverage, parity and conditional bounds, `evidence-driven-review` for
tracing the parser/SQL path and separating reachable ranking and decision
errors, `complexity-reduction` for reusing the fingerprint, codecs,
benchmark, and scan, `provenance-integrity-review` for approved input and
the boundaries of identity and source claims, `root-cause-investigation`
for the manifest-order discrepancy and range/cutoff diagnosis, and
`release-verification` for scoped tests, freshness, regression evidence
and publication checks.
