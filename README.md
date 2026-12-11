# Dokslifernia

Dokslifernia is an experimental Rust image-investigation engine for finding exact
matches and possible near-duplicates in a reviewed, authorized collection.
Reports present SHA-256, visual similarity, source observations, allowlisted
EXIF claims and offline C2PA verification. Factual authenticity remains
undetermined.

An Axum server renders Askama pages with local HTMX and exposes a JSON API.
PostgreSQL stores the catalog, durable queue, accounts, private cases and audit
events. Workers use scoped credentials and generation-fenced leases through the
server API. The server and workers both parse images in a resource-limited Linux
process. Browser investigations require a provisioned account. Uploads and
reports are ephemeral unless the user exports a report. Private case notes
persist and are available through authorized JSON routes.

## Run the local demonstration

On x86-64 Linux, use the pinned Rust and PostgreSQL versions and a disposable
database. The [release verification](docs/RELEASE_VERIFICATION.md#reproduce-the-local-demonstration)
walks through building the binaries, provisioning a restricted runtime role,
indexing generated fixtures and running an authenticated investigation.

The [release evidence](docs/RELEASE_VERIFICATION.md) records the exact verified
revision, workspace tests, real-process failure scenarios, sandboxed browser
checks and synthetic performance gates. The benchmark suite exercises 10,000
synthetic images. The reviewed external index contains 1,000 images and the
10,000-image external acceptance target remains open.

- [Deployment and maintenance](docs/deployment.md)
- [Architecture](docs/architecture.md) and [worker guarantees](docs/distributed.md)
- [Authorization](docs/authorization.md), [threat model](docs/threat-model.md) and [security audit](docs/SECURITY_AUDIT.md)
- [Dataset review and import](docs/datasets.md) and [benchmarks](docs/benchmarks.md)
- [Test commands](docs/testing.md), [implementation status](docs/implementation-status.md) and [repository skills](docs/agent-skills.md)
- [Engineering walkthrough and learning guide](docs/ENGINEERING_WALKTHROUGH.md)

## License

Dokslifernia's first-party code is licensed under the [Apache License 2.0](LICENSE).
Third-party components and external datasets retain their own licenses and terms.
