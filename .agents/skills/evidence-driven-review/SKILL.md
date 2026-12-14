---
name: evidence-driven-review
description: "Review repository code or a diff for actionable correctness defects; verify evidence and avoid speculative findings."
---

# Evidence Driven Review

1. Pin scope/revision, diff, contracts and affected callers. Prioritize trust boundaries and irreversible state changes; docs express intent, not proof.
2. Inspect relevant entry points, data/state flow, transaction, error and cancellation paths. Compare implementation with documented invariants and existing defensive tests.
3. Disconfirm candidate findings using validation, constraints, locks, middleware and downstream behavior. Distinguish confirmed defects from suspicion. Use existing safe local regression checks when feasible; no live targets.
4. Prioritize material impact, group duplicates and check affected unchanged code. No style-as-bug findings, unapproved edits or publication in review-only mode. No full-audit claim after sampling.

REPORT severity, confidence, file:line, violated contract, impact, evidence and minimal remediation per confirmed finding; separate uncertainties, revision, scope, commands/results and untested areas. If no actionable finding, state that within scope, not that the system is secure. Load only relevant domain skills.
