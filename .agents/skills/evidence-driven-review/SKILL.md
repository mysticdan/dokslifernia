---
name: evidence-driven-review
description: "Review repository code or a diff for actionable correctness and security defects; trace reachable paths and challenge candidate findings."
---

# Evidence Driven Review

## Workflow
1. Establish the requested scope, baseline revision, changed files, relevant contracts and affected callers. For a full review, prioritize trust boundaries and irreversible state changes. Read AGENTS.md and relevant docs; treat them as intended behavior, not proof.
2. Trace entry points, data flow, state transitions, transaction boundaries, error and cancellation paths. Identify actual invariants and the actor or environmental conditions needed to violate them.
3. For each candidate, inspect all relevant validation, database constraints, locks, middleware and downstream consumers. Try to disprove the finding. Check whether the existing tests actually exercise the path.
4. Reproduce with a minimal local test when safe and feasible; otherwise distinguish static proof from an unverified suspicion. Do not run against live systems or modify code in review-only mode.
5. Prioritize material user impact over style. Review changed behavior and affected unchanged paths; do not claim a full audit after sampling.

## Report
For each confirmed finding: severity, confidence, file:line range, violated contract, reachable trigger, impact, evidence and minimal remediation. Group duplicates; separate unverified candidates and limitations. Record revision, scope, commands, exit results and untested areas. If nothing actionable is established, say so within scope, not that the system is secure.

Use specialized skills only for relevant boundaries; no automatic patching or publication in review-only mode.
