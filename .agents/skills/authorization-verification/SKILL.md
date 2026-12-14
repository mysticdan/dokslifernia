---
name: authorization-verification
description: "Verify authentication, sessions, case access policy, machine credentials, CSRF and database privileges."
---

# Authorization Verification

Read docs/authorization.md and docs/threat-model.md. Inspect relevant auth, cases, web, jobs, router, migrations and runtime grants. Derive policy matrix; flag contract conflicts, never invent roles.

## Required checks
- Human: anonymous/operator/admin; owner/editor/viewer/unrelated account; clearance below/equal/above sensitivity. No admin private-case bypass. Verify documented read, note-edit, membership and deletion permissions, including list/direct access.
- Machine: separate expiring credentials, assigned job/generation scope, no human-session substitution or case access; distinct serving and maintenance DB roles.
- Session: opaque cookie digest, Secure/HttpOnly/SameSite, idle/absolute expiry, rotation/family revocation, account disable and documented in-flight semantics.
- Mutations: configured Origin, CSRF, login origin, multipart first field, API header, invalid/duplicate/absent tokens and headers.
- Limits: per-key/global budgets, processing slots, denial without unrelated charges, trusted peer-IP assumptions.
- Audit: permitted actor/action/resource only; no secrets, images, query digests or case notes.

Verify allowed and denied routes, absence of forbidden side effects and unavailable-case non-disclosure using existing local tests and isolated PostgreSQL; include relevant concurrency. Run scoped auth::tests and cases::tests separately. No live targets or weakened controls.

REPORT policy matrix, expected/actual outcomes, side effects, evidence, coverage and limitations. No ASVS compliance claim without full assessment.
