# Native Rust/Linux profiling guide

Read only for a measured performance problem. Use disposable local workloads, existing approved non-person fixtures or synthetic controls. Check tools and permissions first; no global sysctl changes, privileged profiling, disabled sandbox, host-wide cache dropping or production workload changes. Missing counters are NOT AVAILABLE.

## Identify the limiting layer
| Layer | Questions | Available-tool examples |
| --- | --- | --- |
| Workload/service | Offered vs completed rate, queue wait, error and rejection counts, latency distribution, concurrency, warmup | Existing loopback benchmark and load harness; application timing spans |
| CPU and scheduler | CPU time vs wall time, utilization/throttling, runnable/waiting threads, page faults, context switches | Process/cgroup statistics; permitted perf stat or sampling profiles |
| Memory | Process RSS vs cgroup totals, allocation rate, working set, cache/TLB behavior, paging | Existing resource harness, local allocation profiler if available, supported PMU counters |
| I/O and database | Buffer/cache activity, query plan, rows/loops, lock or pool waits, I/O latency and queue | PostgreSQL EXPLAIN, EXPLAIN (ANALYZE, BUFFERS) only on disposable authorized workloads; process I/O statistics |
| Code generation | Hot functions, redundant calls, branches, memory access layout, vectorization | Rust release profile, existing symbolized build, compiler remarks or disassembly when relevant |

Use utilization, saturation and errors as a starting checklist, not a substitute for profiling. Differentiate CPU-bound from waiting workloads. Interpret counters for the actual processor and event definitions; multiplexing and VM availability can limit accuracy. A flame graph shows sampled cost, not proof of causality. Profile separately from uninstrumented benchmark runs if instrumentation perturbs performance. EXPLAIN ANALYZE executes the statement; use only approved test data and avoid state-changing statements unless specifically scoped.

## Measurement and optimization
- Record toolchain, flags, hardware/ISA, CPU quota and throttling, memory limits, cache state, database statistics and input mix. Use the same timing boundary and workload. Include errors, timeouts, and offered/completed rates; never hide saturation by reporting only successful fast requests.
- Start with a small repeated pilot to identify important variation across runs/processes/builds. Interleave A/B when practical and budget repetitions according to noise and minimum useful effect. Report distribution, sample count and appropriate uncertainty. Do not treat correlated requests as independent runs or claim precise p99 from tiny samples.
- Separate decode, descriptor extraction, retrieval, SQL, IPC and end-to-end scopes. For the historical C2.3b pilot, pHash includes core inspection while candidate extraction is narrower; the local comparison is not equal-responsibility service evidence.
- Prioritize algorithmic cost and work avoidance, then allocation and memory layout, then compiler/code generation as evidence warrants. Measure LTO/PGO, SIMD and parallelism rather than assuming gains. Keep generic CPU fallback, portable release profile, numerical and security invariants; no new mandatory GPU or framework. Do not alter database durability, sandbox restrictions, authorization or retention to gain speed.
- Account for payload versus allocation/database/index overhead and process vs aggregate memory. Scaling claims require measured workloads and sizes; synthetic scaling is not external dataset acceptance. Preserve all release gates.

References reviewed 2026-12-14:
- [Brendan Gregg: USE method](https://www.brendangregg.com/usemethod.html) — resource diagnosis.
- [Rust Performance Book: profiling](https://nnethercote.github.io/perf-book/profiling.html), [benchmarking](https://nnethercote.github.io/perf-book/benchmarking.html), [build configuration](https://nnethercote.github.io/perf-book/build-configuration.html).
- [Kalibera and Jones, Rigorous Benchmarking in Reasonable Time (2013)](https://kar.kent.ac.uk/33611/) — abstract-level review of repetition design and uncertainty, not a reproduced paper.
- [PostgreSQL 16: Using EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html) and [EXPLAIN command](https://www.postgresql.org/docs/16/sql-explain.html) — distinguish plan estimates from executed measurements.
