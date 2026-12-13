use super::{verified_reviewed_bytes, write_variant, ReviewedFile};
use anyhow::{ensure, Context, Result};
use dokslifernia_core::{
    distance, sandbox::Parser, sha256, ALGORITHM, MAX_NEAR_DISTANCE, MIN_FINGERPRINT_BITS,
};
use dokslifernia_server::search;
use image::{
    imageops::{self, FilterType},
    DynamicImage, GenericImageView, ImageDecoder, ImageFormat, Rgb, RgbImage,
};
use serde::{Deserialize, Serialize};
use serde_json::json;
use sqlx::PgPool;
use std::{collections::BTreeMap, fs, io::Cursor, path::Path, time::Instant};
use uuid::Uuid;

const TRANSFORMS: [&str; 8] = [
    "resize",
    "jpeg",
    "resize-jpeg",
    "crop",
    "overlay",
    "screenshot",
    "rotation",
    "extreme",
];

#[derive(Deserialize)]
struct Plan {
    items: Vec<Item>,
}

#[derive(Deserialize)]
struct Item {
    object: String,
    image: Uuid,
    sha256: String,
    role: String,
}

#[derive(Deserialize, Serialize)]
struct ExternalQuery {
    id: String,
    kind: String,
    file: String,
    sha256: String,
    expected: Option<String>,
}

fn load_plan(root: &Path, cohort: &str) -> Result<(Plan, String)> {
    ensure!(
        matches!(cohort, "tuning" | "validation"),
        "select tuning or validation"
    );
    let bytes = fs::read(root.join("external.json"))?;
    Ok((serde_json::from_slice(&bytes)?, sha256(&bytes)))
}

pub(super) fn transform(original: &DynamicImage, kind: &str) -> (DynamicImage, Option<u8>) {
    let (width, height) = original.dimensions();
    let resize = || original.resize(240, 240, FilterType::Triangle);
    match kind {
        "resize" => (resize(), None),
        "jpeg" => (original.clone(), Some(65)),
        "resize-jpeg" => (resize(), Some(65)),
        "crop" => {
            let dx = width / 10;
            let dy = height / 10;
            (
                original.crop_imm(dx, dy, width - 2 * dx, height - 2 * dy),
                None,
            )
        }
        "overlay" => {
            let mut output = original.to_rgb8();
            for (_, y, pixel) in output.enumerate_pixels_mut() {
                if y >= height * 85 / 100 {
                    *pixel = Rgb([30, 30, 30]);
                }
            }
            (output.into(), None)
        }
        "screenshot" => {
            let mut output = RgbImage::from_pixel(width + 48, height + 80, Rgb([235, 235, 235]));
            let header = RgbImage::from_pixel(width + 48, 32, Rgb([46, 52, 59]));
            imageops::replace(&mut output, &header, 0, 0);
            imageops::replace(&mut output, &original.to_rgb8(), 24, 56);
            (output.into(), None)
        }
        "rotation" => (original.rotate90(), None),
        "extreme" => (original.resize(32, 32, FilterType::Triangle), Some(20)),
        _ => unreachable!("fixed transform list"),
    }
}

pub(super) fn decode_rendition(bytes: &[u8]) -> Result<DynamicImage> {
    let mut reader = image::ImageReader::with_format(Cursor::new(bytes), ImageFormat::Jpeg);
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(400);
    limits.max_image_height = Some(400);
    limits.max_alloc = Some(2 * 1024 * 1024);
    reader.limits(limits);
    let mut decoder = reader.into_decoder()?;
    let orientation = decoder.orientation()?;
    let mut original = DynamicImage::from_decoder(decoder)?;
    original.apply_orientation(orientation);
    Ok(original)
}

pub fn prepare(root: &Path, cohort: &str) -> Result<()> {
    let (plan, plan_sha256) = load_plan(root, cohort)?;
    let directory = format!("queries-{cohort}");
    fs::create_dir(root.join(&directory)).context("use a new frozen query directory")?;
    let mut queries = Vec::new();
    let positive_role = format!("{cohort}-positive");
    let negative_role = format!("{cohort}-negative");
    for item in plan.items {
        if item.role != positive_role && item.role != negative_role {
            continue;
        }
        ensure!(
            !item.object.is_empty() && item.object.bytes().all(|b| b.is_ascii_digit()),
            "invalid NGA object ID"
        );
        let source = ReviewedFile {
            file: format!("images/{}.jpg", item.image),
            sha256: item.sha256.clone(),
        };
        let bytes = verified_reviewed_bytes(root, &source)?;
        let positive = item.role == positive_role;
        let kind = if positive { "exact" } else { "negative" };
        queries.push(ExternalQuery {
            id: format!("{}-{kind}", item.object),
            kind: kind.into(),
            file: source.file,
            sha256: item.sha256.clone(),
            expected: positive.then(|| item.sha256.clone()),
        });
        if !positive {
            continue;
        }
        let original = decode_rendition(&bytes)?;
        for kind in TRANSFORMS {
            let id = format!("{}-{kind}", item.object);
            let (variant, quality) = transform(&original, kind);
            let extension = if quality.is_some() { "jpg" } else { "png" };
            let file = format!("{directory}/{id}.{extension}");
            let digest = write_variant(&variant, &root.join(&file), quality)?;
            queries.push(ExternalQuery {
                id,
                kind: kind.into(),
                file,
                sha256: digest,
                expected: Some(item.sha256.clone()),
            });
        }
    }
    ensure!(!queries.is_empty(), "empty frozen query cohort");
    serde_json::to_writer(
        fs::File::create_new(root.join(format!("{directory}.json")))?,
        &json!({ "plan_sha256": plan_sha256, "rows": queries }),
    )?;
    Ok(())
}

