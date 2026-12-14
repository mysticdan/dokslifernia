---
name: numerical-correctness
description: "Implement or review mathematical kernels, transforms, normalization, quantization, distances and numerical optimizations with independent correctness tests. Not for ordinary formatting or non-numerical changes."
---

# Numerical correctness

Read the method contract and relevant implementation/test entry points before editing. For visual descriptors use the scoped approved fixtures and generated tiny arrays. Keep experimental code outside the production path unless explicitly authorized.

1. Specify shape/domain constraints, units, coordinate/channel order, transform convention, coefficient layout, normalization, boundary handling, rounding, output range, distance direction and invalid/degenerate behavior. Derive intermediate bounds from admitted inputs, including accumulators, squared norms and casts. Avoid relying on debug-only overflow checks.
2. Build an independent simple oracle or hand-derived exact examples before trusting implementation-generated goldens. Check small structured arrays, constants, impulses/ramps where applicable, extrema, invalid shapes, zero norm and non-finite values. Use exact comparisons for exact integer contracts; choose justified absolute/relative tolerances for approximate math before seeing outcomes.
3. Test applicable invariants (e.g. symmetry, nonnegative distance, identity, layout, scaling or reconstruction under the stated convention). Do not assert invariance the method does not promise. Check quantization error and decisions near ties/cutoffs when relevant; distinguish numerical ties from semantic ambiguity.
4. Compare optimized and reference paths on deterministic generated fixtures and the existing bounded inputs. Record seeds, compiler/profile, architecture, rounding and reproducibility scope. Run the actual example/target tests; workspace tests alone may omit examples. Use existing dependencies; no new numerical framework just to test a small kernel.
5. Preserve failure behavior and eligibility. Do not widen tolerances, remove guards or change expected values merely to pass tests. If a mathematical assumption is violated, fix or report it before interpreting quality or speed results.

Deliver the convention, arithmetic bounds, independent oracle, applicable properties, test commands/results and remaining numerical limitations. Numerical correctness does not imply retrieval accuracy, production readiness or provenance truth. Use benchmark-integrity for empirical quality/performance.
