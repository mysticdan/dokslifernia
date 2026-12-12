use anyhow::{ensure, Context, Result};
use dokslifernia_core::{sha256, MAX_BYTES};
use serde::Deserialize;
use serde_json::json;
use std::{
    fs::File,
    io::Read,
    path::{Component, Path, PathBuf},
};
use uuid::Uuid;

const INPUT_LIMIT: usize = 16 * 1024 * 1024;
const AIC_RIGHTS: &str = "https://www.artic.edu/open-access/open-access-images";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Review {
    response: PathBuf,
    file: PathBuf,
    review_reference: String,
    non_biometric_reviewed: bool,
}

#[derive(Deserialize)]
struct ApiResponse {
    data: Artwork,
}

#[derive(Deserialize)]
struct Artwork {
    id: u64,
    title: String,
    is_public_domain: bool,
    image_id: Option<Uuid>,
}

fn main() -> Result<()> {
    let path = std::env::args_os()
        .nth(1)
        .context("use aic_manifest REVIEW.json")?;
    let path = Path::new(&path).canonicalize()?;
    let root = path.parent().context("review directory missing")?;
    let review: Vec<Review> = serde_json::from_slice(&read_limited(&path, INPUT_LIMIT)?)?;
    ensure!((1..=20_000).contains(&review.len()), "invalid review count");
    let mut entries = Vec::new();
    for item in review {
        ensure!(
            item.non_biometric_reviewed
                && !item.review_reference.trim().is_empty()
                && item.review_reference.len() <= 512
                && !item.review_reference.chars().any(char::is_control),
            "item lacks a valid non-biometric review reference"
        );
        let response = relative(root, &item.response)?;
        let artwork: ApiResponse = serde_json::from_slice(&read_limited(&response, INPUT_LIMIT)?)?;
        let Artwork {
            id,
            title,
            is_public_domain,
            image_id,
        } = artwork.data;
        let image_id = image_id.context("artwork is missing a collection image")?;
        ensure!(
            (1..=u64::from(u32::MAX)).contains(&id) && is_public_domain,
            "artwork {id} lacks public-domain eligibility"
        );
        ensure!(
            item.file
                .file_stem()
                .is_some_and(|name| name == image_id.to_string().as_str()),
            "asset name must match collection image ID"
        );
        let data = read_limited(&relative(root, &item.file)?, MAX_BYTES)?;
        ensure!(!data.is_empty(), "collection image is empty");
        let source_id = Uuid::from_u128(0xb1b1_15e7_12a1_4c95_a6fa_0000_0000_0000 | u128::from(id));
        entries.push(json!({
            "source_id": source_id,
            "label": title.chars().filter(|c| !c.is_control()).collect::<String>(),
            "source_url": format!("https://www.artic.edu/artworks/{id}"),
            "rights_url": AIC_RIGHTS,
            "license": "CC0",
            "review_reference": item.review_reference,
            "non_biometric_reviewed": true,
            "publication_claim": null,
            "sha256": sha256(&data),
            "file": item.file,
        }));
    }
    serde_json::to_writer_pretty(
        std::io::stdout().lock(),
        &json!({"version":1,"entries":entries}),
    )?;
    Ok(())
}

fn relative(root: &Path, path: &Path) -> Result<PathBuf> {
    ensure!(
        path.components().all(|c| matches!(c, Component::Normal(_))),
        "expected a relative staged path"
    );
    let path = root.join(path).canonicalize()?;
    ensure!(
        path.starts_with(root),
        "staged path escapes review directory"
    );
    Ok(path)
}

fn read_limited(path: &Path, max: usize) -> Result<Vec<u8>> {
    ensure!(path.metadata()?.is_file(), "expected regular staged file");
    let mut bytes = Vec::new();
    File::open(path)?
        .take(max as u64 + 1)
        .read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= max, "staged file exceeds size limit");
    Ok(bytes)
}
