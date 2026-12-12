pub mod protocol;
pub mod provenance;
pub mod sandbox;

use anyhow::{ensure, Result};
use image::{DynamicImage, ImageDecoder, ImageFormat, ImageReader};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{io::Cursor, sync::OnceLock};

pub const MAX_BYTES: usize = 10 * 1024 * 1024;
pub const MAX_PIXELS: u64 = 20_000_000;
pub const MIN_FINGERPRINT_BITS: u32 = 16;
pub const MAX_NEAR_DISTANCE: u32 = 5;
pub const ALGORITHM: &str = "phash64-dct-oriented-v2";
const MAX_ALLOC: u64 = 128 * 1024 * 1024;
const MAX_DIMENSION: u32 = 8192;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Evidence {
    pub sha256: String,
    pub fingerprint: i64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub low_information: Option<bool>,
    pub algorithm: String,
    pub format: String,
    pub width: u32,
    pub height: u32,
    pub metadata_claims: Vec<(String, String)>,
    pub provenance: provenance::Provenance,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub provenance_details: Option<Box<provenance::ValidationDetails>>,
}

pub fn sha256(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}

pub fn inspect(bytes: &[u8]) -> Result<Evidence> {
    inspect_with_trust(bytes, None)
}

pub fn inspect_with_trust(bytes: &[u8], trust_anchors: Option<&str>) -> Result<Evidence> {
    ensure!(bytes.len() <= MAX_BYTES, "upload too large");
    let format = image::guess_format(bytes)?;
    ensure!(
        matches!(format, ImageFormat::Jpeg | ImageFormat::Png),
        "unsupported format"
    );

    let mut reader = ImageReader::with_format(Cursor::new(bytes), format);
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(MAX_DIMENSION);
    limits.max_image_height = Some(MAX_DIMENSION);
    limits.max_alloc = Some(MAX_ALLOC);
    reader.limits(limits.clone());
    let mut decoder = reader.into_decoder()?;
    let (width, height) = decoder.dimensions();
    ensure!(
        width > 0 && height > 0 && u64::from(width) * u64::from(height) <= MAX_PIXELS,
        "pixel limit"
    );
    limits.reserve(decoder.total_bytes())?;
    decoder.set_limits(limits)?;
    let orientation = decoder.orientation()?;
    let mut image = DynamicImage::from_decoder(decoder)?;
    image.apply_orientation(orientation);

    let (provenance, details) = provenance::verify(bytes, format, trust_anchors);
    let (fingerprint, low_information) = fingerprint(&image);
    Ok(Evidence {
        sha256: sha256(bytes),
        fingerprint,
        low_information: Some(low_information),
        algorithm: ALGORITHM.into(),
        format: format!("{format:?}"),
        width: image.width(),
        height: image.height(),
        metadata_claims: metadata_claims(bytes),
        provenance,
        provenance_details: Some(Box::new(details)),
    })
}

fn fingerprint(image: &DynamicImage) -> (i64, bool) {
    const SIZE: usize = 32;
    const LOW: usize = 8;
    static BASIS: OnceLock<[[f64; SIZE]; LOW]> = OnceLock::new();
    let basis = BASIS.get_or_init(|| {
        std::array::from_fn(|frequency| {
            std::array::from_fn(|pixel| {
                ((2 * pixel + 1) as f64 * frequency as f64 * std::f64::consts::PI / 64.0).cos()
            })
        })
    });
    let small = image
        .resize_exact(
            SIZE as u32,
            SIZE as u32,
            image::imageops::FilterType::Triangle,
        )
        .to_luma8();
    let mut horizontal = [[0.0; LOW]; SIZE];
    for (input, output) in small.as_raw().chunks_exact(SIZE).zip(&mut horizontal) {
        for (weights, coefficient) in basis.iter().zip(output) {
            *coefficient = input
                .iter()
                .zip(weights)
                .map(|(p, w)| f64::from(*p) * w)
                .sum();
        }
    }
    let mut coefficients = [0.0; LOW * LOW];
    for (weights, row) in basis.iter().zip(coefficients.chunks_exact_mut(LOW)) {
        for (u, output) in row.iter_mut().enumerate() {
            let value: f64 = horizontal.iter().zip(weights).map(|(r, w)| r[u] * w).sum();
            // Quantize before comparing so floating-point noise does not set bits
            // for constant images or change the comparison at zero.
            *output = (value * 1_000_000.0).round();
        }
    }
    let mut ac = [0.0; LOW * LOW - 1];
    ac.copy_from_slice(&coefficients[1..]);
    ac.sort_by(f64::total_cmp);
    let median = ac[ac.len() / 2];
    let fingerprint = coefficients
        .iter()
        .enumerate()
        .skip(1)
        .fold(0u64, |acc, (i, c)| acc | (u64::from(*c > median) << i)) as i64;

    let (min, max) = small
        .as_raw()
        .iter()
        .fold((u8::MAX, u8::MIN), |(min, max), &pixel| {
            (min.min(pixel), max.max(pixel))
        });
    (
        fingerprint,
        max - min <= 8 || fingerprint.count_ones() < MIN_FINGERPRINT_BITS,
    )
}

