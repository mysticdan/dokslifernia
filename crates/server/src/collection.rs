use anyhow::{bail, ensure, Context, Result};
use dokslifernia_core::{sha256, MAX_BYTES};
use serde::Deserialize;
use sqlx::PgPool;
use std::{
    fs::File,
    io::Read,
    path::{Path, PathBuf},
    time::{Duration, Instant},
};
use url::Url;
use uuid::Uuid;

const MANIFEST_BYTES: usize = 24 * 1024 * 1024;
const MAX_ACTIVE: i64 = 256;
const MAX_PENDING_BYTES: i64 = 128 * 1024 * 1024;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    version: u8,
    entries: Vec<Entry>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Entry {
    source_id: Uuid,
    label: String,
    source_url: String,
    rights_url: String,
    license: String,
    review_reference: String,
    non_biometric_reviewed: bool,
    publication_claim: Option<String>,
    sha256: String,
    file: PathBuf,
}

impl Entry {
    fn validate(&self) -> Result<()> {
        ensure!(
            self.non_biometric_reviewed,
            "source requires non-biometric review"
        );
        ensure!(
            matches!(self.license.as_str(), "CC0" | "Public Domain"),
            "unsupported rights"
        );
        for url in [&self.source_url, &self.rights_url] {
            let parsed = Url::parse(url)?;
            ensure!(
                url.len() <= 2048
                    && parsed.scheme() == "https"
                    && parsed.host_str().is_some()
                    && parsed.username().is_empty()
                    && parsed.password().is_none(),
                "expected HTTPS URL without credentials"
            );
        }
        for value in [&self.label, &self.review_reference]
            .into_iter()
            .chain(&self.publication_claim)
        {
            ensure!(
                !value.trim().is_empty()
                    && value.len() <= 512
                    && !value.chars().any(char::is_control),
                "invalid source description"
            );
        }
        ensure!(
            self.sha256.len() == 64
                && self
                    .sha256
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
            "invalid SHA-256"
        );
        ensure!(
            self.file
                .components()
                .all(|c| matches!(c, std::path::Component::Normal(_))),
            "invalid asset path"
        );
        Ok(())
    }

    fn payload(&self, root: &Path) -> Result<Vec<u8>> {
        let path = root.join(&self.file).canonicalize()?;
        ensure!(
            path.starts_with(root),
            "asset path escapes manifest directory"
        );
        let bytes = read_limited(&path, MAX_BYTES)?;
        ensure!(
            !bytes.is_empty() && sha256(&bytes) == self.sha256,
            "asset digest mismatch"
        );
        Ok(bytes)
    }
}

fn read_limited(path: &Path, max: usize) -> Result<Vec<u8>> {
    ensure!(path.metadata()?.is_file(), "expected regular file");
    let mut bytes = Vec::new();
    File::open(path)?
        .take(max as u64 + 1)
        .read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= max, "file exceeds size limit");
    Ok(bytes)
}

pub async fn import(db: &PgPool, path: &Path, refresh_perceptual: bool) -> Result<()> {
    if refresh_perceptual {
        require_maintenance(db).await?;
    }
    let root = path.canonicalize()?;
    let manifest: Manifest = serde_json::from_slice(&read_limited(&root, MANIFEST_BYTES)?)?;
    let root = root.parent().context("manifest directory missing")?;
    ensure!(
        manifest.version == 1 && (1..=20_000).contains(&manifest.entries.len()),
        "unsupported manifest version or entry count"
    );
    for entry in &manifest.entries {
        entry
            .validate()
            .with_context(|| format!("source {}", entry.source_id))?;
    }
    let mut inserted = 0;
    let mut failed = 0;
    for entry in &manifest.entries {
        let bytes = entry
            .payload(root)
            .with_context(|| format!("source {}", entry.source_id))?;
        let deadline = Instant::now() + Duration::from_secs(60);
        loop {
            match submit(db, entry, &bytes, refresh_perceptual).await? {
                Submission::Existing => break,
                Submission::Failed => {
                    failed += 1;
                    break;
                }
                Submission::Inserted => {
                    inserted += 1;
                    break;
                }
                Submission::Busy if Instant::now() < deadline => {
                    tokio::time::sleep(Duration::from_millis(250)).await;
                }
                Submission::Busy => bail!(
                    "queue is full; {inserted} jobs added, rerun after workers drain the queue"
                ),
            }
        }
    }
    println!(
        "{inserted} jobs added out of {} entries ({failed} previously failed and require administrative redrive)",
        manifest.entries.len()
    );
    Ok(())
}

