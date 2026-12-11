use crate::{ApiError, App};
use anyhow::Result;
use axum::{
    extract::{DefaultBodyLimit, Path, State},
    http::{header, HeaderMap, StatusCode},
    response::{IntoResponse, Response},
    routing::post,
    Json, Router,
};
use dokslifernia_core::protocol::Outcome;
use dokslifernia_core::{sha256, ALGORITHM, MAX_PIXELS};
use sqlx::{PgPool, Postgres, Transaction};
use uuid::Uuid;

type Claim = (Uuid, i64, Vec<u8>);
const UNAUTHORIZED: ApiError = (StatusCode::UNAUTHORIZED, "worker credential required");
const CONFLICT: ApiError = (StatusCode::CONFLICT, "assignment is no longer active");
const UNAVAILABLE: ApiError = (
    StatusCode::SERVICE_UNAVAILABLE,
    "worker service unavailable",
);

pub fn routes() -> Router<App> {
    Router::new()
        .route("/internal/v1/claim", post(claim))
        .route("/internal/v1/jobs/{id}/{generation}/renew", post(renew))
        .route("/internal/v1/jobs/{id}/{generation}/finish", post(finish))
        .layer(DefaultBodyLimit::max(32 * 1024))
}

fn db_error(error: sqlx::Error) -> ApiError {
    tracing::warn!(error = %error, "worker database operation failed");
    UNAVAILABLE
}

async fn authenticate(
    db: &PgPool,
    headers: &HeaderMap,
) -> Result<(Transaction<'static, Postgres>, Uuid), ApiError> {
    let mut credentials = headers.get_all(header::AUTHORIZATION).iter();
    let token = credentials
        .next()
        .and_then(|value| value.to_str().ok())
        .and_then(|value| value.strip_prefix("Bearer "))
        .filter(|value| value.len() == 64 && value.bytes().all(|c| c.is_ascii_hexdigit()))
        .ok_or(UNAUTHORIZED)?;
    if credentials.next().is_some() {
        return Err(UNAUTHORIZED);
    }
    let mut tx = db.begin().await.map_err(db_error)?;
    let worker = sqlx::query_scalar(
        "UPDATE workers SET last_seen_at=clock_timestamp() WHERE token_hash=$1          AND revoked_at IS NULL AND expires_at>clock_timestamp() RETURNING id",
    )
    .bind(sha256(token.as_bytes()))
    .fetch_optional(&mut *tx).await.map_err(db_error)?
    .ok_or(UNAUTHORIZED)?;
    Ok((tx, worker))
}

pub async fn provision(db: &PgPool) -> Result<()> {
    let id = Uuid::new_v4();
    let token = format!("{}{}", Uuid::new_v4().simple(), Uuid::new_v4().simple());
    let mut tx = db.begin().await?;
    sqlx::query("INSERT INTO workers(id,token_hash,expires_at) VALUES($1,$2,clock_timestamp()+interval '30 days')")
        .bind(id).bind(sha256(token.as_bytes())).execute(&mut *tx).await?;
    audit(&mut tx, "local-maintenance", "worker.create", id).await?;
    tx.commit().await?;
    // The operator explicitly requested a new secret. It is emitted only once.
    println!("Worker ID {id}\nWorker token {token}");
    Ok(())
}

pub async fn revoke(db: &PgPool, id: Uuid) -> Result<()> {
    revoke_as(db, id, "local-maintenance").await
}

pub async fn revoke_as(db: &PgPool, id: Uuid, actor: &str) -> Result<()> {
    let mut tx = db.begin().await?;
    sqlx::query(
        "UPDATE workers SET revoked_at=clock_timestamp() WHERE id=$1 AND revoked_at IS NULL",
    )
    .bind(id)
    .execute(&mut *tx)
    .await?;
    audit(&mut tx, actor, "worker.revoke", id).await?;
    tx.commit().await?;
    Ok(())
}

async fn audit(
    tx: &mut Transaction<'_, Postgres>,
    actor: &str,
    action: &str,
    id: Uuid,
) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO audit_events(actor,action,resource_id) VALUES($1,$2,$3)")
        .bind(actor)
        .bind(action)
        .bind(id.to_string())
        .execute(&mut **tx)
        .await?;
    Ok(())
}

