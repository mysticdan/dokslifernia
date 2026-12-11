# Dokslifernia

Experimental Rust engine for finding exact and possible near-duplicate images
in a reviewed collection. Reports include SHA-256, limited metadata, source
observations and offline C2PA verification. Visual similarity, unverified
metadata and missing credentials cannot establish factual authenticity.

The workspace uses Axum, Tokio, PostgreSQL, SQLx, Askama and local HTMX. Workers
claim fenced jobs through an authenticated API. Image parsing runs in a
resource-limited Linux process. Browser investigations use server-side
sessions, and private case access is based on membership and clearance.

- [Local setup and deployment](docs/deployment.md)
- [Architecture and schema](docs/architecture.md)
- [Authentication and authorization](docs/authorization.md)
- [Worker guarantees and failure scenarios](docs/distributed.md)
- [Threat model and deployment boundary](docs/threat-model.md)
- [Collection rights and import format](docs/datasets.md)
- [Tests](docs/testing.md)
- [Reproducible benchmarks](docs/benchmarks.md)
- [Roadmap and implementation status](docs/implementation-status.md)
- [Repository engineering agent skills](docs/agent-skills.md)