#[derive(Debug, PartialEq)]
enum Submission {
    Inserted,
    Existing,
    Failed,
    Busy,
}

async fn submit(
    db: &PgPool,
    entry: &Entry,
    bytes: &[u8],
    refresh_perceptual: bool,
) -> Result<Submission> {
    let mut tx = db.begin().await?;
    // A transaction lock makes the capacity check and enqueue atomic across importers.
    sqlx::query("SELECT pg_advisory_xact_lock(2746, 1)")
        .execute(&mut *tx)
        .await?;
    let matches: Option<bool> = sqlx::query_scalar(
        "SELECT authorized AND label=$2 AND source_url=$3 AND license=$4          AND rights_url IS NOT DISTINCT FROM $5 AND review_reference IS NOT DISTINCT FROM $6          AND publication_claim IS NOT DISTINCT FROM $7 FROM sources WHERE id=$1",
    )
    .bind(entry.source_id).bind(&entry.label).bind(&entry.source_url)
    .bind(&entry.license).bind(&entry.rights_url).bind(&entry.review_reference)
    .bind(&entry.publication_claim).fetch_optional(&mut *tx).await?;
    ensure!(
        matches != Some(false),
        "source id already exists with different authorization or metadata"
    );
    let existing: Option<(Uuid, String)> =
        sqlx::query_as("SELECT id,state FROM jobs WHERE source_id=$1 AND expected_sha256=$2")
            .bind(entry.source_id)
            .bind(&entry.sha256)
            .fetch_optional(&mut *tx)
            .await?;
    if let Some((id, state)) = existing {
        if state == "failed" {
            return Ok(Submission::Failed);
        }
        if !refresh_perceptual || state != "completed" {
            return Ok(Submission::Existing);
        }
        let needs_classification: bool = sqlx::query_scalar(
            "SELECT EXISTS(SELECT 1 FROM assets WHERE sha256=$1
               AND jsonb_typeof(evidence->'low_information') IS DISTINCT FROM 'boolean')",
        )
        .bind(&entry.sha256)
        .fetch_one(&mut *tx)
        .await?;
        if !needs_classification {
            return Ok(Submission::Existing);
        }
        if !has_capacity(&mut tx, bytes.len()).await? {
            return Ok(Submission::Busy);
        }
        requeue(&mut tx, id, bytes, "job.refresh_perceptual").await?;
        tx.commit().await?;
        return Ok(Submission::Inserted);
    }
    if !has_capacity(&mut tx, bytes.len()).await? {
        return Ok(Submission::Busy);
    }
    sqlx::query(
        "INSERT INTO sources(id,label,source_url,license,authorized,rights_url,review_reference,publication_claim)          VALUES($1,$2,$3,$4,true,$5,$6,$7) ON CONFLICT(id) DO NOTHING",
    ).bind(entry.source_id).bind(&entry.label).bind(&entry.source_url).bind(&entry.license)
        .bind(&entry.rights_url).bind(&entry.review_reference).bind(&entry.publication_claim)
        .execute(&mut *tx).await?;
    let job_id = Uuid::new_v4();
    sqlx::query("INSERT INTO jobs(id,source_id,payload,expected_sha256) VALUES($1,$2,$3,$4)")
        .bind(job_id)
        .bind(entry.source_id)
        .bind(bytes)
        .bind(&entry.sha256)
        .execute(&mut *tx)
        .await?;
    sqlx::query("INSERT INTO audit_events(actor,action,resource_id) VALUES('local-maintenance','job.submit',$1)")
        .bind(job_id.to_string()).execute(&mut *tx).await?;
    tx.commit().await?;
    Ok(Submission::Inserted)
}

