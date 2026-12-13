# C2.2c numeric development evidence

[Evaluation review](../../research/EVALUATION_INTEGRITY_REVIEW.md) and
[commands for a fresh replay](../../../scripts/copy-research/README.md#c22c-quality-matched-baseline).

`results.tar.gz` contains the versioned plan and generated-input
digests, 4,246 ranked rows or repeats, the per-cell summary, binary
and source hashes, cgroup counters, and the disposable SQL replay.
The archived historical C2.1 and C2.2 results are stored separately.
This bundle carries approved-item identifiers and numeric measurements.
Raw images, model weights, database files and credentials stay outside Git.

| Member | Contents |
| --- | --- |
| `results/plan.json` | Gallery, query paths and encoded and decoded digests, dimensions, ground truth, quality cells, source groups and pre-scoring ambiguity labels |
| `nga/quality*.json`, `generated/quality.json` | Rust generation snapshots and the two query manifests consumed by the SQL replay |
| `results/{nga,generated}.jsonl.gz` | Cutoff-free eligibility, ranks, score ties, durations and error fields by query/trial |
| `results/run.json` | Environment, scope, source and artifact digests, CPU, RSS and cgroup counters |
| `results/summary.json` | Per-cell coverage, recall, false hits, accepted counts, margins, paired differences, exact bounds and SQL agreement |
| `production/` | Matched SQL rows, historical SQL/HTTP controls, verifier verdicts, binary hashes and database details |
| `rustsec.json` | Locked audit against the advisory revision in the review |

The plan SHA-256 is
`f4bf4f31903b6b91e02b78db9cc92cab54b40d0650d3a990216417314b575de1`.
The optimized benchmark SHA-256 is
`dd7c1b6210669e8ca2a3cd86baf59b1ed6ac5259f55a942489d9c0e70ebae6ff`.
The checkout head in the run metadata is the reviewed baseline. The
source hashes bind the research worktree used for the measurement,
including the example and reporting code committed with this bundle.

Each raw rank is a zero-based gallery index followed by its score.
Raw positions beyond 100 are censored. `None` in the summary denotes
the cutoff-free ranking. Candidate histograms include empty successful
results and exclude operational errors, which are counted separately.
Timing arrays are p50/p95 in milliseconds.

Recount the published evidence from the repository root with CPython,
without staging images or starting the application.

```bash
set -euo pipefail
stage=$(mktemp -d)
mkdir "$stage/archive"
for version in c2-1 c2-2c; do
  (cd "docs/evidence/$version" && sha256sum -c results.sha256)
done
tar -xzf docs/evidence/c2-2c/results.tar.gz -C "$stage"
(cd "$stage" && sha256sum -c --quiet MEMBERS.sha256)
tar -xzf docs/evidence/c2-1/results.tar.gz -C "$stage/archive"
(cd "$stage/archive" && sha256sum -c --quiet MEMBERS.sha256)
mv "$stage/results/summary.json" "$stage/published-summary.json"
python3 scripts/copy-research/quality.py summarize "$stage" "$stage/results" \
  --production "$stage/production"
cmp "$stage/published-summary.json" "$stage/results/summary.json"
```
