---
name: benchmark-integrity
description: "Review or run reproducible search-quality, latency, resource and dataset acceptance benchmarks; detect leakage, misleading statistics and invalid comparisons."
---

# Benchmark Integrity

Read PLAN.md, docs/benchmarks.md, docs/datasets.md, docs/testing.md and scripts/verify-benchmarks.py. Use reviewed non-person sources and synthetic fixtures only as authorized; do not expand dataset scope or download arbitrary content.
1. Define revision, locked toolchain, build profile, hardware/cgroup limits, database state, dataset manifest/digests, sample sizes, warmup, concurrency, timings and requested acceptance gate. Use fresh databases and distinct result paths where documented.
2. Check exact and near positive construction, negatives held out from index, duplicates, threshold tuning separated from validation, fingerprint version and query mix. Report counts and denominators, Recall@1/10, observed false-match fraction, p50/p95, CPU and peak memory. Distinguish search-only from end-to-end latency and compressed assets.
3. Verify harness checks correct index size, catches failures and uses production search paths. Run python3 scripts/test-benchmark-gates.py for gate logic; use the documented deployment/benchmark commands for actual measurements when authorized and feasible.
4. Compare like for like; report historical values as historical, and separate synthetic fixtures from reviewed external datasets. Zero errors in 96 negatives does not demonstrate a population false-match rate below 1%; state sample uncertainty (e.g. exact one-sided binomial upper bound under independent sampling when justified).
5. Do not tune on the final holdout, omit failed requests or silently increase limits. External 10,000-image acceptance, public-edge behavior and multi-host scaling require their own evidence.

Report dataset identity/rights, revision, commands, environment, raw counts, metric definitions, artifact paths and PASS/FAIL/BLOCKED per applicable gate. Never fabricate or extrapolate measurements as verified.
