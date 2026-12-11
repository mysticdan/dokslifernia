---
name: complexity-reduction
description: "Find and safely remove unnecessary code, dependencies, abstractions or resource costs without weakening documented behavior and security gates."
---

# Complexity Reduction

1. Establish scope, existing behavior, public/CLI/SQL contracts and baseline metrics. Inspect Cargo.toml, Cargo.lock, feature graph, scripts, frontend assets and relevant docs. Use cargo tree --locked where useful.
2. Identify measurable cost: unused features, dead paths, duplicate abstractions, avoidable allocations, excessive process/network/DB work, unused frontend assets. Check dynamic/configuration use, migrations, feature gates, test and maintenance entry points before removal.
3. Prefer deletion or simpler existing primitives. Preserve sandboxing, credential separation, deny-by-default authorization, retention constraints, queue fencing, recovery and test coverage. Do not replace real tests with mocks to lower cost; do not remove dependencies solely by count or add a framework without evidence.
4. For search, retain linear scan unless measured limits justify ANN; for UI, preserve Askama/local HTMX and native browser features; no React, Vercel or Node requirement.
5. When changes are authorized, make small reversible edits; compare locked builds, targeted regressions and relevant measurements on matched fixtures and environment. Check compressed JS/CSS sizes against PLAN.md.

Report removed items and rationale, before/after metrics with methods, behavior preserved, tradeoffs and remaining risks. If reduction cannot be substantiated, recommend no change. No unrelated refactor.
