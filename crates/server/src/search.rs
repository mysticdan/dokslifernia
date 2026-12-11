use dokslifernia_core::{Evidence, ALGORITHM};
use serde::Serialize;
use sqlx::{PgPool, Row};

#[derive(Serialize)]
pub struct Observation {
    pub source_url: String,
    pub license: String,
    pub first_observed_at: String,
    pub publication_claim: Option<String>,
}

#[derive(Serialize)]
pub struct Match {
    pub sha256: String,
    pub distance: i64,
    pub observations: Vec<Observation>,
}

#[derive(Serialize)]
pub struct Report {
    pub schema_version: &'static str,
    pub evidence: Evidence,
    pub matches: Vec<Match>,
    pub factual_authenticity: &'static str,
    pub limitations: &'static [&'static str],
}

pub async fn investigate(db: &PgPool, evidence: Evidence) -> Result<Report, sqlx::Error> {
    let rows = sqlx::query(
        "WITH ranked AS (
            SELECT a.sha256, CASE WHEN a.sha256=$3 THEN 0
                ELSE bit_count((a.fingerprint # $1)::bit(64)) END AS distance
            FROM assets a
            WHERE (a.sha256=$3 OR (a.algorithm=$2 AND bit_count((a.fingerprint # $1)::bit(64))<=8))
                AND EXISTS (SELECT 1 FROM observations o JOIN sources s ON s.id=o.source_id
                            WHERE o.sha256=a.sha256 AND s.authorized)
            ORDER BY (a.sha256=$3) DESC,distance,a.sha256 LIMIT 50
        )
        SELECT r.sha256, r.distance, source.source_url, source.license,
               source.observed, source.publication_claim
        FROM ranked r
        CROSS JOIN LATERAL (
            SELECT s.source_url, s.license, o.first_observed_at::text AS observed,
                   s.publication_claim, s.id
            FROM observations o JOIN sources s ON s.id=o.source_id
            WHERE o.sha256=r.sha256 AND s.authorized
            ORDER BY o.first_observed_at,s.id LIMIT 16
        ) source
        ORDER BY (r.sha256=$3) DESC,r.distance,r.sha256,source.observed,source.id",
    )
    .bind(evidence.fingerprint)
    .bind(ALGORITHM)
    .bind(&evidence.sha256)
    .fetch_all(db)
    .await?;
    let mut matches: Vec<Match> = Vec::new();
    for row in rows {
        let sha256: String = row.try_get("sha256")?;
        if matches.last().is_none_or(|m| m.sha256 != sha256) {
            matches.push(Match {
                sha256,
                distance: row.try_get("distance")?,
                observations: Vec::new(),
            });
        }
        if let Some(found) = matches.last_mut() {
            found.observations.push(Observation {
                source_url: row.try_get("source_url")?,
                license: row.try_get("license")?,
                first_observed_at: row.try_get("observed")?,
                publication_claim: row.try_get("publication_claim")?,
            });
        }
    }
    Ok(Report {
        schema_version: "0.2",
        evidence,
        matches,
        factual_authenticity: "undetermined",
        limitations: &[
            "Only the authorized collection was searched.",
            "The similarity threshold is uncalibrated.",
            "Source observations are capped at 16 per matching asset.",
            "Observation time records when the index first saw a source and file.",
            "Metadata and publication claims are unverified.",
            "C2PA verification is offline. Remote manifests and live revocation information are unavailable.",
        ],
    })
}
