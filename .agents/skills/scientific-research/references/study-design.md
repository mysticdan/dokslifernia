# Study design reference

Read only for substantive literature synthesis or study design.

## Evidence review
- Record question, search date, venues/databases, search terms, inclusion/exclusion rationale, and accessible evidence. Keep paper identifiers, version and direct links; distinguish a paper's measured claim from its authors' interpretation and our extrapolation.
- Extract task, corpus and unit of analysis, baselines, operating points, resource budgets, effect/uncertainty, limitations, artifact availability and license constraints. Do not pool incomparable results. Look for earlier methods, null findings and alternative explanations before asserting a gap.
- A new implementation or combination is not inherently a novel scientific contribution. State the exact contribution and scope of prior-art search; leave novelty unresolved if evidence is incomplete.
- PRISMA is a reporting reference for systematic reviews, not a requirement for every engineering literature scan. Label a bounded narrative review honestly.

## Experiment design
- Predeclare the primary endpoint and practical minimum effect; separate exploratory from confirmatory work. Freeze source-family partitions, negative controls, baseline settings, and planned comparisons before validation. Use matched cohorts and randomized/interleaved order or blocking where feasible.
- Choose independent experimental units. In copy retrieval, transformations sharing a source family are correlated. Estimate uncertainty at the appropriate group level; use exact binomial intervals only when their sampling assumptions hold. Paired differences or group-resampled intervals may be useful; state assumptions and preserve raw counts. Avoid pooling repeated runs or transformed variants as new independent sources.
- For multiple comparisons, predeclare primary comparisons or report multiplicity limitations and appropriate adjustment for confirmatory inference. Do not select a winner on a final holdout. Document missing data, abstentions, failures and protocol deviations.
- A claim of equivalence needs a justified margin and appropriate design. No significance or zero observed errors is not proof of no difference or zero population risk.

## Reproducibility
- Record revision, dependencies, inputs and rights, configuration, seeds, environment, actual commands and raw permitted results. Distinguish artifact availability, integrity checking, numerical recount, same-team rerun and independent reproduction. Use the repository's evidence contract, not a second publication system.
- Scope each result to the tested population and environment; keep unresolved limitations visible. A blocked study can produce a protocol, not a fabricated result.

References reviewed 2026-12-14:
- [NIST engineering statistics handbook: design of experiments](https://itl.nist.gov/div898/handbook/pri/section3/pri3.htm) and [DOE steps](https://www.itl.nist.gov/div898/handbook/pri/section1/pri13.htm).
- [PRISMA 2020 statement](https://www.prisma-statement.org/prisma-2020-statement) — reporting principles adapted to literature work, not a claim of compliance.
- [ACM SIGMOD availability and reproducibility initiative](https://reproducibility.sigmodconf.hosting.acm.org/) — artifacts and independent reproduction. No claim of ACM certification.
