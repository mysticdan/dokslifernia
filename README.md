# Dokslifernia

Experimental digital evidence and provenance engine written in Rust. Find exact and potential near-duplicate image matches in an authorized collection; inspect limited metadata. Not an authenticity detector.

## Current bootstrap
- SHA-256, DCT perceptual fingerprint, Hamming distance, restricted EXIF fields.
- Axum multipart query API and native HTML/CSS/JS interface.
- PostgreSQL schema, worker claim/lease/fenced transaction and source observations.
- No C2PA verification, auth, curated dataset importer or production sandbox yet.
- Uncompiled and untested in the authoring environment. Do not expose to the internet.

## Local development
Install Rust stable and PostgreSQL 16+. Create a dedicated local database, set DATABASE_URL, then run:
```sh
cargo test --workspace
cargo run -p dokslifernia-server
# In another terminal:
cargo run -p dokslifernia-worker
```
Open http://127.0.0.1:8080. The index starts empty; curated import is a pending milestone. See PLAN.md and docs/threat-model.md.

No face identification, biometric indexing or unrestricted crawling. Never interpret missing credentials or matches as evidence of falsity.
