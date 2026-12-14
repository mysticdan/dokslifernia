---
name: performance-engineering
description: "Diagnose measured Rust/Linux latency, throughput, CPU, memory, I/O or PostgreSQL bottlenecks; optimize or scale within constraints."
---

# Performance Engineering

Read PLAN.md, docs/benchmarks.md and selected milestone. Preserve native Rust/PostgreSQL, CPU-first budget, correctness, security, durability and result semantics.

1. Define workload, baseline, target, limits, timing scope and correctness constraints. Record revision, build, CPU/features, actual quotas and input mix; separate cold/warm, micro/end-to-end and offline/service measurements.
2. Measure before modifying. Identify actual bottleneck using utilization, saturation, errors and relevant CPU/wait, allocation, I/O or SQL evidence. Reuse existing harnesses and permitted unprivileged tools. Read [profiling guide](references/profiling-guide.md) when needed; unavailable counters are NOT AVAILABLE.
3. Rank changes by measured contribution. Prefer work avoidance, algorithms, allocations/copies and locality before speculative SIMD/compiler tuning or infrastructure. Preserve portable CPU fallback and feature checks; justify unsafe changes separately.
4. Change one bounded factor where practical. Repeat matched A/B runs; interleave when feasible. Record noise, overhead, failures, resource/tail/throughput metrics and correctness regressions. No hidden workload reductions or weakened controls.
5. Retain only meaningful evidence-supported gains. Reject changes within noise or with unacceptable regressions. No production capacity extrapolation. STOP at target, rejected change or precise blocker.

Use benchmark-integrity for comparisons; numerical-correctness for changed math; complexity-reduction for unnecessary work. REPORT bottleneck, commands, baseline/candidate raw results, uncertainty, correctness, costs and decision. No unauthorized elevation, host tuning, installation or external load.
