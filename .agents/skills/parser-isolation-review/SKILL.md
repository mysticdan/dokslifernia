---
name: parser-isolation-review
description: "Verify untrusted decoding isolation, subprocess lifecycle, bounded IPC and resource-control regressions."
---

# Parser Isolation Review

Read docs/threat-model.md and docs/testing.md. Inspect relevant core sandbox, parser binary, core library and callers.

- Verify documented isolation boundary, initialization ordering, sanitized environment, descriptor closure, resource limits and fail-closed unsupported-platform behavior.
- Check bounded bytes, dimensions, allocation, output, CPU/address space and wall time; cancellation, child cleanup, IPC error handling, startup failure and admission. Verify parent output/digest validation and safe diagnostics.
- Check intended filesystem/network/process restrictions against documented policy. Use existing isolated local synthetic regression fixtures only.
- Verify valid signed fixtures remain supported, denied access stays denied, and timeout/cancellation leaves no child running. Run cargo test --locked -p dokslifernia-core; use scripts/parser-resources.py for scoped resource measurements.

MUST NOT disable isolation or target external services. REPORT boundary, enforced limits, positive/negative results, unsupported platforms and residual same-host/kernel trust. A self-check is not complete sandbox assurance.
