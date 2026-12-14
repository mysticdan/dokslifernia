//! Digest-pinned local research fixtures. No production entry point.
use super::{external, fixture, verified_reviewed_bytes, write_variant, ReviewedFile};
use anyhow::{ensure, Result};
use dokslifernia_core::{sha256, ALGORITHM, MAX_NEAR_DISTANCE};
use image::{imageops::FilterType, DynamicImage, ImageFormat, Rgb, RgbImage};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::{fs, io::Cursor, path::Path};
use uuid::Uuid;

const PILOT: &str = "405a8ba1f5d6a8e986e34a07c3c95a177a05718c6cb4b90b736a8aaa9b7bcfa0";
const SEED: u32 = 271828;
const CELLS: [&str; 4] = ["full-png", "full-jpeg20", "tiny-png", "extreme"];

#[derive(Deserialize)]
struct Pilot {
    items: Vec<Item>,
}

#[derive(Deserialize)]
struct Item {
    object: String,
    image: Uuid,
    sha256: String,
    role: String,
}

#[derive(Serialize)]
pub(super) struct Variant {
    kind: &'static str,
    file: String,
    sha256: String,
    raster: String,
    width: u32,
    height: u32,
    bytes: usize,
}

pub(super) fn observation(
    kind: &'static str,
    file: String,
    bytes: &[u8],
    image: &DynamicImage,
) -> Variant {
    let mut raster = image.width().to_be_bytes().to_vec();
    raster.extend(image.height().to_be_bytes());
    raster.extend(image.to_rgb8().into_raw());
    Variant {
        kind,
        file,
        sha256: sha256(bytes),
        raster: sha256(&raster),
        width: image.width(),
        height: image.height(),
        bytes: bytes.len(),
    }
}

fn variants(
    root: &Path,
    id: &str,
    source: ReviewedFile,
    bytes: &[u8],
    image: &DynamicImage,
) -> Result<Vec<Variant>> {
    let mut rows = vec![observation("original", source.file, bytes, image)];
    for kind in CELLS {
        let (variant, quality) = match kind {
            "full-png" => (DynamicImage::ImageRgb8(image.to_rgb8()), None),
            "full-jpeg20" => (image.clone(), Some(20)),
            "tiny-png" => (image.resize(32, 32, FilterType::Triangle), None),
            "extreme" => external::transform(image, "extreme"),
            _ => unreachable!("fixed quality cells"),
        };
        let extension = if quality.is_some() { "jpg" } else { "png" };
        let file = format!("quality/{id}-{kind}.{extension}");
        let digest = write_variant(&variant, &root.join(&file), quality)?;
        let encoded = verified_reviewed_bytes(
            root,
            &ReviewedFile {
                file: file.clone(),
                sha256: digest,
            },
        )?;
        let decoded = if quality.is_some() {
            external::decode_rendition(&encoded)?
        } else {
            // PNGs in this directory were just generated from bounded rasters.
            image::ImageReader::with_format(Cursor::new(&encoded), ImageFormat::Png).decode()?
        };
        rows.push(observation(kind, file, &encoded, &decoded));
    }
    Ok(rows)
}

fn freeze(root: &Path, inputs: serde_json::Value, sources: Vec<serde_json::Value>) -> Result<()> {
    serde_json::to_writer(
        fs::File::create_new(root.join("quality.json"))?,
        &json!({"version": 1, "algorithm": ALGORITHM, "cutoff": MAX_NEAR_DISTANCE,
                "inputs": inputs, "sources": sources}),
    )?;
    Ok(())
}

pub fn prepare(root: &Path) -> Result<()> {
    let data = fs::read(root.join("external.json"))?;
    ensure!(
        sha256(&data) == PILOT,
        "expected the approved frozen NGA pilot"
    );
    let plan: Pilot = serde_json::from_slice(&data)?;
    fs::create_dir(root.join("quality"))?;
    let mut sources = Vec::new();
    for item in plan.items.into_iter().filter(|item| item.role != "index") {
        let source = ReviewedFile {
            file: format!("images/{}.jpg", item.image),
            sha256: item.sha256,
        };
        let bytes = verified_reviewed_bytes(root, &source)?;
        let decoded = external::decode_rendition(&bytes)?;
        let rows = variants(root, &item.object, source, &bytes, &decoded)?;
        sources.push(json!({"id": item.object, "rows": rows}));
    }
    freeze(root, json!({"pilot_sha256": PILOT}), sources)
}

fn control(stratum: &str, i: u32) -> DynamicImage {
    if stratum == "flat" {
        return RgbImage::from_pixel(256, 192, Rgb([60 + i as u8 * 10; 3])).into();
    }
    let mut image = fixture(SEED)
        .resize_exact(256, 192, FilterType::Triangle)
        .into_rgb8();
    if stratum == "collision" {
        // The coarse raster is shared. The single-channel, one-level detail
        // distinguishes the source rasters and disappears under downsampling.
        let pixel = image.get_pixel_mut(127, 95);
        pixel[0] = (pixel[0] & !1) | i as u8;
    } else {
        let motif = fixture(SEED + i + 1)
            .resize_exact(56, 42, FilterType::Triangle)
            .into_rgb8();
        image::imageops::replace(&mut image, &motif, 100, 75);
    }
    image.into()
}

pub fn controls(root: &Path) -> Result<()> {
    fs::create_dir(root)?;
    fs::create_dir(root.join("images"))?;
    fs::create_dir(root.join("quality"))?;
    let mut sources = Vec::new();
    for (stratum, count) in [("flat", 12), ("shared-template", 12), ("collision", 2)] {
        for i in 0..count {
            let id = format!("{stratum}-{i:02}");
            let file = format!("images/{id}.png");
            let image = control(stratum, i);
            // Keep exact-byte controls distinct from the canonical RGB PNG cell.
            let original = DynamicImage::ImageRgba8(image.to_rgba8());
            let sha256 = write_variant(&original, &root.join(&file), None)?;
            let source = ReviewedFile { file, sha256 };
            let bytes = verified_reviewed_bytes(root, &source)?;
            let rows = variants(root, &id, source, &bytes, &image)?;
            let indexed = i < 6;
            sources.push(json!({"id": id, "stratum": stratum, "indexed": indexed, "rows": rows}));
        }
    }
    freeze(root, json!({"generated_seed": SEED}), sources)
}
