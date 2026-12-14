//! Single-threaded benchmark over digest-pinned, approved local fixtures.
#[path = "wavelet.rs"]
mod wavelet;

use super::{verified_reviewed_bytes, ReviewedFile};
use anyhow::{ensure, Context, Result};
use dokslifernia_core::{inspect, ALGORITHM, MIN_FINGERPRINT_BITS};
use image::{
    imageops::{grayscale, FilterType},
    DynamicImage, GrayImage, ImageDecoder, ImageFormat, ImageReader, RgbImage,
};
use serde::Serialize;
use serde_json::json;
use std::{
    cmp::Reverse,
    f64::consts::PI,
    fs,
    io::{self, BufRead, Cursor, Write},
    mem::size_of,
    path::{Component, Path},
    sync::OnceLock,
    time::Instant,
};

const SIZE: usize = 32;
const LOW: usize = 6;
const CELLS: usize = 4;
const RAW_CAP: usize = 100;

fn baseline(bytes: &[u8]) -> Result<Option<u64>> {
    let evidence = inspect(bytes)?;
    ensure!(
        evidence.algorithm == ALGORITHM,
        "fingerprint version changed"
    );
    Ok((evidence.low_information == Some(false)
        && evidence.fingerprint.count_ones() >= MIN_FINGERPRINT_BITS)
        .then_some(evidence.fingerprint as u64))
}

pub(super) fn decode_fixture(bytes: &[u8]) -> Result<DynamicImage> {
    let format = image::guess_format(bytes)?;
    ensure!(matches!(format, ImageFormat::Jpeg | ImageFormat::Png));
    // The reviewed renditions are at most 400 pixels on either axis.
    // The historical screenshot adds at most 80 pixels.
    let mut reader = ImageReader::with_format(Cursor::new(bytes), format);
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(480);
    limits.max_image_height = Some(480);
    limits.max_alloc = Some(4 * 1024 * 1024);
    reader.limits(limits.clone());
    let mut decoder = reader.into_decoder()?;
    limits.reserve(decoder.total_bytes())?;
    decoder.set_limits(limits)?;
    let orientation = decoder.orientation()?;
    let mut image = DynamicImage::from_decoder(decoder)?;
    image.apply_orientation(orientation);
    Ok(image)
}

fn coarse_image(bytes: &[u8]) -> Result<RgbImage> {
    Ok(decode_fixture(bytes)?
        .resize_exact(SIZE as u32, SIZE as u32, FilterType::Triangle)
        .into_rgb8())
}

fn admitted(luma: &GrayImage) -> bool {
    let (lo, hi) = luma
        .iter()
        .fold((255, 0), |(lo, hi), &value| (lo.min(value), hi.max(value)));
    hi - lo > 8
}

fn continuous_dct(luma: &GrayImage) -> [i16; LOW * LOW - 1] {
    static BASIS: OnceLock<[[f64; SIZE]; LOW]> = OnceLock::new();
    let basis = BASIS.get_or_init(|| {
        std::array::from_fn(|k| {
            let weight = if k == 0 { 1.0 } else { 2.0_f64.sqrt() } / (SIZE as f64).sqrt();
            std::array::from_fn(|x| {
                weight * (PI * k as f64 * (2 * x + 1) as f64 / (2 * SIZE) as f64).cos()
            })
        })
    });
    let mut horizontal = [[0.; LOW]; SIZE];
    for (pixels, row) in luma.chunks_exact(SIZE).zip(&mut horizontal) {
        for (value, axis) in row.iter_mut().zip(basis) {
            *value = pixels
                .iter()
                .zip(axis)
                .map(|(&p, &w)| f64::from(p) * w)
                .sum();
        }
    }
    let ac: [f64; LOW * LOW - 1] = std::array::from_fn(|i| {
        let v = (i + 1) / LOW;
        let u = (i + 1) % LOW;
        horizontal
            .iter()
            .zip(&basis[v])
            .map(|(row, &w)| row[u] * w)
            .sum()
    });
    let norm = ac.iter().map(|v| v * v).sum::<f64>().sqrt();
    if norm < 1.0 {
        return [0; LOW * LOW - 1];
    }
    ac.map(|v| (v / norm * 16_384.0).round() as i16)
}

fn spatial_rgb(coarse: &RgbImage) -> [i16; CELLS * CELLS * 3] {
    let mut cells = [0; CELLS * CELLS * 3];
    let block = SIZE / CELLS;
    for (x, y, pixel) in coarse.enumerate_pixels() {
        let cell = (y as usize / block * CELLS + x as usize / block) * 3;
        for (value, sample) in cells[cell..cell + 3].iter_mut().zip(pixel.0) {
            *value += i16::from(sample);
        }
    }
    cells
}

