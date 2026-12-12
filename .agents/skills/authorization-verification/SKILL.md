---
name: authorization-verification
description: "Verify human authentication, session lifecycle, RBAC/ABAC/ReBAC case policies, machine credentials, CSRF and runtime database privileges."
---

# Authorization Verification

Read docs/authorization.md and docs/threat-model.md. Inspect crates/server/src/auth.rs, cases.rs, web.rs, jobs.rs, router wiring, migrations and deploy/runtime-grants.sql. Derive a policy matrix from the documented contract and implementation; flag conflicts rather than invent roles.

## Required dimensions
- Human: anonymous, operator, admin; owner, editor, viewer, unrelated account; clearance below/equal/above case sensitivity. Admin has no private-case bypass. Viewer reads, editor also edits notes, owner manages membership/deletion; verify list and direct object access.
- Machine: separate expiring bearer credentials, scoped assigned job/generation; no case access or human-session substitution. Serving DB role is distinct from maintenance.
- Session: opaque cookie digest storage, Secure/HttpOnly/SameSite, idle and absolute expiry, rotation and family revocation, account disable, logout versus concurrent rotation. Respect already-authorized in-flight request semantics documented by the project.
- Mutations: exact configured Origin and session CSRF; login origin, first multipart field, API header, duplicate/absent/malformed headers and tokens.
- Abuse: per-key/global limits, full processing slots, denial without charging unrelated budget, trusted peer-IP assumptions; never weaken controls for demos.
- Audit and retention: actor/action/resource where appropriate; no token, password, image, query digest or case note in audit rows or diagnostic outputs.

For each route test both allow and deny, verify no forbidden database side effect, and check unavailable case responses do not disclose existence. Test with actual router and isolated PostgreSQL via cargo test --locked -p dokslifernia-server auth::tests and cases::tests (separate invocations). Include concurrency where policy changes race with mutations. Record actor, action, resource, attributes, expected/actual status, side effects, evidence and coverage gaps. No ASVS compliance claim without a requirement-by-requirement assessment.