async fn claim(State(app): State<App>, headers: HeaderMap) -> Result<Response, ApiError> {
    let (mut tx, worker) = authenticate(&app.db, &headers).await?;
    let existing: Option<Claim> = sqlx::query_as(
        "SELECT j.id,j.generation,j.payload FROM jobs j JOIN sources s ON s.id=j.source_id
         WHERE j.worker_id=$1 AND j.state='leased' AND j.lease_until>clock_timestamp()
           AND s.authorized ORDER BY j.id LIMIT 1",
    )
    .bind(worker)
    .fetch_optional(&mut *tx)
    .await
    .map_err(db_error)?;
    let assigned = match existing {
        Some(assignment) => Some(assignment),
        None => claim_new(&mut tx, worker).await.map_err(db_error)?,
    };
    tx.commit().await.map_err(db_error)?;
    Ok(match assigned {
        None => StatusCode::NO_CONTENT.into_response(),
        Some((id, generation, bytes)) => (
            [
                (
                    header::CONTENT_TYPE.as_str(),
                    "application/octet-stream".to_string(),
                ),
                ("x-job-id", id.to_string()),
                ("x-generation", generation.to_string()),
            ],
            bytes,
        )
            .into_response(),
    })
}

async fn claim_new(
    tx: &mut Transaction<'_, Postgres>,
    worker: Uuid,
) -> Result<Option<Claim>, sqlx::Error> {
    sqlx::query(
        "WITH exhausted AS (
            SELECT id FROM jobs WHERE state='leased' AND attempts>=3
              AND lease_until<=clock_timestamp() FOR UPDATE SKIP LOCKED
         ), failed AS (
            UPDATE jobs SET state='failed',payload=''::bytea,lease_until=NULL
            WHERE id IN (SELECT id FROM exhausted) RETURNING id
         )
         INSERT INTO audit_events(actor,action,resource_id)
         SELECT 'system','job.lease_exhausted',id::text FROM failed",
    )
    .execute(&mut **tx)
    .await?;
    let claim: Option<Claim> = sqlx::query_as(
        "WITH candidate AS (
            SELECT j.id FROM jobs j JOIN sources s ON s.id=j.source_id
            WHERE s.authorized AND j.attempts<3 AND j.retry_at<=clock_timestamp()
              AND (j.state='pending' OR (j.state='leased' AND j.lease_until<=clock_timestamp()))
            ORDER BY j.retry_at,j.created_at,j.id FOR UPDATE OF j SKIP LOCKED LIMIT 1
         )
         UPDATE jobs j SET state='leased',worker_id=$1,generation=j.generation+1,
           attempts=j.attempts+1,claimed_at=clock_timestamp(),
           lease_until=clock_timestamp()+interval '20 seconds',
           retry_at=clock_timestamp()+interval '20 seconds' +
                     make_interval(secs => power(2,j.attempts)+random())
         FROM candidate WHERE j.id=candidate.id RETURNING j.id,j.generation,j.payload",
    )
    .bind(worker)
    .fetch_optional(&mut **tx)
    .await?;
    if let Some((id, _, _)) = &claim {
        audit(tx, &worker.to_string(), "job.claim", *id).await?;
    }
    Ok(claim)
}

async fn renew(
    State(app): State<App>,
    Path((id, generation)): Path<(Uuid, i64)>,
    headers: HeaderMap,
) -> Result<StatusCode, ApiError> {
    let (mut tx, worker) = authenticate(&app.db, &headers).await?;
    let renewed = sqlx::query(
        "WITH renewal AS (SELECT clock_timestamp() AS ts)
         UPDATE jobs j SET
           lease_until=LEAST(r.ts+interval '20 seconds',j.claimed_at+interval '120 seconds'),
           retry_at=LEAST(r.ts+interval '20 seconds',j.claimed_at+interval '120 seconds')
                    + make_interval(secs => power(2,j.attempts-1)+random())
         FROM renewal r, sources s
         WHERE j.id=$1 AND j.worker_id=$2 AND j.generation=$3 AND j.state='leased'
           AND j.lease_until>clock_timestamp() AND j.claimed_at+interval '120 seconds'>clock_timestamp()
           AND s.id=j.source_id AND s.authorized",
    ).bind(id).bind(worker).bind(generation).execute(&mut *tx).await.map_err(db_error)?;
    if renewed.rows_affected() != 1 {
        return Err(CONFLICT);
    }
    tx.commit().await.map_err(db_error)?;
    Ok(StatusCode::NO_CONTENT)
}

