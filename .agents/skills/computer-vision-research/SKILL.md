---
name: computer-vision-research
description: "Research, implement or assess experimental visual descriptors and ordinary image-copy transformations on approved non-person fixtures. Not for general code review or dataset approval."
---

# Computer vision research

Read the selected milestone, docs/IMAGE_COPY_RESEARCH_PLAN.md and its latest evidence first. Use only the approved offline research scope. Load benchmark-integrity for scored comparisons; numerical-correctness for new mathematical code. Do not load the entire research history unless needed.

1. State the specific failure or question, a falsifiable hypothesis, one bounded candidate or controlled ablation, comparator, intended metric and stop condition. Prefer an actual small experiment over another broad survey when implementation is requested. If the task is research-only, do not write runtime code.
2. Consult primary papers, author implementations and official documentation as available. Record method/version, evidence relevance, assumptions, task differences, code and weight rights separately, and inaccessible sources. Do not infer proprietary implementations or claim novelty from a new-to-repo method.
3. Preserve existing approved data, exact identity and the current runtime. Use the existing experimental harness and fixture protocol. Isolate a design variable where feasible; disclose confounding changes. Test ordinary transform coverage, not just the strongest result. A new transform suite must include comparable negatives and known ambiguity cases.
4. Follow benchmark-integrity for frozen inputs, tuning/validation separation, error accounting, resource bounds and comparable measurements. Distinguish raw ranking from accepted results, geometry from quality degradation, and a visual candidate from demonstrated source identity. No inferred confidence probabilities or restoration as evidence.
5. Stop when the scoped experiment and tests are complete, or document the exact blocker and smallest authorized useful result. Do not rerun an unchanged experiment just to obtain a better result; do not select a final architecture from a single narrow cohort.

Deliver a short hypothesis-to-evidence table, implementation/test paths, measured improvements and regressions, costs, limitations and retain/reject/defer decision. Research execution PASS is distinct from quality PASS. No unapproved ingestion, personal/biometric search, arbitrary crawling, production integration or gate waiver.
