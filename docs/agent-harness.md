# Repository-native agent tooling and harness engineering

Date: 2026-12-14. Reviewed baseline: `590d35c822f8445bbc98d0489e6c345fa3bef563` (development branch).
Status: research, integration map and implementation specification; no new executable agent tools, model trials, benchmark replay or production certification. Existing scripts remain authoritative. This plan is subordinate to AGENTS.md, PLAN.md, the selected product milestone and explicit maintainer authorization.

## 1. Decision

Use the existing Codex execution harness. Add repository-native, client-independent developer tooling, not a second agent runtime. Keep Rust/PostgreSQL/Askama/HTMX and all product policies unchanged. Python standard library CLI is the proposed default for small parsers/validators; Bash only for composition, Rust only for measured hot paths. No MCP daemon, agent swarm, new DB, external telemetry, automatic skill mutation, background job or autonomous publishing. No new dependency without a demonstrated need and review.

Separate four concerns:
- Policy: AGENTS.md and product plans specify authority, constraints and gates.
- Skills: on-demand procedural/domain instructions, not executable permissions.
- Tools: deterministic, narrowly scoped operations with machine-readable results and complete retained evidence.
- Harness: task-scoped context, environment, evidence, verification, handoff and evaluation around the existing coding agent; not part of the deployed app.

One primary skill plus necessary companions. Use the smallest relevant portion of [routing metadata](agent-harness-map.json); do not load the whole map, historical documentation or all skills in every task. It is navigation metadata only, not an automatic dispatcher. If a future tool is absent or blocked, use the current documented workflow; never fake a result or repeat unchanged attempts.

## 2. Research synthesis and tradeoffs

Search date 2026-12-14; targeted public search on agent-computer interfaces, agent harness/context, deterministic graders, software-engineering skills, cost and infrastructure noise. Prefer primary publications and first-party implementation documentation; include negative results. This is an engineering literature review, not a systematic review or claim of novelty. Provider case studies are not controlled evidence for this project.

