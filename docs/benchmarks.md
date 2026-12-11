# Reproducible benchmarks

Use a fresh database for each target size. Build the workspace and example
with the same profile. Start the server and two separately provisioned
workers, then generate a reviewed synthetic manifest and a held-out query
set. The generator creates 96 × 64 procedural geometry images. It uses no
third-party assets or biometric images. Its generated fixture images are
available under CC0. The source URLs are synthetic placeholders.

```sh
cargo build --locked --workspace
cargo build --locked -p dokslifernia-server --example benchmark
target/debug/examples/benchmark prepare /tmp/dokslifernia-1000 1000
target/debug/dokslifernia-server import /tmp/dokslifernia-1000/manifest.json
# Wait until all 1,000 jobs are completed. Measure with the same DATABASE_URL.
target/debug/examples/benchmark measure /tmp/dokslifernia-1000 1000
```

Repeat for 10,000 using a new directory and database. To scale an existing
synthetic index, the 10,000-item manifest includes the same first 1,000
entries and importing resumes idempotently. The database evaluator requires
an exact count of indexed digests before it starts. It measures 100 exact
copies, 100 downscaled and JPEG-recompressed copies, and 100 different
unindexed images from the same generator. It times the production search
function after decoding. For full HTTP latency, provide a dedicated test
account and its test password as `DOKSLIFERNIA_BENCH_USER` and
`DOKSLIFERNIA_BENCH_PASSWORD`. The default username is `benchmark`. Optionally
set `DOKSLIFERNIA_ORIGIN` and `DOKSLIFERNIA_BENCH_CA` for a private TLS test.

```sh
python3 scripts/benchmark-http.py /tmp/dokslifernia-10000
python3 scripts/parser-resources.py target/release/dokslifernia-parser 5000 4000
```

## Measurements, 2026-12-11

The Cloud executor had a four-CPU quota and 32 GiB memory limit. These
measurements used Rust 1.96.0 debug binaries, PostgreSQL 16, a loopback server
and two local worker processes. Sizes and latencies are from this run only.

| Index | Exact Recall@1 | Near Recall@10 | Held-out negatives with matches | Search p50 | Search p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1,000 synthetic assets | 100/100 | 100/100 | 0/100 | 1.23 ms | 2.51 ms |
| 10,000 synthetic assets, rerun after SQLx update | 100/100 | 100/100 | 0/100 | 6.70 ms | 9.81 ms |

At 10,000 assets, 48 sequential authenticated loopback HTTP investigations
measured 21.28 ms p50 and 88.50 ms p95. The same harness exercised an
authenticated HTMX report. A separate private HTTPS run with a loopback
proxy and verified test certificate measured 21.76 ms p50 and 37.71 ms p95.
An optimized server and parser build then measured 14.96 ms p50 and
28.25 ms p95 on the loopback HTTP harness, with the same 48 queries.
These runs were taken under different load.

Initial set ingestion took 15 seconds from import start. The additional
9,000 assets took 109 seconds with two competing workers. The 10,000-asset
database, including queue and audit history, used about 31 MB. An idle
server sample after the HTTP run measured 32,976 KiB RSS. A separate
1920 × 1080 synthetic PNG parser measurement used 23,484 KiB peak RSS
and 410 ms CPU in debug. At 5000 × 4000, the debug parser reached its
CPU limit and exited with SIGKILL. An optimized parser build verified the
same 20-megapixel PNG in 533 ms wall time, using 506 ms CPU and 65,432 KiB
peak RSS. The fixture results do not establish accuracy on
an external licensed dataset or resource use under an 8 GiB system cap.