fn squared_distance<const N: usize>(a: &[i16; N], b: &[i16; N]) -> i64 {
    a.iter()
        .zip(b)
        .map(|(&a, &b)| {
            let difference = i64::from(a) - i64::from(b);
            difference * difference
        })
        .sum()
}

struct Entry<T> {
    digest: [u8; 32],
    value: Option<T>,
}

#[derive(Serialize)]
struct Ranking {
    ranks: Vec<(usize, i64)>,
    eligible_count: usize,
    top_ties: usize,
}

fn rank<T>(
    query: &Entry<T>,
    gallery: &[Entry<T>],
    exact: bool,
    distance: impl Fn(&T, &T) -> i64,
) -> Ranking {
    let mut ranks = Vec::with_capacity(gallery.len());
    for (i, candidate) in gallery.iter().enumerate() {
        if exact && query.digest == candidate.digest {
            ranks.push((i, 1));
        } else if let (Some(q), Some(c)) = (&query.value, &candidate.value) {
            ranks.push((i, -distance(q, c)));
        }
    }
    ranks.sort_unstable_by_key(|&(i, score)| (Reverse(score), i));
    let eligible_count = ranks.len();
    let top_ties = ranks.first().map_or(0, |first| {
        ranks.iter().take_while(|r| r.1 == first.1).count()
    });
    ranks.truncate(RAW_CAP);
    Ranking {
        ranks,
        eligible_count,
        top_ties,
    }
}

pub(super) fn fixture_data(root: &Path, spec: &ReviewedFile) -> Result<Vec<u8>> {
    let path = Path::new(&spec.file);
    ensure!(
        path.components()
            .all(|part| matches!(part, Component::Normal(_)))
            && fs::canonicalize(root.join(path))?.starts_with(root),
        "expected a local fixture path inside staging"
    );
    verified_reviewed_bytes(root, spec)
}

pub(super) fn probe(root: &Path, file: &str, sha256: &str) -> Result<()> {
    let bytes = fixture_data(
        &fs::canonicalize(root)?,
        &ReviewedFile {
            file: file.into(),
            sha256: sha256.into(),
        },
    )?;
    let image = decode_fixture(&bytes)?;
    println!(
        "{}",
        json!({"width": image.width(), "height": image.height(), "bytes": bytes.len(),
               "format": if bytes.starts_with(b"\x89PNG\r\n\x1a\n") { "png" } else { "jpeg" }})
    );
    Ok(())
}

fn describe<T>(
    line: &str,
    root: &Path,
    extractor: &impl Fn(&[u8]) -> Result<Option<T>>,
) -> Result<(Entry<T>, u128)> {
    let spec: ReviewedFile = serde_json::from_str(line)?;
    let digest = <[u8; 32]>::try_from(hex::decode(&spec.sha256)?.as_slice())
        .map_err(|_| anyhow::anyhow!("invalid fixture digest length"))?;
    let bytes = fixture_data(root, &spec)?;
    let start = Instant::now();
    let value = extractor(&bytes)?;
    Ok((Entry { digest, value }, start.elapsed().as_nanos()))
}

fn serve<T>(
    root: &Path,
    count: usize,
    exact: bool,
    extractor: impl Fn(&[u8]) -> Result<Option<T>>,
    distance: impl Fn(&T, &T) -> i64,
) -> Result<()> {
    let root = fs::canonicalize(root)?;
    let mut input = io::stdin().lock().lines();
    let mut output = io::stdout().lock();
    let mut gallery: Vec<Entry<T>> = Vec::with_capacity(count);
    // A malformed or changed gallery invalidates the run. Query failures get individual rows.
    for _ in 0..count {
        let line = input.next().context("missing gallery entry")??;
        let (row, extract_ns) = describe(&line, &root, &extractor)?;
        ensure!(
            gallery
                .last()
                .is_none_or(|previous| previous.digest < row.digest),
            "gallery must be in unique digest order"
        );
        writeln!(
            output,
            "{}",
            json!({"eligible": row.value.is_some(), "extract_ns": extract_ns})
        )?;
        output.flush()?;
        gallery.push(row);
    }
    writeln!(
        output,
        "{}",
        json!({
            "descriptor_bytes_per_record": size_of::<T>(),
            "gallery_payload_bytes": count * size_of::<T>(),
            "gallery_reserved_bytes": gallery.capacity() * size_of::<Entry<T>>()
        })
    )?;
    output.flush()?;
    for line in input {
        let response = match describe(&line?, &root, &extractor) {
            Ok((query, extract_ns)) => {
                let start = Instant::now();
                let ranking = rank(&query, &gallery, exact, &distance);
                let retrieve_ns = start.elapsed().as_nanos();
                json!({"eligible": query.value.is_some(), "extract_ns": extract_ns,
                    "retrieve_ns": retrieve_ns, "ranking": ranking})
            }
            Err(error) => json!({"error": error.to_string()}),
        };
        writeln!(output, "{response}")?;
        output.flush()?;
    }
    Ok(())
}

