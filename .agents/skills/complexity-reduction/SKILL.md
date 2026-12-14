---
name: complexity-reduction
description: "Remove measured unnecessary code, dependencies, abstractions and resource costs; preserve behavior and security."
---

# Complexity Reduction

1. Establish scope, public/CLI/SQL contracts and baseline. Inspect manifests, lockfile, features, scripts and frontend as relevant; use cargo tree --locked when useful.
2. Verify actual use before removal: dynamic/configuration paths, migrations, feature gates, tests and maintenance. Identify dead code, duplicate abstractions, unused dependencies/assets or avoidable allocations, copies and I/O.
3. Prefer deletion or existing primitives. Preserve isolation, credentials, authorization, retention, fencing, recovery and real tests. No dependency-count optimization or new framework without evidence.
4. Retain linear search until measured limits justify ANN; retain Askama/local HTMX, no React/Vercel/Node requirement.
5. Make small reversible authorized changes; compare locked builds, relevant regressions, matched metrics and PLAN.md compressed JS/CSS budgets.

REPORT removed items, rationale, before/after evidence, preserved contracts and residual risks. If no justified reduction, recommend no change. No unrelated refactor.
