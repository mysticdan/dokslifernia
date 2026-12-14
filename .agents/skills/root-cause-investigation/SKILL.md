---
name: root-cause-investigation
description: "Diagnose a bug, crash, failing test or CI regression with causal evidence before patching."
---

# Root Cause Investigation

1. Record expected/actual behavior, revision, failing command, environment and minimal input. Scrub logs of secrets/image bytes.
2. Reproduce current failure. If blocked, distinguish code, environment, dependency, resource and infrastructure hypotheses; prior success is historical.
3. Trace failing path; test a falsifiable hypothesis one variable at a time with bounded instrumentation. For async issues record causal order.
4. Demonstrate failure before fix where feasible. If implementation requested, make smallest causal change. Never weaken assertions, isolation/auth, limits or error handling to obtain green CI.
5. Run targeted and relevant adjacent regressions; remove diagnostic noise. If hypothesis disproved, reassess instead of stacking speculative patches.

REPORT reproducer, hypothesis, evidence, root cause or uncertainty, change and fresh checks. No CI-fix claim from local results alone. STOP when verified or concretely blocked.
