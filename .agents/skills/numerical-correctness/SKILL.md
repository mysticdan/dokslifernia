---
name: numerical-correctness
description: "Implement or review mathematical kernels, transforms, quantization, distances and numerical optimizations using independent tests."
---

# Numerical Correctness

Read method contract and relevant target/tests. Use approved fixtures and generated arrays; keep experimental code out of production unless authorized.

1. Specify shape/domain, units, coordinates/channels, convention/layout, normalization, boundaries, rounding, output range, distance direction and invalid/degenerate behavior. Derive intermediate bounds (accumulators, norms, casts); never rely on debug overflow checks.
2. Establish an independent simple oracle or hand-derived exact examples. Cover constants, impulses/ramps, structured arrays, extrema, invalid shapes, zero norm and non-finite values as applicable. Predefine justified absolute/relative tolerances; exact integer contracts use exact comparisons.
3. Check promised invariants (symmetry, nonnegative distance, identity, layout, scaling/reconstruction as applicable), quantization error and near-cutoff/tie behavior. Do not invent invariance. Numerical ties are not semantic ambiguity.
4. Compare optimized/reference paths using deterministic fixtures. Record seeds, compiler/profile, architecture, rounding and reproducibility scope. Run actual example/target tests; workspace tests may omit them. Reuse dependencies.
5. Preserve eligibility/failure behavior. MUST NOT relax tolerances, guards or expectations merely to pass. Resolve or report mathematical mismatch before interpreting performance/quality.

REPORT convention, bounds, oracle, properties, test commands/results and limitations. Numerical correctness is not retrieval accuracy or release readiness. Use benchmark-integrity for measurements.