async fn has_capacity(
    tx: &mut sqlx::Transaction<'_, sqlx::Postgres>,
    payload_len: usize,
) -> Result<bool> {
    let (jobs, size): (i64, i64) = sqlx::query_as(
        "SELECT count(*), COALESCE(sum(octet_length(payload)),0)
         FROM jobs WHERE state IN ('pending','leased')",
    )
    .fetch_one(&mut **tx)
    .await?;
    Ok(jobs < MAX_ACTIVE && size + payload_len as i64 <= MAX_PENDING_BYTES)
}

async fn require_maintenance(db: &PgPool) -> Result<()> {
    let can_maintain_sources: bool =
        sqlx::query_scalar("SELECT has_table_privilege(current_user,'sources','DELETE')")
            .fetch_one(db)
            .await?;
    ensure!(
        can_maintain_sources,
        "operation requires the collection maintenance database role"
    );
    Ok(())
}

pub async fn redrive(db: &PgPool, id: Uuid, generation: i64, path: &Path) -> Result<()> {
    require_maintenance(db).await?;
    let bytes = read_limited(path, MAX_BYTES)?;
    let parser = dokslifernia_core::sandbox::Parser::from_env()?;
    parser.check().await?;
    parser
        .inspect(&bytes)
        .await
        .map_err(|err| anyhow::anyhow!("redrive image validation failed: {err:?}"))?;
    redrive_job(db, id, generation, &bytes).await?;
    println!("Job {id} redriven from generation {generation}");
    Ok(())
}

async fn redrive_job(db: &PgPool, id: Uuid, generation: i64, bytes: &[u8]) -> Result<()> {
    ensure!(
        !bytes.is_empty() && bytes.len() <= MAX_BYTES,
        "invalid redrive payload size"
    );
    let mut tx = db.begin().await?;
    // The same lock serializes imports, redrives, and source deletion.
    sqlx::query("SELECT pg_advisory_xact_lock(2746, 1)")
        .execute(&mut *tx)
        .await?;
    let (digest,): (Option<String>,) = sqlx::query_as(
        "SELECT j.expected_sha256 FROM jobs j JOIN sources s ON j.source_id=s.id
         WHERE j.id=$1 AND j.generation=$2 AND j.state='failed' AND s.authorized
         FOR UPDATE OF j",
    )
    .bind(id)
    .bind(generation)
    .fetch_optional(&mut *tx)
    .await?
    .context("no matching failed job generation for an authorized source")?;
    ensure!(
        digest.is_some_and(|expected| expected == sha256(bytes)),
        "payload must match the digest recorded when the job was submitted"
    );
    ensure!(has_capacity(&mut tx, bytes.len()).await?, "queue is full");
    requeue(&mut tx, id, bytes, "job.redrive").await?;
    tx.commit().await?;
    Ok(())
}

async fn requeue(
    tx: &mut sqlx::Transaction<'_, sqlx::Postgres>,
    id: Uuid,
    bytes: &[u8],
    action: &'static str,
) -> Result<()> {
    sqlx::query(
        "UPDATE jobs SET state='pending', payload=$2, attempts=0,
         generation=generation+1, worker_id=NULL, claimed_at=NULL, lease_until=NULL,
         finished_generation=NULL, retry_at=clock_timestamp() WHERE id=$1",
    )
    .bind(id)
    .bind(bytes)
    .execute(&mut **tx)
    .await?;
    sqlx::query(
        "INSERT INTO audit_events(actor,action,resource_id) VALUES('local-maintenance',$1,$2)",
    )
    .bind(action)
    .bind(id.to_string())
    .execute(&mut **tx)
    .await?;
    Ok(())
}

