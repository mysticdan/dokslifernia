#[path = "benchmark/candidates.rs"]
mod candidates;
#[path = "benchmark/external.rs"]
mod external;
#[path = "benchmark/quality.rs"]
mod quality;
#[path = "benchmark/transforms.rs"]
mod transforms;

use anyhow::{ensure, Context, Result};
use dokslifernia_core::{inspect, sandbox::Parser, sha256, ALGORITHM, MIN_FINGERPRINT_BITS};
use dokslifernia_server::search;
use image::{
    codecs::jpeg::JpegEncoder, imageops::FilterType, DynamicImage, ImageBuffer, ImageFormat, Rgb,
};
use serde::{Deserialize, Serialize};
use serde_json::json;
use sqlx::PgPool;
use std::{
    fs,
    io::{self, BufRead, Cursor, Write},
    path::Path,
    time::Instant,
};
use uuid::Uuid;

#[derive(Serialize, Deserialize)]
struct Query {
    file: String,
    expected: Option<String>,
    kind: String,
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [mode, root, count] if mode == "prepare" => prepare(Path::new(root), count.parse()?),
        [mode, root, count] if mode == "measure" => measure(Path::new(root), count.parse()?).await,
        [mode, root, method, count] if mode == "score-copy-fixtures" => {
            candidates::score(Path::new(root), method, count.parse()?)
        }
        [mode, root, render_mode] if mode == "prepare-copy-study" => {
            transforms::study(Path::new(root), render_mode)
        }
        [mode, root] if mode == "prepare-copy-transforms" => transforms::prepare(Path::new(root)),
        [mode, root, file, sha256] if mode == "probe-copy-rendition" => {
            candidates::probe(Path::new(root), file, sha256)
        }
        [mode, root] if mode == "prepare-reviewed" => prepare_reviewed(Path::new(root), 9),
        [mode, root, offset] if mode == "prepare-reviewed" => {
            prepare_reviewed(Path::new(root), offset.parse()?)
        }
        [mode, root, cohort] if mode == "prepare-external" => {
            external::prepare(Path::new(root), cohort)
        }
        [mode, root, cohort] if mode == "measure-external" => {
            external::measure(Path::new(root), cohort, "queries").await
        }
        [mode, root, cohort] if mode == "measure-copy-quality" => {
            external::measure(Path::new(root), cohort, "quality").await
        }
        [mode, root] if mode == "describe-copy-fixtures" => describe_copy_fixtures(Path::new(root)),
        [mode, root] if mode == "prepare-copy-quality" => quality::prepare(Path::new(root)),
        [mode, root] if mode == "prepare-copy-quality-controls" => {
            quality::controls(Path::new(root))
        }
        _ => anyhow::bail!(
            "use benchmark prepare DIR COUNT, prepare-reviewed DIR [OFFSET], measure DIR COUNT, \
             prepare-external DIR COHORT, measure-external DIR COHORT, describe-copy-fixtures DIR, \
             prepare-copy-quality DIR, prepare-copy-quality-controls DIR, \
             measure-copy-quality DIR COHORT, score-copy-fixtures DIR METHOD COUNT, \
             prepare-copy-transforms DIR, prepare-copy-study DIR historical|approved, or probe-copy-rendition DIR FILE SHA256"
        ),
    }
}

// The C2.1 offline comparison only passes digest-pinned local fixtures here.
// Production decoding and the separate SQL replay still use the isolated parser.
fn describe_copy_fixtures(root: &Path) -> Result<()> {
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let entry: ReviewedFile = serde_json::from_str(&line?)?;
        let row = (|| {
            ensure!(
                Path::new(&entry.file)
                    .components()
                    .all(|part| matches!(part, std::path::Component::Normal(_))),
                "expected a relative fixture path"
            );
            let bytes = verified_reviewed_bytes(root, &entry)?;
            let start = Instant::now();
            let evidence = inspect(&bytes)?;
            let extract_ns = start.elapsed().as_nanos();
            ensure!(
                evidence.sha256 == entry.sha256 && evidence.algorithm == ALGORITHM,
                "unexpected fixture digest or fingerprint version"
            );
            Ok(json!({
                "extract_ns": extract_ns,
                "fingerprint": evidence.fingerprint as u64,
                "eligible": evidence.low_information == Some(false)
                    && evidence.fingerprint.count_ones() >= MIN_FINGERPRINT_BITS,
            }))
        })()
        .unwrap_or_else(|error: anyhow::Error| json!({"error": error.to_string()}));
        writeln!(out, "{row}")?;
        out.flush()?;
    }
    Ok(())
}

