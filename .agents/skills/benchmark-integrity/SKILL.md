---
name: benchmark-integrity
description: "Run or review reproducible quality, latency and resource benchmarks; validate cohorts, comparisons and acceptance gates."
---

# Benchmark Integrity

Read applicable PLAN.md, benchmarks, datasets and testing contracts plus scripts/verify-benchmarks.py. Use only tier-eligible authorized non-person data or synthetic fixtures; research-only eligibility is not human approval.

1. Freeze revision, locked toolchain, profile, actual CPU/memory limits, database, manifest/digests, cohorts, query mix, concurrency, warmup and timing boundaries. Use fresh DB/result paths where required.
2. Verify exact/near labels, held-out negatives, duplicate families, tuning/validation separation, fingerprint version, actual index size and failure accounting. Never tune on final holdout.
3. Run existing harness and python3 scripts/test-benchmark-gates.py when relevant. Distinguish production paths from offline experiments and search from end-to-end latency.
4. Compare matched conditions. Report raw denominators, Recall@1/10 (and @100 where applicable), false-match fraction, p50/p95, CPU, peak memory, failures and uncertainty. Zero of 96 negatives does not establish a population rate <=1%. Use exact one-sided bounds only with defensible sampling assumptions.
5. Keep synthetic, research-only, human-approved external and historical results separate. Do not omit errors, inflate limits, infer external 10k acceptance from synthetic data or extrapolate local results to public/multi-host capacity.

REPORT revision, rights/manifest, commands, environment, raw evidence, metric definitions and each gate status. STOP after scoped verification or explicit blocker; no invented measurements.
