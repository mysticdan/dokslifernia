# Threat model

## Trust boundaries

The Axum service is trusted with PostgreSQL access. Browser clients and
distributed workers use separate credentials. A machine can compute a dishonest
derived fingerprint for a job it is assigned. It cannot write a result for a
different job or generation through the worker API. Isolate PostgreSQL on a
private network and provision the service and maintenance credentials separately.

All image bytes, metadata and signed assertions are untrusted. JPEG and PNG
decoding and C2PA verification run in a dedicated Linux child with a clean
environment and only standard descriptors. The child closes inherited
descriptors, enforces CPU and address-space limits and installs a seccomp
syscall allowlist before reading input. Open, network, process creation and
exec syscalls are unavailable. The parent enforces a three-second deadline,
caps input and output, and kills cancelled or timed-out children. Linux also
signals the child if the launching thread dies. The startup self-check uses
null standard descriptors and probes file, socket, process-creation and
execution denials. This is a
same-host boundary and still relies on the Linux kernel and trusted binary.
The deployment should prevent process dumps, swapping of sensitive memory
where practical, and HTTP body logging.

C2PA validation uses the official offline SDK. It distinguishes missing
claims, indeterminate verification, invalid claims, valid claims, and claims
trusted by the configured policy. It cannot obtain live revocation status or
remote manifests. Missing claims, search hits and metadata do not establish
factual authenticity. Source timestamps are observations, and publication
dates are separate source claims. Only allowlisted EXIF values are surfaced.

The service binds to loopback. A remote deployment requires a TLS terminator,
an explicit origin, trusted ingress routing, per-client limits, password and
token handling, private database networking, and a reviewed trust policy.
The HTML response uses CSP and the browser report uses no-store caching.
Public deployment and production hardening are pending. PostgreSQL is a
single point of failure.

C2PA reports retain a summary and bounded diagnostic codes from the reader,
active manifest and ingredients. The verifier records its SDK version,
local verification time in Unix seconds, and an offline policy identifier.
For custom trust anchors the identifier includes the SHA-256 of the supplied
bundle. Raw SDK error text, manifest URLs and claim values are omitted from
the diagnostics. The reported time records verification on the parser host,
and the policy identifier describes its configuration. The factual accuracy
of a signed assertion still requires independent evidence.

A worker token controls assignment and commit access. The API checks the
expected input digest and the shape of returned evidence. An authorized worker
can still fabricate a fingerprint or C2PA result for that input, including
the diagnostic fields. Only enroll workers whose operators and executable
configuration are trusted to derive evidence. Query-side verification runs
in the server's own parser. The project assumes trusted computation by its
index workers.