fn fixture(index: u32) -> DynamicImage {
    let mut state = index + 1;
    let mut points = [(0, 0, 0, [0u8; 3]); 20];
    for (x, y, radius, color) in &mut points {
        let mut next = || {
            // Reproducible fixture variation; no security properties are required.
            state = state.wrapping_mul(1664525).wrapping_add(1013904223);
            state >> 16
        };
        *x = (next() % 100) as i32;
        *y = (next() % 72) as i32;
        *radius = (next() % 19 + 6) as i32;
        for component in color {
            *component = next() as u8;
        }
    }
    ImageBuffer::from_fn(96, 64, |x, y| {
        let mut color = [20 + (x % 30) as u8, 35 + (y % 48) as u8, 55];
        for (px, py, radius, foreground) in points {
            let distance = (px - x as i32).pow(2) + (py - y as i32).pow(2);
            if distance <= radius.pow(2) {
                color = foreground;
            }
        }
        Rgb(color)
    })
    .into()
}

fn write_image(image: &DynamicImage, output: &Path, jpeg: bool) -> Result<String> {
    write_variant(image, output, jpeg.then_some(65))
}

fn write_variant(image: &DynamicImage, output: &Path, quality: Option<u8>) -> Result<String> {
    let mut buffer = Cursor::new(Vec::new());
    if let Some(quality) = quality {
        JpegEncoder::new_with_quality(&mut buffer, quality).encode_image(image)?;
    } else {
        image.write_to(&mut buffer, ImageFormat::Png)?;
    }
    fs::File::create(output)?.write_all(buffer.get_ref())?;
    Ok(sha256(buffer.get_ref()))
}

fn prepare(root: &Path, count: u32) -> Result<()> {
    ensure!(
        (100..=10_000).contains(&count),
        "fixture count must be in 100..=10000"
    );
    fs::create_dir(root).context("choose a new fixture directory")?;
    fs::create_dir(root.join("images"))?;
    fs::create_dir(root.join("queries"))?;
    let mut entries = Vec::new();
    let mut queries = Vec::new();
    for index in 0..count {
        let image = fixture(index);
        let file = format!("images/{index}.png");
        let hash = write_image(&image, &root.join(&file), false)?;
        entries.push(json!({
            "source_id": Uuid::from_u128(0x4488_2200_3377_5522_0000_0000_0000_0000 + u128::from(index)),
            "label": format!("Generated geometry {index}"),
            "source_url": format!("https://example.invalid/generated/{index}"),
            "rights_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "license": "CC0",
            "review_reference": "Dokslifernia deterministic geometry generator; CC0 synthetic images",
            "non_biometric_reviewed": true,
            "publication_claim": null,
            "sha256": hash,
            "file": file
        }));
        if index % (count / 100) == 0 && queries.len() < 200 {
            let variant = format!("queries/{index}.jpg");
            let resized = image.resize_exact(64, 43, FilterType::Triangle);
            write_image(&resized, &root.join(&variant), true)?;
            queries.push(Query {
                file,
                expected: Some(hash.clone()),
                kind: "exact".into(),
            });
            queries.push(Query {
                file: variant,
                expected: Some(hash),
                kind: "near".into(),
            });
        }
    }
    for i in 0..100 {
        let file = format!("queries/negative-{i}.png");
        write_image(&fixture(50_000 + i), &root.join(&file), false)?;
        queries.push(Query {
            file,
            expected: None,
            kind: "negative".into(),
        });
    }
    serde_json::to_writer(
        fs::File::create(root.join("manifest.json"))?,
        &json!({"version":1,"entries":entries}),
    )?;
    serde_json::to_writer(fs::File::create(root.join("queries.json"))?, &queries)?;
    Ok(())
}

#[derive(Deserialize)]
struct ReviewedFile {
    file: String,
    sha256: String,
}

#[derive(Deserialize)]
struct ReviewedManifest {
    entries: Vec<ReviewedFile>,
}