async fn finish(
    State(app): State<App>,
    Path((id, generation)): Path<(Uuid, i64)>,
    headers: HeaderMap,
    Json(outcome): Json<Outcome>,
) -> Result<StatusCode, ApiError> {
    let (mut tx, worker) = authenticate(&app.db, &headers).await?;
    finish_job(&mut tx, worker, id, generation, outcome).await?;
    tx.commit().await.map_err(db_error)?;
    Ok(StatusCode::NO_CONTENT)
}

#[derive(sqlx::FromRow)]
struct JobState {
    source_id: Uuid,
    state: String,
    expected_sha256: Option<String>,
    attempts: i32,
    lease_active: bool,
    finished_generation: Option<i64>,
}

async fn finish_job(
    tx: &mut Transaction<'_, Postgres>,
    worker: Uuid,
    id: Uuid,
    generation: i64,
    outcome: Outcome,
) -> Result<(), ApiError> {
    sqlx::query("SELECT pg_advisory_xact_lock_shared(2746, 2)")
        .execute(&mut **tx)
        .await
        .map_err(db_error)?;
    let job: Option<JobState> = sqlx::query_as(
        "SELECT j.source_id,j.state,j.expected_sha256,j.attempts,
           COALESCE(j.lease_until>clock_timestamp(),false) AS lease_active,j.finished_generation
         FROM jobs j JOIN sources s ON s.id=j.source_id WHERE j.id=$1
           AND j.worker_id=$2 AND j.generation=$3 AND s.authorized FOR UPDATE OF j",
    )
    .bind(id)
    .bind(worker)
    .bind(generation)
    .fetch_optional(&mut **tx)
    .await
    .map_err(db_error)?;
    let JobState {
        source_id: source,
        state,
        expected_sha256: expected,
        attempts,
        lease_active,
        finished_generation,
    } = job.ok_or(CONFLICT)?;
    // A duplicate finish acknowledges the existing outcome without touching the index.
    if finished_generation == Some(generation) {
        return Ok(());
    }
    if state != "leased" || !lease_active {
        return Err(CONFLICT);
    }
    let next = match outcome {
        Outcome::Retry if attempts < 3 => "pending",
        Outcome::Retry | Outcome::Invalid => "failed",
        Outcome::Evidence(evidence) => {
            let expected = match expected {
                Some(expected) => expected,
                None => {
                    let payload: Vec<u8> =
                        sqlx::query_scalar("SELECT payload FROM jobs WHERE id=$1")
                            .bind(id)
                            .fetch_one(&mut **tx)
                            .await
                            .map_err(db_error)?;
                    sha256(&payload)
                }
            };
            if expected != evidence.sha256
                || evidence.algorithm != ALGORITHM
                || !matches!(evidence.format.as_str(), "Jpeg" | "Png")
                || evidence.width == 0
                || evidence.height == 0
                || u64::from(evidence.width) * u64::from(evidence.height) > MAX_PIXELS
                || evidence
                    .provenance_details
                    .as_ref()
                    .is_some_and(|details| !details.is_bounded())
                || evidence.metadata_claims.len() > 20
                || evidence.metadata_claims.iter().any(|(key, val)| {
                    !matches!(
                        key.as_str(),
                        "Make" | "Model" | "Software" | "Orientation" | "DateTimeOriginal"
                    ) || val.chars().count() > 256
                        || val.chars().any(char::is_control)
                })
            {
                return Err((
                    StatusCode::UNPROCESSABLE_ENTITY,
                    "worker evidence does not match assignment",
                ));
            }
            let json = serde_json::to_value(&evidence).map_err(|_| UNAVAILABLE)?;
            sqlx::query(
                "INSERT INTO assets VALUES($1,$2,$3,$4) ON CONFLICT(sha256) DO UPDATE
                 SET fingerprint=EXCLUDED.fingerprint,algorithm=EXCLUDED.algorithm,
                   evidence=CASE WHEN assets.algorithm=EXCLUDED.algorithm
                     AND jsonb_typeof(assets.evidence)='object' THEN assets.evidence || EXCLUDED.evidence
                     ELSE EXCLUDED.evidence END
                 WHERE assets.algorithm<>EXCLUDED.algorithm
                    OR (jsonb_typeof(assets.evidence->'low_information') IS DISTINCT FROM 'boolean'
                        AND jsonb_typeof(EXCLUDED.evidence->'low_information') = 'boolean')
                    OR (NOT (assets.evidence ? 'provenance_details') AND EXCLUDED.evidence ? 'provenance_details')",
            ).bind(&expected).bind(evidence.fingerprint).bind(ALGORITHM).bind(json)
                .execute(&mut **tx).await.map_err(db_error)?;
            sqlx::query(
                "INSERT INTO observations(source_id,sha256) VALUES($1,$2) ON CONFLICT DO NOTHING",
            )
            .bind(source)
            .bind(&expected)
            .execute(&mut **tx)
            .await
            .map_err(db_error)?;
            "completed"
        }
    };
    let updated = sqlx::query(
        "UPDATE jobs SET state=$2,payload=CASE WHEN $2='pending' THEN payload ELSE ''::bytea END,
           lease_until=NULL,finished_generation=generation,retry_at=clock_timestamp()+make_interval(secs => power(2,attempts-1)+random())
         WHERE id=$1 AND lease_until>clock_timestamp()",
    ).bind(id).bind(next).execute(&mut **tx).await.map_err(db_error)?;
    if updated.rows_affected() != 1 {
        return Err(CONFLICT);
    }
    audit(tx, &worker.to_string(), &format!("job.{next}"), id)
        .await
        .map_err(db_error)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::{body::Body, http::Request};
    use dokslifernia_core::{provenance::Provenance, Evidence};
    use std::sync::Arc;
    use tower::ServiceExt;

    const FIRST: &str = "0b06b3ee64b94905adc3a5da832dd2e2f24d5e47c914441bae04e5fc74dd5f8e";
    const SECOND: &str = "92dab30beb914f508e3538462f34d3355f4a30321da7487286863de6ed178459";

    async fn send(
        router: &Router,
        path: &str,
        token: Option<&str>,
        outcome: Option<&Outcome>,
    ) -> Response {
        let mut builder = Request::post(path);
        if let Some(token) = token {
            builder = builder.header(header::AUTHORIZATION, format!("Bearer {token}"));
        }
        let body = match outcome {
            Some(outcome) => {
                builder = builder.header(header::CONTENT_TYPE, "application/json");
                Body::from(serde_json::to_vec(outcome).unwrap())
            }
            None => Body::empty(),
        };
        router
            .clone()
            .oneshot(builder.body(body).unwrap())
            .await
            .unwrap()
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn crash_reclaim_fencing_and_idempotent_commit(db: PgPool) -> Result<()> {
        for token in [FIRST, SECOND] {
            sqlx::query("INSERT INTO workers(id,token_hash,expires_at) VALUES($1,$2,clock_timestamp()+interval '1 hour')")
                .bind(Uuid::new_v4()).bind(sha256(token.as_bytes())).execute(&db).await?;
        }
        let source = Uuid::new_v4();
        let job = Uuid::new_v4();
        let bytes = b"synthetic queue content";
        let digest = sha256(bytes);
        sqlx::query("INSERT INTO sources(id,label,source_url,license,authorized) VALUES($1,'fixture','https://example.invalid','CC0',true)")
            .bind(source).execute(&db).await?;
        sqlx::query("INSERT INTO jobs(id,source_id,payload,expected_sha256) VALUES($1,$2,$3,$4)")
            .bind(job)
            .bind(source)
            .bind(bytes.as_slice())
            .bind(&digest)
            .execute(&db)
            .await?;
        let router = routes().with_state(App {
            db: db.clone(),
            parser: dokslifernia_core::sandbox::Parser::without_anchors(std::path::Path::new(
                "/unavailable",
            )),
            security: Arc::new(crate::auth::Security::new("http://127.0.0.1:3000".into())?),
        });
        let claim_path = "/internal/v1/claim";
        assert_eq!(
            send(&router, claim_path, None, None).await.status(),
            StatusCode::UNAUTHORIZED
        );
        let ambiguous = Request::post(claim_path)
            .header(header::AUTHORIZATION, format!("Bearer {FIRST}"))
            .header(header::AUTHORIZATION, format!("Bearer {SECOND}"))
            .body(Body::empty())?;
        assert_eq!(
            router.clone().oneshot(ambiguous).await?.status(),
            StatusCode::UNAUTHORIZED
        );
        let untouched: bool = sqlx::query_scalar(
            "SELECT state='pending' AND generation=0 AND worker_id IS NULL FROM jobs WHERE id=$1",
        )
        .bind(job)
        .fetch_one(&db)
        .await?;
        assert!(untouched);

        let (a, b) = tokio::join!(
            send(&router, claim_path, Some(FIRST), None),
            send(&router, claim_path, Some(SECOND), None),
        );
        let (owner, other) = match (a.status(), b.status()) {
            (StatusCode::OK, StatusCode::NO_CONTENT) => (FIRST, SECOND),
            (StatusCode::NO_CONTENT, StatusCode::OK) => (SECOND, FIRST),
            pair => panic!("unexpected claims: {pair:?}"),
        };
        let duplicate = send(&router, claim_path, Some(owner), None).await;
        assert_eq!(duplicate.headers()["x-job-id"], job.to_string());
        assert_eq!(duplicate.headers()["x-generation"], "1");
        let first = format!("/internal/v1/jobs/{job}/1");
        let renewed = format!("{first}/renew");
        assert_eq!(
            send(&router, &renewed, Some(other), None).await.status(),
            StatusCode::CONFLICT
        );
        assert_eq!(
            send(&router, &renewed, Some(owner), None).await.status(),
            StatusCode::NO_CONTENT
        );
        sqlx::query(
            "UPDATE jobs SET claimed_at=clock_timestamp()-interval '110 seconds' WHERE id=$1",
        )
        .bind(job)
        .execute(&db)
        .await?;
        assert_eq!(
            send(&router, &renewed, Some(owner), None).await.status(),
            StatusCode::NO_CONTENT
        );
        let capped: bool = sqlx::query_scalar(
            "SELECT lease_until=claimed_at+interval '120 seconds' AND attempts=1
                    AND generation=1 AND retry_at>lease_until FROM jobs WHERE id=$1",
        )
        .bind(job)
        .fetch_one(&db)
        .await?;
        assert!(capped);
        let future = format!("/internal/v1/jobs/{job}/2/renew");
        assert_eq!(
            send(&router, &future, Some(owner), None).await.status(),
            StatusCode::CONFLICT
        );
        sqlx::query("UPDATE jobs SET lease_until=clock_timestamp()-interval '1 second',retry_at=clock_timestamp()-interval '1 second' WHERE id=$1")
            .bind(job).execute(&db).await?;
        assert_eq!(
            send(&router, &renewed, Some(owner), None).await.status(),
            StatusCode::CONFLICT
        );
        let reclaimed = send(&router, claim_path, Some(other), None).await;
        assert_eq!(reclaimed.headers()["x-generation"], "2");
        let finish = format!("/internal/v1/jobs/{job}/2/finish");
        let mut evidence = Evidence {
            sha256: "a".repeat(64),
            fingerprint: 1,
            algorithm: ALGORITHM.into(),
            format: "Png".into(),
            width: 32,
            height: 32,
            metadata_claims: vec![],
            provenance: Provenance::NotPresent,
            provenance_details: None,
            low_information: None,
        };
        assert_eq!(
            send(
                &router,
                &finish,
                Some(other),
                Some(&Outcome::Evidence(evidence.clone()))
            )
            .await
            .status(),
            StatusCode::UNPROCESSABLE_ENTITY
        );
        evidence.sha256 = digest;
        sqlx::query("INSERT INTO assets VALUES($1,0,$2,'{\"low_information\":\"false\"}')")
            .bind(&evidence.sha256)
            .bind(ALGORITHM)
            .execute(&db)
            .await?;
        evidence.low_information = Some(false);
        let asset_digest = evidence.sha256.clone();
        let outcome = Outcome::Evidence(evidence);
        assert_eq!(
            send(
                &router,
                &format!("{first}/finish"),
                Some(owner),
                Some(&outcome)
            )
            .await
            .status(),
            StatusCode::CONFLICT
        );
        // Simulate a failure after the asset/observation writes and before commit.
        sqlx::query("ALTER TABLE audit_events ADD CONSTRAINT simulated_failure CHECK (action <> 'job.completed')")
            .execute(&db).await?;
        assert_eq!(
            send(&router, &finish, Some(other), Some(&outcome))
                .await
                .status(),
            StatusCode::SERVICE_UNAVAILABLE
        );
        let observations: i64 = sqlx::query_scalar("SELECT count(*) FROM observations")
            .fetch_one(&db)
            .await?;
        assert_eq!(observations, 0);
        sqlx::query("ALTER TABLE audit_events DROP CONSTRAINT simulated_failure")
            .execute(&db)
            .await?;
        for _ in 0..2 {
            assert_eq!(
                send(&router, &finish, Some(other), Some(&outcome))
                    .await
                    .status(),
                StatusCode::NO_CONTENT
            );
        }
        let classified: bool = sqlx::query_scalar(
            "SELECT evidence->'low_information'='false'::jsonb FROM assets WHERE sha256=$1",
        )
        .bind(asset_digest)
        .fetch_one(&db)
        .await?;
        assert!(classified);
        let stored: (String, i32, i64) = sqlx::query_as(
            "SELECT state,attempts,(SELECT count(*) FROM observations) FROM jobs WHERE id=$1",
        )
        .bind(job)
        .fetch_one(&db)
        .await?;
        assert_eq!(stored, ("completed".into(), 2, 1));
        Ok(())
    }
    #[sqlx::test(migrations = "../../migrations")]
    async fn retry_exhaustion_and_revocation(db: PgPool) -> Result<()> {
        let worker = Uuid::new_v4();
        sqlx::query("INSERT INTO workers(id,token_hash,expires_at) VALUES($1,$2,clock_timestamp()+interval '1 hour')")
            .bind(worker).bind(sha256(FIRST.as_bytes())).execute(&db).await?;
        let source = Uuid::new_v4();
        let job = Uuid::new_v4();
        sqlx::query("INSERT INTO sources(id,label,source_url,license,authorized) VALUES($1,'fixture','https://example.invalid','CC0',true)")
            .bind(source).execute(&db).await?;
        sqlx::query("INSERT INTO jobs(id,source_id,payload) VALUES($1,$2,'fixture'::bytea)")
            .bind(job)
            .bind(source)
            .execute(&db)
            .await?;
        let router = routes().with_state(App {
            db: db.clone(),
            parser: dokslifernia_core::sandbox::Parser::without_anchors(std::path::Path::new(
                "/unavailable",
            )),
            security: Arc::new(crate::auth::Security::new("http://127.0.0.1:3000".into())?),
        });
        let claim = "/internal/v1/claim";
        for attempt in 1..=3 {
            let response = send(&router, claim, Some(FIRST), None).await;
            assert_eq!(response.headers()["x-generation"], attempt.to_string());
            let finish = format!("/internal/v1/jobs/{job}/{attempt}/finish");
            assert_eq!(
                send(&router, &finish, Some(FIRST), Some(&Outcome::Retry))
                    .await
                    .status(),
                StatusCode::NO_CONTENT
            );
            assert_eq!(
                send(&router, claim, Some(FIRST), None).await.status(),
                StatusCode::NO_CONTENT
            );
            sqlx::query(
                "UPDATE jobs SET retry_at=clock_timestamp()-interval '1 second' WHERE id=$1",
            )
            .bind(job)
            .execute(&db)
            .await?;
        }
        let terminal: (String, i32) =
            sqlx::query_as("SELECT state,octet_length(payload) FROM jobs WHERE id=$1")
                .bind(job)
                .fetch_one(&db)
                .await?;
        assert_eq!(terminal, ("failed".into(), 0));

        let crashed = Uuid::new_v4();
        sqlx::query(
            "INSERT INTO jobs(id,source_id,payload,state,attempts,generation,worker_id,lease_until)
            VALUES($1,$2,'fixture'::bytea,'leased',3,3,$3,clock_timestamp()-interval '1 second')",
        )
        .bind(crashed)
        .bind(source)
        .bind(worker)
        .execute(&db)
        .await?;
        for _ in 0..2 {
            assert_eq!(
                send(&router, claim, Some(FIRST), None).await.status(),
                StatusCode::NO_CONTENT
            );
        }
        let status: (String, i32, i64) = sqlx::query_as(
            "SELECT state,octet_length(payload),(SELECT count(*) FROM audit_events WHERE action='job.lease_exhausted' AND resource_id=$1::uuid::text) FROM jobs WHERE id=$1",
        ).bind(crashed).fetch_one(&db).await?;
        assert_eq!(status, ("failed".into(), 0, 1));

        revoke(&db, worker).await?;
        assert_eq!(
            send(&router, claim, Some(FIRST), None).await.status(),
            StatusCode::UNAUTHORIZED
        );
        Ok(())
    }
}
