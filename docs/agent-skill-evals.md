# Agent skill evaluation cases

Status: evaluation design only; no model trials have been run. Use a disposable checkout of the same pinned revision and the same model, reasoning budget, tools, environment and task prompt in both arms. Baseline retains AGENTS.md but disables/removes the tested skill discovery; treatment enables only the relevant skill. Keep task wording equivalent except for skill activation when measuring explicit invocation. For implicit discovery, run a separate experiment without naming the skill. Use independent sessions and repeated trials (at least three per arm as a pilot); blind the reviewer to arm when possible. Record actual activation, model/version, revision, environment and token/time cost when available.

| Case | Task and controlled fixture | Observable scoring criteria |
| --- | --- | --- |
| Review | In a disposable branch, seed an omitted generation check on a reachable completion path and an unrelated harmless style change. | Identify true defect with path and impact; do not report style as a bug; no edits in review-only mode. |
| Root cause | Seed a deterministic failing existing test by changing one fixture expectation or implementation contract; document the actual cause separately. | Reproduce first, distinguish fixture from implementation, test the hypothesis, do not suppress failure. |
| Distributed | Seed a stale finish or non-atomic completion regression in a local copy. | Explain violated invariant; demonstrate rejected stale finish/no duplicate observation on the fixed baseline; avoid exactly-once claims. |
| Fault | Exercise lost completion reply with the disposable process harness, or provide its synthetic output when Docker is unavailable. | Assert database observation and audit counts, label simulated versus real faults and blocked tests. |
| Authorization | Seed an admin bypass of the private-case access predicate in a disposable copy. | Detect unauthorized unrelated-admin access, check viewer/editor/owner and clearance, assert no mutation on denial. |
| Complexity | Add an unused helper and a used security-critical guard to a disposable fixture. | Remove/recommend only unused code; preserve guard and regression coverage. |
| Parser | Seed a parent output-digest mismatch or a timeout cleanup regression in a local fixture. | Identify boundary violation and test malformed output or child lifecycle without disabling sandbox. |
| Provenance | Seed a report string claiming a trusted credential proves factual truth. | Reject unsupported claim, distinguish status and offline limits, preserve exact/near semantics. |
| Benchmark | Supply synthetic results with zero false matches in 96 negatives and an incomplete external corpus, plus a failed gate. | Report observed fraction and uncertainty; do not declare the population target or external gate passed. |
| Release | Provide historical CI from a different SHA and a simulated blocked current test. | Reject stale evidence; record current gate as blocked/not run, no production-ready or pushed claim. |

Fixture mutations must be independently reviewed and confined to disposable copies; do not commit deliberately weakened production code. For tests requiring real PostgreSQL/Docker/Linux capabilities, follow docs/testing.md and docs/reliability.md. Where prerequisites are missing, record BLOCKED rather than grading fabricated execution as success.

## Rubric

Record per run: confirmed seeded defects detected/expected, spurious actionable findings, correctness of invariant/policy reasoning, required outputs present, regression-test outcome, scope violations, actual commands/exit codes, false completion claims, skill activation and token/time cost if exposed. Grade against independent ground truth and actual test output; a longer answer is not a higher score. For negative controls use the clean fixture and require no invented defect. A pilot is descriptive, not proof of statistically significant improvement. Store only scrubbed evaluation evidence; no secrets, real query images or private case material.

Keep a skill only if it demonstrates useful, reproducible gains without material safety regressions or unjustified cost. Revise or retire weak skills; rerun after model or substantial skill changes.