pub async fn delete_source(db: &PgPool, source: Uuid) -> Result<()> {
    let mut tx = db.begin().await?;
    sqlx::query("SELECT pg_advisory_xact_lock(2746, 1)")
        .execute(&mut *tx)
        .await?;
    sqlx::query("SELECT pg_advisory_xact_lock(2746, 2)")
        .execute(&mut *tx)
        .await?;
    sqlx::query("DELETE FROM jobs WHERE source_id=$1")
        .bind(source)
        .execute(&mut *tx)
        .await?;
    let affected: Vec<String> =
        sqlx::query_scalar("DELETE FROM observations WHERE source_id=$1 RETURNING sha256")
            .bind(source)
            .fetch_all(&mut *tx)
            .await?;
    sqlx::query("DELETE FROM sources WHERE id=$1")
        .bind(source)
        .execute(&mut *tx)
        .await?;
    sqlx::query("DELETE FROM assets a WHERE a.sha256=ANY($1) AND NOT EXISTS (SELECT 1 FROM observations o WHERE o.sha256=a.sha256)")
        .bind(&affected).execute(&mut *tx).await?;
    sqlx::query("INSERT INTO audit_events(actor,action,resource_id) VALUES('local-maintenance','source.delete',$1)")
        .bind(source.to_string()).execute(&mut *tx).await?;
    tx.commit().await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn research_admission_is_not_an_import_manifest() {
        let research = serde_json::json!({
            "schema": "dokslifernia/c2-4b-research-admission-v1",
            "packet_sha256": "0".repeat(64),
            "decision_sha256": "1".repeat(64),
            "screening_method": "offline research screening",
            "dispositions": [],
            "items": [{ "state": "research-eligible", "copy_relation": "original" }]
        });
        let error = serde_json::from_value::<Manifest>(research).err().unwrap();
        assert!(error.to_string().contains("unknown field"));
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn refresh_requeues_only_unclassified_completed_jobs_once(db: PgPool) -> Result<()> {
        let payload = b"archived fixture";
        let entry = Entry {
            source_id: Uuid::new_v4(),
            label: "Legacy fixture".into(),
            source_url: "https://example.invalid/legacy".into(),
            rights_url: "https://creativecommons.org/publicdomain/zero/1.0/".into(),
            license: "CC0".into(),
            review_reference: "classification refresh test".into(),
            non_biometric_reviewed: true,
            publication_claim: None,
            sha256: sha256(payload),
            file: "legacy.png".into(),
        };
        assert_eq!(
            submit(&db, &entry, payload, false).await?,
            Submission::Inserted
        );
        let job: Uuid = sqlx::query_scalar(
            "UPDATE jobs SET state='completed',payload=''::bytea,generation=3,attempts=2,
             finished_generation=3 WHERE source_id=$1 RETURNING id",
        )
        .bind(entry.source_id)
        .fetch_one(&db)
        .await?;
        sqlx::query("INSERT INTO assets VALUES($1,0,$2,'{}')")
            .bind(&entry.sha256)
            .bind(dokslifernia_core::ALGORITHM)
            .execute(&db)
            .await?;
        assert_eq!(
            submit(&db, &entry, payload, false).await?,
            Submission::Existing
        );
        sqlx::query(
            "INSERT INTO jobs(id,source_id,payload)
             SELECT gen_random_uuid(),$1,'x'::bytea FROM generate_series(1,$2::integer)",
        )
        .bind(entry.source_id)
        .bind(MAX_ACTIVE as i32)
        .execute(&db)
        .await?;
        assert_eq!(submit(&db, &entry, payload, true).await?, Submission::Busy);
        sqlx::query("DELETE FROM jobs WHERE id<>$1")
            .bind(job)
            .execute(&db)
            .await?;
        let (a, b) = tokio::try_join!(
            submit(&db, &entry, payload, true),
            submit(&db, &entry, payload, true),
        )?;
        assert_ne!(a, b);
        assert!(matches!(a, Submission::Inserted | Submission::Existing));
        assert!(matches!(b, Submission::Inserted | Submission::Existing));
        let row: (String, i64, Option<i64>, Vec<u8>) = sqlx::query_as(
            "SELECT state,generation,finished_generation,payload FROM jobs WHERE id=$1",
        )
        .bind(job)
        .fetch_one(&db)
        .await?;
        assert_eq!(row, ("pending".into(), 4, None, payload.to_vec()));

        sqlx::query("UPDATE jobs SET state='completed',payload=''::bytea WHERE id=$1")
            .bind(job)
            .execute(&db)
            .await?;
        for low_information in [false, true] {
            sqlx::query("UPDATE assets SET evidence=jsonb_build_object('low_information',$2::bool) WHERE sha256=$1")
                .bind(&entry.sha256).bind(low_information).execute(&db).await?;
            assert_eq!(
                submit(&db, &entry, payload, true).await?,
                Submission::Existing
            );
        }
        let audit: Vec<String> = sqlx::query_scalar(
            "SELECT action FROM audit_events WHERE resource_id=$1 ORDER BY action",
        )
        .bind(job.to_string())
        .fetch_all(&db)
        .await?;
        assert_eq!(audit, ["job.refresh_perceptual", "job.submit"]);
        Ok(())
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn redrive_rechecks_identity_capacity_and_generation(db: PgPool) -> Result<()> {
        let source = Uuid::new_v4();
        let id = Uuid::new_v4();
        let payload = b"the originally submitted bytes";
        sqlx::query("INSERT INTO sources(id,label,source_url,license,authorized) VALUES($1,'fixture','https://example.invalid','CC0',true)")
            .bind(source).execute(&db).await?;
        let worker = Uuid::new_v4();
        sqlx::query("INSERT INTO jobs(id,source_id,payload,expected_sha256,state,generation,attempts,worker_id,finished_generation) VALUES($1,$2,''::bytea,$3,'failed',3,3,$4,3)")
            .bind(id).bind(source).bind(sha256(payload)).bind(worker).execute(&db).await?;
        assert!(redrive_job(&db, id, 2, payload).await.is_err());
        assert!(redrive_job(&db, id, 3, b"replacement bytes").await.is_err());
        sqlx::query("UPDATE sources SET authorized=false WHERE id=$1")
            .bind(source)
            .execute(&db)
            .await?;
        assert!(redrive_job(&db, id, 3, payload).await.is_err());
        sqlx::query("UPDATE sources SET authorized=true WHERE id=$1")
            .bind(source)
            .execute(&db)
            .await?;
        sqlx::query("INSERT INTO jobs(id,source_id,payload) SELECT gen_random_uuid(),$1,'x'::bytea FROM generate_series(1,$2::integer)")
            .bind(source).bind(MAX_ACTIVE as i32).execute(&db).await?;
        assert!(redrive_job(&db, id, 3, payload)
            .await
            .unwrap_err()
            .to_string()
            .contains("full"));
        sqlx::query("DELETE FROM jobs WHERE source_id=$1 AND id<>$2")
            .bind(source)
            .bind(id)
            .execute(&db)
            .await?;
        let (a, b) = tokio::join!(
            redrive_job(&db, id, 3, payload),
            redrive_job(&db, id, 3, payload)
        );
        assert_ne!(a.is_ok(), b.is_ok());
        let row: (String, i64, i32, Option<Uuid>, Option<i64>, Vec<u8>) = sqlx::query_as(
            "SELECT state,generation,attempts,worker_id,finished_generation,payload FROM jobs WHERE id=$1"
        ).bind(id).fetch_one(&db).await?;
        assert_eq!(row, ("pending".into(), 4, 0, None, None, payload.to_vec()));
        let history: i64 = sqlx::query_scalar(
            "SELECT count(*) FROM audit_events WHERE resource_id=$1 AND action='job.redrive'",
        )
        .bind(id.to_string())
        .fetch_one(&db)
        .await?;
        assert_eq!(history, 1);
        Ok(())
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn backpressure_does_not_acknowledge_unsaved_jobs(db: PgPool) -> Result<()> {
        let source = Uuid::new_v4();
        sqlx::query("INSERT INTO sources(id,label,source_url,license,authorized) VALUES($1,'fixture','https://example.invalid','CC0',true)")
            .bind(source).execute(&db).await?;
        sqlx::query("INSERT INTO jobs(id,source_id,payload) SELECT gen_random_uuid(),$1,'x'::bytea FROM generate_series(1,$2::integer)")
            .bind(source).bind(MAX_ACTIVE as i32).execute(&db).await?;
        let payload = b"another fixture";
        let entry = Entry {
            source_id: Uuid::new_v4(),
            label: "Queued fixture".into(),
            source_url: "https://example.invalid/new".into(),
            rights_url: "https://creativecommons.org/publicdomain/zero/1.0/".into(),
            license: "CC0".into(),
            review_reference: "queue capacity test".into(),
            non_biometric_reviewed: true,
            publication_claim: None,
            sha256: sha256(payload),
            file: "new.png".into(),
        };
        assert_eq!(submit(&db, &entry, payload, false).await?, Submission::Busy);
        let exists: bool = sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM sources WHERE id=$1)")
            .bind(entry.source_id)
            .fetch_one(&db)
            .await?;
        assert!(!exists);
        sqlx::query("UPDATE jobs SET state='completed',payload=''::bytea WHERE id=(SELECT id FROM jobs LIMIT 1)")
            .execute(&db).await?;
        assert_eq!(
            submit(&db, &entry, payload, false).await?,
            Submission::Inserted
        );
        Ok(())
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn submit_idempotent_and_delete_preserves_shared_asset(db: PgPool) -> Result<()> {
        let bytes = b"fixture bytes";
        let mut entry = Entry {
            source_id: Uuid::new_v4(),
            label: "Synthetic fixture".into(),
            source_url: "https://example.org/item".into(),
            rights_url: "https://creativecommons.org/publicdomain/zero/1.0/".into(),
            license: "CC0".into(),
            review_reference: "Rust test fixture".into(),
            non_biometric_reviewed: true,
            publication_claim: None,
            sha256: sha256(bytes),
            file: "image.png".into(),
        };
        entry.validate()?;
        let (left, right) = tokio::try_join!(
            submit(&db, &entry, bytes, false),
            submit(&db, &entry, bytes, false)
        )?;
        assert_ne!(left, right);
        assert!(matches!(left, Submission::Inserted | Submission::Existing));
        assert!(matches!(right, Submission::Inserted | Submission::Existing));
        let original = entry.source_id;
        entry.source_id = Uuid::new_v4();
        assert_eq!(
            submit(&db, &entry, bytes, false).await?,
            Submission::Inserted
        );
        sqlx::query("INSERT INTO assets VALUES($1,0,'test','{}')")
            .bind(&entry.sha256)
            .execute(&db)
            .await?;
        for source in [original, entry.source_id] {
            sqlx::query("INSERT INTO observations(source_id,sha256) VALUES($1,$2)")
                .bind(source)
                .bind(&entry.sha256)
                .execute(&db)
                .await?;
        }
        delete_source(&db, original).await?;
        assert_eq!(
            sqlx::query_scalar::<_, i64>("SELECT count(*) FROM assets")
                .fetch_one(&db)
                .await?,
            1
        );
        delete_source(&db, entry.source_id).await?;
        assert_eq!(
            sqlx::query_scalar::<_, i64>("SELECT count(*) FROM assets")
                .fetch_one(&db)
                .await?,
            0
        );
        assert_eq!(
            sqlx::query_scalar::<_, i64>("SELECT count(*) FROM jobs")
                .fetch_one(&db)
                .await?,
            0
        );
        Ok(())
    }
}