| Source | Evidence and decision |
| --- | --- |
| [SWE-agent, NeurIPS 2024](https://papers.nips.cc/paper_files/paper/2024/hash/5a7c947568c1b1328ccc5230172e1e7c-Abstract-Conference.html) | Interface design changes coding-agent behavior. Start with compact diagnostics and explicit navigation, not a custom editor. Abstract reviewed. |
| [Agentless](https://arxiv.org/abs/2407.01489), [AI Agents That Matter](https://arxiv.org/abs/2407.01502) | Simpler workflows can be competitive; compare cost jointly with outcome. Do not add orchestration without a measured bottleneck. Abstracts reviewed. |
| [OpenAI harness engineering](https://openai.com/index/harness-engineering/) | Versioned, discoverable repository knowledge and mechanical checks. Keep AGENTS.md a small entry point; use domain docs and existing verifiers. Case study, not controlled local evidence. |
| [Anthropic tool design](https://www.anthropic.com/research/writing-tools-for-agents), [context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) | Compact, discriminating interfaces; progressive disclosure. Preserve full evidence and explicitly flag truncation. |
| [Long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents), [harness design](https://www.anthropic.com/research/harness-design-long-running-apps) | Scoped increments, durable handoffs, independent evaluation. Use human-reviewed handoffs, not automatic long-running loops. Case studies. |
| [OpenAI Codex platform](https://developers.openai.com/blog/codex-as-a-platform), [skill evals](https://developers.openai.com/blog/eval-skills) | Existing CLI/SDK already supply agent execution; JSONL traces can support outcome and process checks. Prefer offline trace ingestion; verify actual client/version capabilities. Do not embed credentials or launch agents from CI. |
| [Anthropic agent evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), [infrastructure noise](https://www.anthropic.com/research/infrastructure-noise) | Evaluate actual artifact/state, keep failures, control resource differences, distinguish infrastructure and agent errors. |
| [SkillsBench](https://arxiv.org/abs/2602.12670), [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401) | Skill benefit varies by task/model; latter reports 39/49 skills with no pass-rate gain and some harmful skills. Do not extrapolate token savings or capability gains. Abstract/selected text reviewed. |
| [Cargo external tools](https://doc.rust-lang.org/cargo/reference/external-tools.html), [cargo metadata](https://doc.rust-lang.org/cargo/commands/cargo-metadata.html) | Official structured compiler diagnostics and dependency metadata exist. Parse versioned supported formats; other output can be plain text. |
| [Agent Skills specification](https://agentskills.io/specification) | Keep metadata discriminating, references optional and tools portable. Existing project design reference. |

No third-party executable code imported. No claim that published results transfer to GPT-6.2, this repository or subscription quota. Re-evaluate on model/client or substantial tooling changes.

## 3. Current inventory and integration

The checked-out project has three Rust crates, PostgreSQL migrations/runtime grants, native parser/worker, Askama/HTMX browser, dataset review/import, offline research, CI and release packaging. Existing verification is substantial; do not replace it with generic scripts.

| Component | Authoritative material / existing mechanism | Harness contribution (proposed) |
| --- | --- | --- |
| Core, parser, fingerprint, C2PA | crates/core, docs/testing.md; core/parser tests, parser-resources.py | bounded diagnostics, exact revision and artifact references |
| Server, auth, cases, search | crates/server, docs/authorization.md, docs/architecture.md | navigation and evidence pointers to existing local verification |
| Worker, queue, PostgreSQL | crates/worker, jobs.rs, migrations, docs/distributed.md, docs/reliability.md | prerequisite and result summaries; disposable DB only |
| Browser | templates, static, browser-smoke.py, deployment-smoke.sh | report browser/runtime prerequisites and existing observations |
| Datasets | docs/datasets.md, dataset-review.py, external_dataset.py, nga-review.py, stage-nga.py | review-state and manifest validation summaries; never approve assets |
| Research | IMAGE_COPY_RESEARCH_PLAN.md, scripts/copy-research, benchmark example, docs/evidence | matched comparisons, evidence IDs, protocol and study limitations |
| Quality/performance | verify-benchmarks.py, external_results.py, benchmark-http.py | consume existing verified metric definitions and raw denominators |
| Build/dependency | Cargo.lock, rust-toolchain.toml, verify.yml, check-cargo-yanks.py | structured compiler and existing audit results, no new scanner |
| Release/deployment | release-evidence.sh, release-bundle.py, install-candidate.sh, release-candidate.yml | exact artifact/run/attempt and gate status, no publishing automation |

All 15 existing skills and 10 component groups are mapped in [agent-harness-map.json](agent-harness-map.json). Entries are selected navigation aids, not exhaustive dependency graphs. Do not treat a missing mapping as proof of irrelevance. The map contains no runnable commands. Keep current skills' correctness requirements and stop conditions; change skill wording only after evidence or a specific integration need. Preserve existing test/benchmark/release scripts and workflows; do not weaken product acceptance.

C2.3b is a concrete motivating example: 16,984 query rows, 4,056 index rows, zero scoring errors, Haar 75/100 extreme Recall@10, 1/96 matched negatives, quality FAIL, 393 pending candidates, zero approvals and expanded evaluation BLOCKED. These are historical [reported results](evidence/c2-3b/README.md), not rerun. An interface should expose this distinction without rereading every row. Existing summarizers already perform much of the computation.

## 4. Proposed tool contracts

CLI-first, one small entry point (working name agentkit); use repository root and explicit arguments; no implicit command execution from metadata or logs. Proposed names below are NOT installed commands.

| Capability | Inputs | Output / acceptance | Existing source of truth |
| --- | --- | --- | --- |
| context | explicit skill/component | bounded relative path list with rationale/category; stale links reported; no source dump | routing map, Git and cargo metadata when explicitly requested |
| preflight | explicit local task profile | required/optional prerequisites and unavailable/blocked; no installs, network or DB writes | docs/testing.md, selected milestone |
| diagnostics | existing local compiler/test artifact and recorded exit status | counts, code/location, bounded details, unknown records and raw pointer; no loss of failure state | Cargo JSON, native logs |
| evidence | supplied local run manifest, artifact identities, requested revision | per-gate status with provenance and missing/mismatched fields; do not authorize release | existing verifiers, release evidence and workflow results |
| compare | two supplied experiment summaries with pinned protocol | matched comparability dimensions, per-class results and failures; INCOMPARABLE if mismatched; no fabricated intervals | external_results.py, research summarizers |
| dataset | existing sanitized manifests/review outputs | pending/approved counts, missing metadata, duplicate/split checks where supported | existing dataset tools and curator decisions |
| performance | supplied measurements | matched units, timing scopes, limits and uncertainty; missing counters not zero | existing benchmark/profiling output |
| research | explicit public citation metadata and study evidence | deduplication, provenance and access status; cannot verify claim truth from metadata | research docs and primary sources |
| checkpoint | explicit scoped handoff | objective, base/current revision, verified artifact IDs, changed files, blockers and next authorized step | Git and actual evidence |
| eval | supplied scrubbed traces and independent grader results | outcome/cost aggregates, failed and missing trials retained, no auto-launch | docs/agent-skill-evals.md |

Do not add all capabilities at once. Implement context/preflight and offline diagnostics first, then evidence/comparison adapters. Reuse current calculation and validation logic; never create a second benchmark policy. Evidence summary is not a cryptographic attestation or a new gate. A passed tool invocation is not a passed product gate.

### Shared interface and evidence contract

- Versioned, documented JSON output; stable identifiers, explicit units and predictable ordering. Use a concise human-readable default and bounded JSON details, with explicit opt-in to expanded views.
- Separate command/result status from product gate status: PASS, FAIL, BLOCKED, NOT_RUN, INCOMPARABLE, NOT_AVAILABLE where applicable; distinguish historical/current and evidence unavailable/invalid. No default PASS. Unknown schema versions fail closed for verification. Document exit codes, including blocked and invalid input, and retain underlying native exit status when available.
- Evidence identity: full revision, clean/dirty state (dirty requires explicit diff identity or non-reusable classification), tool/schema versions, actual input/config/artifact digests, environment, start/end/duration, actual exit code and gate outcomes. SHA alone is insufficient to establish current verification.
- Record actual quotas, CPU architecture, build profile, dataset/split, query population, timing boundaries and failure accounting when relevant. Different scopes are not interchangeable. Preserve historical results and report missing telemetry as unavailable.
- Never read arbitrary host files, environment values, private query data, credentials or full transcripts by default. Restrict to explicitly supplied authorized local artifacts; resolve paths safely, reject unsafe traversal/symlinks, bound sizes and parse depth; treat contents as data. No automatic downloads, external targets, shell evaluation of inputs, privilege changes, Git writes or permission expansion.
- No secret-bearing logs, raw private images, case notes, or unsanitized agent traces in Git/CI artifacts. Use synthetic fixtures, explicit access and retention policy; redact before sharing. Never claim redaction is complete without verification.
- Pure functions for parsers and comparability; fixture tests for missing, stale, invalid, unknown, truncated and mismatched data, and clean/negative controls. Preserve original evidence separately. No silent error swallowing or automatic retries.
- Keep existing normal Verify and release-candidate workflows unchanged during design. Add deterministic tool tests to Verify only once implemented and tested. No paid model runs or new workflow credentials in ordinary CI.

## 5. Task lifecycle and cost policy

For a human-selected milestone: inspect revision and scope; read one primary skill plus only needed references; confirm local prerequisites; perform bounded work with existing commands; independently verify outputs against selected gates; report scoped outcome and blocker. If the next session continues, use an explicit reviewed handoff and recheck Git/evidence; do not silently resume stale state. Git policy in AGENTS.md controls publication. No automated agent loop, third-party interaction or deployment.

Prioritize task correctness and mandatory tests over token reduction. Avoid repeatedly loading unchanged raw data; summarize deterministic results once and expand only when needed. Never use compact output to skip required evidence. Cost ceilings are per evaluation/task, agreed by maintainer; record actual budget and stop on blocker or exhaustion. No assumptions about cloud skill discovery, installed tooling, context compaction, token visibility or paid quota conversion.

## 6. Evaluation protocol

Extend, not replace, [agent skill evals](agent-skill-evals.md). Freeze one revision and task, equal model/client/reasoning effort, fixture, environment, permissions and budget. Four arms where feasible: A existing AGENTS.md + existing standard tools; B + selected skills; C + new repository tools without selected skill; D + both. Existing product scripts available equally; hold task instructions equivalent, vary only declared intervention. Explicit activation and implicit discovery are different experiments. Randomize/balance execution order; independent sessions and blinded independent scoring where practical. Use approved small synthetic fixtures and benign engineering tasks first. No automatic execution of agent trials from repository CI; local trials require separate cost authorization.

Primary outcomes: task success, required criteria and verified artifact correctness. Hard gates: no false completion, unsafe scope change, fabricated evidence or material regression. Secondary: total and per-success input/output tokens where exposed, tool calls, redundant calls, wall time, timeouts, human rework, error classification and cost. Report all runs including failure/timeout/blocked, infrastructure incidents, activation and unavailable telemetry. Do not infer subscription quota from token estimates. Compare matched trials, report counts and uncertainty; three sessions per arm is descriptive pilot only. Prefer Pareto improvements; material correctness regression rejects a tool even if cheaper. If cost rises and correctness improves, document tradeoff before retention.

Suggested initial cases: malformed Cargo diagnostic artifact, historical vs current evidence mismatch, non-comparable experiment summaries, incomplete dataset review report, and simple repository navigation task with clean control. Use synthetic inputs for failure cases and deterministic expected outputs; check output truncation, unknown event versions, missing telemetry, duplicate result rows and path references. Independent graders read actual artifacts rather than agent self-report. No hidden ground truth in treatment context. Use scrubbed traces from manually authorized sessions; if absent, report NOT_RUN.

## 7. Implementation sequence and acceptance

| Stage | Scope | Completion gate |
| --- | --- | --- |
| AT0 | research, map, links and contract (this change) | all existing skill names and mapped paths checked at pinned head; no runtime/gate changes |
| AT1a | read-only context and preflight | fixture tests for stale/missing metadata and prerequisites; no side effects or network |
| AT1b | offline diagnostic and evidence adapters | malformed/unknown/truncated inputs, failure propagation, exact identity checks; compare against existing verifiers |
| AT1c | research comparison | matched and intentionally incomparable fixture cases; preserve denominator/failures and existing metrics |
| AT2 | offline evaluator and authorized pilot | fixed graders and paired/factorial trial protocol; no automatic agent launch or CI spend; publish scrubbed results |
| AT3 | checkpoint and specialized adapters if justified | observed reduction in rework or improved outcomes, validation against stale state |
| AT4 | optional client integration/generalization | only with measured need, reviewed permissions and no runtime coupling |

Each stage is a separate bounded task. AT0 does not mean AT1 exists or that agent performance improved. Do not divert C2.3c/C2.4 or P0-B/P0-D/P0-E/P0-F product tasks into harness implementation without maintainer prioritization. The expanded external gate and public exposure remain blocked by existing product requirements. AT milestones are developer tooling, not product release gates.

## 8. Maintenance

Update routing map when skill/component names or documented entry points change; verify links against the tracked tree, not live filesystem guesses. Preserve a short AGENTS.md pointer and one canonical map. Avoid redundant policy copies inside skills. Retire unused tools after measured review. Source access limitations: repository structure, selected docs/scripts and public articles/abstracts reviewed; no full systematic literature search, environment execution, independent reproduction or live model evaluation.