fn prepare_reviewed(root: &Path, offset: usize) -> Result<()> {
    ensure!(offset < 10, "reviewed sample offset must be 0 through 9");
    let manifest: ReviewedManifest =
        serde_json::from_reader(fs::File::open(root.join("manifest.json"))?)?;
    let negatives: Vec<ReviewedFile> =
        serde_json::from_reader(fs::File::open(root.join("negatives.json"))?)?;
    fs::create_dir_all(root.join("queries"))?;
    let mut queries = Vec::new();
    let count = manifest.entries.len();
    for (i, entry) in manifest.entries.into_iter().enumerate() {
        let bytes = verified_reviewed_bytes(root, &entry)?;
        if count >= 1000 && (i % 10 != offset || queries.len() >= 200) {
            continue;
        }
        let mut reader = image::ImageReader::with_format(Cursor::new(bytes), ImageFormat::Jpeg);
        let mut limits = image::Limits::default();
        limits.max_image_width = Some(400);
        limits.max_image_height = Some(400);
        limits.max_alloc = Some(2 * 1024 * 1024);
        reader.limits(limits);
        let resized = reader.decode()?.resize(240, 240, FilterType::Triangle);
        let variant = format!("queries/{i}.jpg");
        write_image(&resized, &root.join(&variant), true)?;
        queries.push(Query {
            file: entry.file,
            expected: Some(entry.sha256.clone()),
            kind: "exact".into(),
        });
        queries.push(Query {
            file: variant,
            expected: Some(entry.sha256),
            kind: "near".into(),
        });
    }
    for negative in negatives {
        verified_reviewed_bytes(root, &negative)?;
        queries.push(Query {
            file: negative.file,
            expected: None,
            kind: "negative".into(),
        });
    }
    serde_json::to_writer(fs::File::create(root.join("queries.json"))?, &queries)?;
    Ok(())
}

fn verified_reviewed_bytes(root: &Path, entry: &ReviewedFile) -> Result<Vec<u8>> {
    use std::io::Read;
    let mut bytes = Vec::new();
    let limit = dokslifernia_core::MAX_BYTES;
    fs::File::open(root.join(&entry.file))?
        .take(limit as u64 + 1)
        .read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() <= limit && sha256(&bytes) == entry.sha256,
        "reviewed image bytes changed"
    );
    Ok(bytes)
}

async fn measure(root: &Path, expected_size: i64) -> Result<()> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    let actual: i64 = sqlx::query_scalar("SELECT count(*) FROM assets")
        .fetch_one(&db)
        .await?;
    ensure!(
        actual == expected_size,
        "expected {expected_size} indexed assets, actual {actual}"
    );
    let queries: Vec<Query> = serde_json::from_reader(fs::File::open(root.join("queries.json"))?)?;
    let mut exact = 0;
    let mut near = 0;
    let mut negative_hits = Vec::new();
    let mut durations = Vec::new();
    let parser = Parser::from_env()?;
    parser.check().await?;
    for query in &queries {
        let evidence = parser
            .inspect(&fs::read(root.join(&query.file))?)
            .await
            .map_err(|error| anyhow::anyhow!("parser rejected {}: {error:?}", query.file))?;
        let start = Instant::now();
        let report = search::investigate(&db, evidence).await?;
        durations.push(start.elapsed().as_secs_f64() * 1000.0);
        match query.kind.as_str() {
            "exact" => {
                ensure!(
                    query.expected.as_ref() == Some(&report.evidence.sha256),
                    "exact query bytes differ from the indexed digest: {}",
                    query.file
                );
                exact += usize::from(
                    report
                        .matches
                        .first()
                        .is_some_and(|m| Some(&m.sha256) == query.expected.as_ref()),
                )
            }
            "near" => {
                ensure!(
                    query
                        .expected
                        .as_ref()
                        .is_some_and(|digest| *digest != report.evidence.sha256),
                    "near query requires a distinct indexed digest: {}",
                    query.file
                );
                near += usize::from(
                    report
                        .matches
                        .iter()
                        .take(10)
                        .any(|m| Some(&m.sha256) == query.expected.as_ref()),
                )
            }
            "negative" => {
                if let Some(found) = report.matches.first() {
                    negative_hits.push(json!({
                        "query": query.file,
                        "top_sha256": found.sha256,
                        "distance": found.distance,
                    }));
                }
            }
            _ => anyhow::bail!("unexpected query kind"),
        }
    }
    durations.sort_by(f64::total_cmp);
    assert!(!durations.is_empty());
    let output = json!({
        "assets": actual,
        "queries": queries.len(),
        "exact_recall_at_1": exact,
        "near_recall_at_10": near,
        "negative_false_matches": negative_hits.len(),
        "negative_hits": negative_hits,
        "exact_queries": queries.iter().filter(|query| query.kind == "exact").count(),
        "near_queries": queries.iter().filter(|query| query.kind == "near").count(),
        "negative_queries": queries.iter().filter(|query| query.kind == "negative").count(),
        "search_p50_ms": durations[durations.len().div_ceil(2)-1],
        "search_p95_ms": durations[(durations.len()*95).div_ceil(100)-1],
    });
    println!("{}", serde_json::to_string_pretty(&output)?);
    Ok(())
}