#[derive(Deserialize)]
struct QuerySet {
    plan_sha256: String,
    rows: Vec<ExternalQuery>,
}

#[derive(Debug, PartialEq, Eq, sqlx::FromRow)]
struct Indexed {
    sha256: String,
    fingerprint: i64,
    algorithm: String,
    classified: bool,
    sources: Vec<Uuid>,
}

async fn index(db: &PgPool) -> Result<BTreeMap<String, Indexed>> {
    let entries: Vec<Indexed> = sqlx::query_as(
        "SELECT a.sha256, a.fingerprint, a.algorithm,
            coalesce(a.evidence->'low_information' = 'false'::jsonb, false) AS classified,
            ARRAY(SELECT s.id FROM observations o JOIN sources s ON s.id=o.source_id
                  WHERE o.sha256=a.sha256 AND s.authorized ORDER BY s.id) AS sources
         FROM assets a",
    )
    .fetch_all(db)
    .await?;
    Ok(entries.into_iter().map(|a| (a.sha256.clone(), a)).collect())
}

async fn observe(
    root: &Path,
    db: &PgPool,
    parser: &Parser,
    index: &BTreeMap<String, Indexed>,
    query: &ExternalQuery,
) -> Result<serde_json::Value> {
    let bytes = verified_reviewed_bytes(
        root,
        &ReviewedFile {
            file: query.file.clone(),
            sha256: query.sha256.clone(),
        },
    )
    .context("query read or digest")?;
    ensure!(
        index.contains_key(&query.sha256) == (query.kind == "exact"),
        "only exact queries may use indexed bytes"
    );
    let evidence = parser
        .inspect(&bytes)
        .await
        .map_err(|_| anyhow::anyhow!("isolated parser rejected query"))?;
    ensure!(
        evidence.sha256 == query.sha256 && evidence.algorithm == ALGORITHM,
        "unexpected parser digest or fingerprint version"
    );
    let target = query.expected.as_ref().and_then(|sha| index.get(sha));
    let target_distance = target.map(|asset| distance(asset.fingerprint, evidence.fingerprint));
    let target_eligible = target.map(|asset| {
        asset.classified
            && asset.algorithm == ALGORITHM
            && asset.fingerprint.count_ones() >= MIN_FINGERPRINT_BITS
    });
    let start = Instant::now();
    let report = search::investigate(db, evidence)
        .await
        .context("SQL search failed")?;
    let duration = start.elapsed().as_secs_f64() * 1000.0;
    let matches: Vec<_> = report
        .matches
        .iter()
        .map(|m| json!({ "sha256": m.sha256, "distance": m.distance }))
        .collect();
    Ok(
        json!({ "id": query.id, "sha256": query.sha256, "ms": duration, "matches": matches,
               "perceptual": report.perceptual_search, "target_distance": target_distance,
               "target_eligible": target_eligible }),
    )
}

pub async fn measure(root: &Path, cohort: &str, prefix: &str) -> Result<()> {
    let (plan, plan_sha256) = load_plan(root, cohort)?;
    let data = fs::read(root.join(format!("{prefix}-{cohort}.json")))?;
    let queries: QuerySet = serde_json::from_slice(&data)?;
    ensure!(
        queries.plan_sha256 == plan_sha256,
        "query set uses another external plan"
    );
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    let assets = index(&db).await?;
    let expected: Vec<_> = plan
        .items
        .iter()
        .filter(|item| !item.role.ends_with("-negative"))
        .collect();
    ensure!(
        assets.len() == expected.len()
            && expected.iter().all(|item| assets
                .get(&item.sha256)
                .is_some_and(|entry| entry.sources == [item.image])),
        "index must contain exactly the frozen digests and their authorized NGA sources"
    );
    let parser = Parser::from_env()?;
    parser.check().await?;
    let mut rows = Vec::new();
    for query in &queries.rows {
        let row = observe(root, &db, &parser, &assets, query).await.unwrap_or_else(|error| {
            json!({ "id": query.id, "sha256": query.sha256, "error": error.to_string() })
        });
        rows.push(row);
    }
    ensure!(
        index(&db).await? == assets,
        "index changed during evaluation"
    );
    println!(
        "{}",
        serde_json::to_string(&json!({
            "revision": std::env::var("DOKSLIFERNIA_BENCH_REVISION")?,
            "plan_sha256": plan_sha256, "queries_sha256": sha256(&data), "cohort": cohort,
            "assets": assets.len(),
            "index_sha256": sha256(assets.keys().cloned().collect::<Vec<_>>().join("\n").as_bytes()),
            "algorithm": ALGORITHM, "cutoff": MAX_NEAR_DISTANCE, "rows": rows,
        }))?
    );
    ensure!(
        rows.iter().all(|row| row.get("error").is_none()),
        "external query failures were retained"
    );
    Ok(())
}
