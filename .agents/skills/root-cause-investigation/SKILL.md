---
name: root-cause-investigation
description: "Diagnose a bug, failing test, crash or CI regression before patching; isolate the cause with reproducible evidence."
---

# Root Cause Investigation

1. Record expected versus actual behavior, revision, failing command, environment and smallest input. Preserve relevant logs without credentials or image bytes.
2. Reproduce against the current baseline. If blocked, distinguish code, environment, dependency, resource and infrastructure hypotheses. Inspect earlier successful runs only as historical evidence.
3. Trace the failing path and form a falsifiable hypothesis. Change one variable at a time; use bounded instrumentation. For asynchronous failures record the causal sequence, not just timestamps.
4. Demonstrate the failure before the fix where feasible. Make the smallest causal change when implementation is requested; do not weaken assertions, disable parser or browser sandboxes, remove auth, inflate limits or suppress errors merely to pass CI.
5. Run the targeted regression and relevant adjacent tests. Remove diagnostic noise. If the hypothesis is disproved, reassess rather than stack speculative patches.

Report the reproducer, hypothesis, evidence, root cause (or unresolved uncertainty), change and fresh verification results. Never claim a CI fix based only on a local run.
