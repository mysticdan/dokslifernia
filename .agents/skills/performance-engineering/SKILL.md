---
name: performance-engineering
description: "Diagnose and improve measured latency, throughput, CPU, memory, allocation, I/O or database bottlenecks in native Rust/Linux workloads. Use for profiling, optimization and scaling, not unmeasured cleanup or routine testing."
---

# Performance engineering

Read PLAN.md, docs/benchmarks.md and the selected production/research milestone. Preserve native Rust/PostgreSQL, existing CPU-first resource constraints, security boundaries, numerical correctness and result semantics. Use benchmark-integrity for matched measurements, complexity-reduction for unnecessary work, numerical-correctness for changed arithmetic.

1. Specify workload, scope, current baseline, target, quality/correctness constraints and resource budget. Separate microbenchmarks from end-to-end latency, cold from warm paths, and offline exhaustive retrieval from service throughput. Record revision, build profile, host/CPU features, actual quotas and workload shape.
2. Measure before editing. Locate bottlenecks using resource utilization, saturation and errors plus appropriate on-CPU/off-CPU, allocation, I/O or SQL evidence. Start with existing harnesses and available unprivileged tooling; consult [profiling guide](references/profiling-guide.md) only when needed. Do not assume the slowest-looking loop is the limiting resource.
3. Rank candidate changes by measured contribution and expected benefit. Prefer avoiding work, allocations and copies, locality and suitable algorithms before speculative SIMD, compiler tuning or new infrastructure. Preserve portable fallback and CPU feature checks; do not enable unsupported instructions or unsafe optimizations without a separately justified correctness review.
4. Change one bounded factor when feasible. Compare baseline and candidate using identical data, work, build configuration except the intended factor, limits and measurement boundaries. Interleave repeated runs where practical; record noise, failures and profiling overhead. Measure throughput/tails and memory as relevant; include quality and correctness regressions. No hidden workload reductions or security-control removal to improve numbers.
5. Keep a change only if evidence supports a meaningful improvement within scope. If gains are within noise or worsen correctness, revert/reject or report the tradeoff. Do not extrapolate local pilot or microbenchmark results into production capacity; stop on missing prerequisites instead of repeatedly retrying.

Deliver bottleneck evidence, baseline/candidate raw measurements with uncertainty, commands and environment, correctness verification, resource tradeoffs and retain/reject/defer decision. No elevated permissions, host-wide tuning, dependency installation or external load generation without explicit authorization.
