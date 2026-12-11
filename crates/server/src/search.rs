use dokslifernia_core::{Evidence, ALGORITHM, MIN_FINGERPRINT_BITS};
use serde::Serialize;
use sqlx::{PgPool, Row};

const MAX_NEAR_DISTANCE: i64 = 5;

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
    pub perceptual_search: bool,
    pub limitations: &'static [&'static str],
}

pub async fn investigate(db: &PgPool, evidence: Evidence) -> Result<Report, sqlx::Error> {
    let perceptual_search = evidence.algorithm == ALGORITHM
        && evidence.low_information == Some(false)
        && evidence.fingerprint.count_ones() >= MIN_FINGERPRINT_BITS;
    let rows = sqlx::query(
        "WITH ranked AS (
            SELECT a.sha256, CASE WHEN a.sha256=$3 THEN 0
                ELSE bit_count((a.fingerprint # $1)::bit(64)) END AS distance
            FROM assets a
            WHERE (a.sha256=$3 OR ($5 AND a.algorithm=$2
                AND bit_count(a.fingerprint::bit(64)) >= $6
                AND a.evidence->'low_information' = 'false'::jsonb
                AND bit_count((a.fingerprint # $1)::bit(64))<=$4))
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
    .bind(MAX_NEAR_DISTANCE)
    .bind(perceptual_search)
    .bind(i64::from(MIN_FINGERPRINT_BITS))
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
        perceptual_search,
        limitations: &[
            "Only the authorized collection was searched.",
            "The near-match cutoff was checked on a public-domain museum collection; performance can vary on other images.",
            "Source observations are capped at 16 per matching asset.",
            "Observation time records when the index first saw a source and file.",
            "Metadata and publication claims are unverified.",
            "C2PA verification is offline. Remote manifests and live revocation information are unavailable.",
        ],
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use dokslifernia_core::provenance::Provenance;
    use uuid::Uuid;

    #[sqlx::test(migrations = "../../migrations")]
    async fn near_cutoff_preserves_exact_matching_and_source_scope(
        db: PgPool,
    ) -> anyhow::Result<()> {
        let exact = "a".repeat(64);
        let near = "b".repeat(64);
        let query_hash = (1_i64 << 24) - 1;
        let classified = r#"{"low_information":false}"#;
        for (hash, fingerprint, version, authorized, classification) in [
            (exact.clone(), -1_i64, "legacy", true, "{}"),
            (near.clone(), query_hash ^ 31, ALGORITHM, true, classified),
            ("c".repeat(64), query_hash ^ 63, ALGORITHM, true, classified),
            ("d".repeat(64), query_hash, ALGORITHM, false, classified),
            (
                "e".repeat(64),
                query_hash,
                ALGORITHM,
                true,
                r#"{"low_information":true}"#,
            ),
            ("f".repeat(64), query_hash, ALGORITHM, true, "{}"),
            (
                "1".repeat(64),
                query_hash,
                ALGORITHM,
                true,
                r#"{"low_information":null}"#,
            ),
            (
                "2".repeat(64),
                query_hash,
                ALGORITHM,
                true,
                r#"{"low_information":"false"}"#,
            ),
        ] {
            let source = Uuid::new_v4();
            sqlx::query("INSERT INTO sources (id,label,source_url,license,authorized) VALUES ($1,'Fixture','https://example.invalid','CC0',$2)")
                .bind(source).bind(authorized).execute(&db).await?;
            sqlx::query(
                "INSERT INTO assets (sha256,fingerprint,algorithm,evidence) VALUES ($1,$2,$3,$4::jsonb)",
            )
            .bind(&hash)
            .bind(fingerprint)
            .bind(version)
            .bind(classification)
            .execute(&db)
            .await?;
            sqlx::query("INSERT INTO observations (source_id,sha256) VALUES ($1,$2)")
                .bind(source)
                .bind(hash)
                .execute(&db)
                .await?;
        }
        let evidence = Evidence {
            sha256: exact.clone(),
            fingerprint: query_hash,
            algorithm: ALGORITHM.into(),
            format: "JPEG".into(),
            width: 1,
            height: 1,
            metadata_claims: Vec::new(),
            provenance: Provenance::NotPresent,
            provenance_details: None,
            low_information: Some(false),
        };
        let report = investigate(&db, evidence.clone()).await?;
        assert!(report.perceptual_search);
        let found: Vec<_> = report
            .matches
            .iter()
            .map(|m| (m.sha256.as_str(), m.distance))
            .collect();
        assert_eq!(found, [(exact.as_str(), 0), (near.as_str(), 5)]);
        for low in [
            Evidence {
                low_information: Some(true),
                ..evidence.clone()
            },
            Evidence {
                low_information: None,
                ..evidence.clone()
            },
            Evidence {
                algorithm: "legacy".into(),
                ..evidence.clone()
            },
            Evidence {
                fingerprint: 0,
                ..evidence
            },
        ] {
            let report = investigate(&db, low).await?;
            assert!(!report.perceptual_search);
            assert_eq!(report.matches.len(), 1);
            assert_eq!(report.matches[0].sha256, exact);
        }
        Ok(())
    }
}