pub(super) fn score(root: &Path, method: &str, count: usize) -> Result<()> {
    ensure!(
        matches!(count, 14 | 1000),
        "expected a frozen development gallery"
    );
    match method {
        "phash" => serve(root, count, true, baseline, |a, b| {
            i64::from((a ^ b).count_ones())
        }),
        "dct" => serve(
            root,
            count,
            false,
            |bytes| {
                let luma = grayscale(&coarse_image(bytes)?);
                let features = admitted(&luma).then(|| continuous_dct(&luma));
                Ok(features.filter(|values| values.iter().any(|&v| v != 0)))
            },
            squared_distance,
        ),
        "rgb" => serve(
            root,
            count,
            false,
            |bytes| {
                let image = coarse_image(bytes)?;
                Ok(admitted(&grayscale(&image)).then(|| spatial_rgb(&image)))
            },
            squared_distance,
        ),
        "haar-v1" => serve(root, count, false, wavelet::describe, squared_distance),
        _ => anyhow::bail!("expected phash, dct, rgb or haar-v1"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::Rgb;

    #[test]
    fn dct_removes_dc_and_preserves_orientation_and_polarity() {
        let image = |horizontal, offset, scale| {
            GrayImage::from_fn(32, 32, |x, y| {
                let coordinate = if horizontal { x } else { y };
                image::Luma([(offset + scale * coordinate as i32) as u8])
            })
        };
        let horizontal = continuous_dct(&image(true, 20, 2));
        assert_eq!(horizontal, continuous_dct(&image(true, 40, 4)));
        assert!(horizontal[0] < 0);
        let vertical = continuous_dct(&image(false, 20, 2));
        assert_eq!(horizontal[0], vertical[LOW - 1]);
        assert_eq!(horizontal[LOW - 1], 0);
        assert!(squared_distance(&horizontal, &vertical) > 0);
        assert_eq!(horizontal.map(|v| -v), continuous_dct(&image(true, 82, -2)));
        let flat = image(true, 20, 0);
        assert!(!admitted(&flat));
        assert_eq!(continuous_dct(&flat), [0; LOW * LOW - 1]);
    }

    #[test]
    fn rgb_keeps_cell_position_and_channel_order() {
        let raster = |column| {
            RgbImage::from_fn(32, 32, |x, y| {
                if x / 8 == column && y < 8 {
                    Rgb([255, 17, 4])
                } else {
                    Rgb([0; 3])
                }
            })
        };
        let left = spatial_rgb(&raster(0));
        let right = spatial_rgb(&raster(1));
        assert!(admitted(&grayscale(&raster(0))));
        assert_eq!(&left[..6], &[16_320, 1088, 256, 0, 0, 0]);
        assert_eq!(&right[..6], &[0, 0, 0, 16_320, 1088, 256]);
        assert_eq!(
            squared_distance(&left, &right),
            2 * (16_320_i64.pow(2) + 1088_i64.pow(2) + 256_i64.pow(2))
        );
        assert_eq!(squared_distance(&left, &left), 0);
    }

    #[test]
    fn ranking_caps_and_preserves_digest_order_without_candidate_exact_override() {
        let entry = |i, value| Entry {
            digest: [i; 32],
            value,
        };
        let gallery: Vec<_> = (0..110)
            .map(|i| entry(i, (i != 109).then_some(8_i64)))
            .collect();
        let distance = |a: &i64, b: &i64| (a - b).abs();
        let identical_descriptor = rank(&entry(108, Some(8)), &gallery, false, distance);
        assert_eq!(
            identical_descriptor.ranks,
            (0..100).map(|i| (i, 0)).collect::<Vec<_>>()
        );
        assert_eq!(identical_descriptor.top_ties, 109);
        assert_eq!(identical_descriptor.eligible_count, 109);
        assert_eq!(
            rank(&entry(108, Some(8)), &gallery, true, distance).ranks[0],
            (108, 1)
        );
        let flat = entry(109, None);
        assert!(rank(&flat, &gallery, false, distance).ranks.is_empty());
        assert_eq!(rank(&flat, &gallery, true, distance).ranks, [(109, 1)]);
    }
}