fn metadata_claims(bytes: &[u8]) -> Vec<(String, String)> {
    let Ok(exif) = exif::Reader::new().read_from_container(&mut Cursor::new(bytes)) else {
        return Vec::new();
    };
    exif.fields()
        .filter(|field| {
            field.ifd_num == exif::In::PRIMARY
                && matches!(
                    field.tag,
                    exif::Tag::Make
                        | exif::Tag::Model
                        | exif::Tag::Software
                        | exif::Tag::Orientation
                        | exif::Tag::DateTimeOriginal
                )
        })
        .take(20)
        .map(|field| {
            let value = field.display_value().with_unit(&exif).to_string();
            let cleaned = value
                .chars()
                .filter(|c| !c.is_control())
                .take(256)
                .collect();
            (field.tag.to_string(), cleaned)
        })
        .collect()
}

pub fn distance(a: i64, b: i64) -> u32 {
    (a ^ b).count_ones()
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::{ImageBuffer, Luma, Rgb};

    fn fixture() -> DynamicImage {
        ImageBuffer::from_fn(96, 48, |x, y| {
            Rgb([(x * 2) as u8, (y * 5) as u8, ((x * y) % 251) as u8])
        })
        .into()
    }

    fn encode(image: &DynamicImage, format: ImageFormat) -> Vec<u8> {
        let mut output = Cursor::new(Vec::new());
        image.write_to(&mut output, format).unwrap();
        output.into_inner()
    }

    pub(crate) fn jpeg_fixture() -> Vec<u8> {
        encode(&fixture(), ImageFormat::Jpeg)
    }

    fn add_orientation(jpeg: &[u8], orientation: u8) -> Vec<u8> {
        // One little-endian TIFF IFD containing Orientation (SHORT, count 1).
        let app1 = [
            0xff,
            0xe1,
            0,
            34,
            b'E',
            b'x',
            b'i',
            b'f',
            0,
            0,
            b'I',
            b'I',
            42,
            0,
            8,
            0,
            0,
            0,
            1,
            0,
            0x12,
            1,
            3,
            0,
            1,
            0,
            0,
            0,
            orientation,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
        ];
        [&jpeg[..2], &app1, &jpeg[2..]].concat()
    }

    #[test]
    fn jpeg_orientation_affects_dimensions_and_hash() {
        let jpeg = encode(&fixture(), ImageFormat::Jpeg);
        let tagged = inspect(&add_orientation(&jpeg, 6)).unwrap();
        let original = inspect(&jpeg).unwrap();
        let rotated = image::load_from_memory(&jpeg).unwrap().rotate90();
        assert_eq!((tagged.width, tagged.height), (48, 96));
        assert_eq!(tagged.fingerprint, fingerprint(&rotated).0);
        assert_ne!(tagged.sha256, original.sha256);
        assert_ne!(tagged.fingerprint, original.fingerprint);
        assert_eq!(tagged.metadata_claims[0].0, "Orientation");
        assert!(original.metadata_claims.is_empty());
    }

    #[test]
    fn png_digest_and_resize_fixture() {
        assert_eq!(
            sha256(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        let image = fixture();
        let png = encode(&image, ImageFormat::Png);
        let inspected = inspect(&png).unwrap();
        assert_eq!(inspected.algorithm, ALGORITHM);
        assert_eq!(inspected.sha256, sha256(&png));
        assert_eq!(inspected.format, "Png");
        let resized = image.resize_exact(64, 32, image::imageops::FilterType::Triangle);
        let resized_hash = fingerprint(&resized).0;
        assert!(distance(inspected.fingerprint, resized_hash) <= MAX_NEAR_DISTANCE);
        for value in [0u8, 128, 255] {
            let constant = ImageBuffer::from_pixel(32, 32, Luma([value])).into();
            assert_eq!(fingerprint(&constant), (0, true));
        }
    }

    #[test]
    fn flags_low_contrast_even_when_the_hash_is_dense() {
        let low: DynamicImage = ImageBuffer::from_fn(64, 64, |x, y| {
            Luma([128 + ((x * x + y * 13 + x * y) % 7) as u8])
        })
        .into();
        let result = inspect(&encode(&low, ImageFormat::Png)).unwrap();
        assert!(result.fingerprint.count_ones() >= MIN_FINGERPRINT_BITS);
        assert_eq!(result.low_information, Some(true));
        assert_eq!(
            inspect(&encode(&fixture(), ImageFormat::Png))
                .unwrap()
                .low_information,
            Some(false)
        );
    }

    #[test]
    fn distance_invariants() {
        assert_eq!(distance(0, -1), 64);
        assert_eq!(distance(5, 5), 0);
        assert_eq!(distance(3, 9), distance(9, 3));
    }

    #[test]
    fn invalid_uploads_are_rejected() {
        assert!(inspect(b"not an image").is_err());
        assert!(inspect(&vec![0; MAX_BYTES + 1]).is_err());
        let too_wide: DynamicImage =
            ImageBuffer::from_pixel(MAX_DIMENSION + 1, 1, Luma([0u8])).into();
        assert!(inspect(&encode(&too_wide, ImageFormat::Png)).is_err());
    }
}
