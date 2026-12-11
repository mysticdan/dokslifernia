use sqlx::{PgPool, Row};
use std::time::Duration;
use uuid::Uuid;
#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    let worker = Uuid::new_v4();
    loop {
        sqlx::query("UPDATE jobs SET state='failed',payload=''::bytea WHERE state='leased' AND lease_until<=clock_timestamp() AND attempts>=3").execute(&db).await?;
        let job=sqlx::query("WITH candidate AS (SELECT j.id FROM jobs j JOIN sources s ON s.id=j.source_id WHERE s.authorized AND j.attempts<3 AND (j.state='pending' OR (j.state='leased' AND j.lease_until<=clock_timestamp())) ORDER BY j.created_at FOR UPDATE OF j SKIP LOCKED LIMIT 1) UPDATE jobs j SET state='leased',worker_id=$1,generation=generation+1,attempts=attempts+1,lease_until=clock_timestamp()+interval '60 seconds' FROM candidate c WHERE j.id=c.id RETURNING j.id,j.source_id,j.generation,j.payload").bind(worker).fetch_optional(&db).await?;
        let Some(job) = job else {
            tokio::time::sleep(Duration::from_secs(1)).await;
            continue;
        };
        let id: Uuid = job.get("id");
        let source: Uuid = job.get("source_id");
        let gen: i64 = job.get("generation");
        let payload: Vec<u8> = job.get("payload");
        let evidence =
            tokio::task::spawn_blocking(move || dokslifernia_core::inspect(&payload)).await?;
        let mut tx = db.begin().await?;
        let valid=sqlx::query("SELECT j.id FROM jobs j JOIN sources s ON s.id=j.source_id WHERE j.id=$1 AND j.worker_id=$2 AND j.generation=$3 AND j.state='leased' AND j.lease_until>clock_timestamp() AND s.authorized FOR UPDATE OF j,s").bind(id).bind(worker).bind(gen).fetch_optional(&mut *tx).await?;
        if valid.is_none() {
            tx.rollback().await?;
            continue;
        }
        let state = match evidence {
            Ok(e) => {
                sqlx::query("INSERT INTO assets VALUES($1,$2,$3,$4) ON CONFLICT(sha256) DO UPDATE SET fingerprint=EXCLUDED.fingerprint, algorithm=EXCLUDED.algorithm, evidence=EXCLUDED.evidence WHERE assets.algorithm<>EXCLUDED.algorithm").bind(&e.sha256).bind(e.fingerprint).bind(&e.algorithm).bind(serde_json::to_value(&e)?).execute(&mut *tx).await?;
                sqlx::query("INSERT INTO observations(source_id,sha256) VALUES($1,$2) ON CONFLICT DO NOTHING").bind(source).bind(&e.sha256).execute(&mut *tx).await?;
                "completed"
            }
            Err(_) => "failed",
        };
        sqlx::query("UPDATE jobs SET state=$2,payload=''::bytea WHERE id=$1")
            .bind(id)
            .bind(state)
            .execute(&mut *tx)
            .await?;
        tx.commit().await?;
    }
}
