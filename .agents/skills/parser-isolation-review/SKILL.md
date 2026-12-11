---
name: parser-isolation-review
description: "Review untrusted image decoding, parser subprocess isolation, IPC, resource bounds, cancellation and sandbox regression tests."
---

# Parser Isolation Review

Read docs/threat-model.md and docs/testing.md. Trace browser/worker input through crates/core/src/sandbox.rs, crates/core/src/bin/dokslifernia-parser.rs, crates/core/src/lib.rs and callers.
- Determine whether all untrusted image and manifest parsing occurs inside the intended subprocess. Examine initialization order: sanitized environment, descriptor closure, limits and seccomp before reading untrusted bytes. Inspect error handling and fail-closed behavior on unsupported Linux features.
- Check bounded input, dimensions, allocation, output, CPU/address-space and wall time; cancellation and kill/reap paths, pipe deadlocks, malformed/truncated IPC, child startup failure, concurrent parser admissions. Verify parent checks output digest against original bytes and does not trust arbitrary diagnostics.
- Review syscall permissions against intended file/network/process restrictions. Test only in isolated local environment using synthetic malformed/oversized fixtures; do not use real sensitive evidence or target external services.
- Verify supported signed fixtures still parse, denied file/socket access stays denied, and timeout/cancellation leaves no child running. Run cargo test --locked -p dokslifernia-core; use scripts/parser-resources.py as documented for resource measures.

Report threat boundary, entry path, enforced bounds, negative/positive test results, unsupported platform cases and residual same-host/kernel trust. A seccomp self-check is not proof of complete sandbox security. Never disable isolation for a passing test.
