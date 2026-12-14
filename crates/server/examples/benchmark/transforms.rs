//! Controlled edits for the frozen C2.3c development comparison.
use super::{candidates, external, quality, write_variant, ReviewedFile};
use anyhow::{ensure, Result};
use image::{imageops, DynamicImage, Rgb, RgbImage};
use serde::Deserialize;
use serde_json::json;
use std::{fs, path::Path};

const CELLS: [&str; 12] = [
    "brightness",
    "contrast",
    "color-cast",
    "grayscale",
    "blur",
    "noise",
    "rotate-15",
    "mirror",
    "squeeze",
    "occlude",
    "tone-blur-jpeg",
    "rotate-mask-jpeg",
];

fn adjust(mut image: RgbImage, offsets: [i16; 3]) -> RgbImage {
    for pixel in image.pixels_mut() {
        for (channel, offset) in pixel.0.iter_mut().zip(offsets) {
            *channel = (i16::from(*channel) + offset).clamp(0, 255) as u8;
        }
    }
    image
}

fn contrast(channel: u8) -> u8 {
    let delta = 3 * (i16::from(channel) - 128);
    (128 + (delta + 2 * delta.signum()) / 5) as u8
}

fn noise(mut image: RgbImage, mut state: u64) -> RgbImage {
    // SplitMix64 with rejection to map exactly onto 41 possible offsets.
    for channel in image.iter_mut() {
        let sample = loop {
            state = state.wrapping_add(0x9e3779b97f4a7c15);
            let mut bits = state;
            bits = (bits ^ (bits >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
            bits = (bits ^ (bits >> 27)).wrapping_mul(0x94d049bb133111eb);
            bits ^= bits >> 31;
            if bits < u64::MAX - u64::MAX % 41 {
                break (bits % 41) as i16;
            }
        };
        *channel = (i16::from(*channel) + sample - 20).clamp(0, 255) as u8;
    }
    image
}

fn rotate(image: &RgbImage, radians: f64) -> RgbImage {
    let (w, h) = image.dimensions();
    let (cx, cy) = (f64::from(w - 1) / 2.0, f64::from(h - 1) / 2.0);
    let (sin, cos) = radians.sin_cos();
    let tap = |x: i32, y: i32| {
        image
            .get_pixel_checked(x as u32, y as u32)
            .copied()
            .unwrap_or(Rgb([128; 3]))
    };
    RgbImage::from_fn(w, h, |x, y| {
        let (dx, dy) = (f64::from(x) - cx, f64::from(y) - cy);
        let (sx, sy) = (cx + cos * dx + sin * dy, cy - sin * dx + cos * dy);
        let (left, top) = (sx.floor() as i32, sy.floor() as i32);
        let (fx, fy) = (sx - f64::from(left), sy - f64::from(top));
        let tl = tap(left, top);
        let tr = tap(left + 1, top);
        let bl = tap(left, top + 1);
        let br = tap(left + 1, top + 1);
        Rgb(std::array::from_fn(|i| {
            let upper = (1.0 - fx) * f64::from(tl[i]) + fx * f64::from(tr[i]);
            let lower = (1.0 - fx) * f64::from(bl[i]) + fx * f64::from(br[i]);
            ((1.0 - fy) * upper + fy * lower).round() as u8
        }))
    })
}

fn occlude(mut image: RgbImage) -> RgbImage {
    let (w, h) = image.dimensions();
    let (mw, mh) = (w / 3, h / 2);
    let (left, top) = ((w - mw) / 2, (h - mh) / 2);
    for y in top..top + mh {
        for x in left..left + mw {
            image.put_pixel(x, y, Rgb([32; 3]));
        }
    }
    image
}

fn edit(image: &RgbImage, kind: &str, seed: u64) -> (DynamicImage, Option<u8>) {
    let tilted = || rotate(image, 15_f64.to_radians());
    let bright = || adjust(image.clone(), [32; 3]);
    let result = match kind {
        "brightness" => bright(),
        "contrast" => {
            let mut output = image.clone();
            output.iter_mut().for_each(|c| *c = contrast(*c));
            output
        }
        "color-cast" => adjust(image.clone(), [24, -12, -24]),
        "grayscale" => DynamicImage::ImageLuma8(imageops::grayscale(image)).into_rgb8(),
        "blur" => imageops::blur(image, 2.0),
        "noise" => noise(image.clone(), seed),
        "rotate-15" => tilted(),
        "mirror" => imageops::flip_horizontal(image),
        "squeeze" => imageops::resize(
            image,
            (image.width() * 3 / 4).max(1),
            image.height(),
            imageops::FilterType::Triangle,
        ),
        "occlude" => occlude(image.clone()),
        "tone-blur-jpeg" => return (imageops::blur(&bright(), 2.0).into(), Some(60)),
        "rotate-mask-jpeg" => return (occlude(tilted()).into(), Some(60)),
        _ => unreachable!("fixed transform list"),
    };
    (result.into(), None)
}

#[derive(Deserialize)]
struct Source {
    id: String,
    #[serde(flatten)]
    fixture: ReviewedFile,
}

pub(super) fn prepare(root: &Path) -> Result<()> {
    let root = fs::canonicalize(root)?;
    let requests = fs::File::open(root.join("transform-sources.json"))?;
    let sources: Vec<Source> = serde_json::from_reader(requests)?;
    ensure!(
        matches!(sources.len(), 26 | 391),
        "expected a frozen development source set"
    );
    fs::create_dir(root.join("transforms"))?;
    let mut rows = Vec::new();
    let mut ids = std::collections::HashSet::new();
    for source in sources {
        ensure!(
            !source.id.is_empty()
                && source
                    .id
                    .bytes()
                    .all(|c| c.is_ascii_alphanumeric() || c == b'-')
                && ids.insert(source.id.clone()),
            "invalid or duplicate source ID"
        );
        let bytes = candidates::fixture_data(&root, &source.fixture)?;
        let image = candidates::decode_fixture(&bytes)?.into_rgb8();
        let seed = 271828 ^ u64::from_str_radix(&source.fixture.sha256[..16], 16)?;
        for kind in CELLS {
            let (edited, jpeg) = edit(&image, kind, seed);
            let ext = if jpeg.is_some() { "jpg" } else { "png" };
            let file = format!("transforms/{}-{kind}.{ext}", source.id);
            let sha256 = write_variant(&edited, &root.join(&file), jpeg)?;
            let bytes = candidates::fixture_data(
                &root,
                &ReviewedFile {
                    file: file.clone(),
                    sha256,
                },
            )?;
            let decoded = candidates::decode_fixture(&bytes)?;
            let observation = quality::observation(kind, file, &bytes, &decoded);
            rows.push(json!({"source": source.id, "observation": observation}));
        }
    }
    serde_json::to_writer(fs::File::create_new(root.join("transforms.json"))?, &rows)?;
    Ok(())
}

const STUDY_HISTORICAL: [&str; 11] = [
    "resize",
    "jpeg",
    "resize-jpeg",
    "crop",
    "overlay",
    "screenshot",
    "rotation",
    "extreme",
    "full-png",
    "full-jpeg20",
    "tiny-png",
];

#[derive(Deserialize)]
struct StudySource {
    #[serde(flatten)]
    source: Source,
    render_edits: bool,
}

pub(super) fn study(root: &Path, mode: &str) -> Result<()> {
    ensure!(
        matches!(mode, "historical" | "approved"),
        "unknown study render mode"
    );
    let root = fs::canonicalize(root)?;
    let requests = fs::File::open(root.join("study-sources.json"))?;
    ensure!(
        requests.metadata()?.len() <= 1024 * 1024,
        "source list too large"
    );
    let sources: Vec<StudySource> = serde_json::from_reader(requests)?;
    ensure!(
        (1..=512).contains(&sources.len()),
        "expected 1 to 512 query sources"
    );
    fs::create_dir(root.join("study-edits"))?;
    let mut rows = Vec::new();
    let mut ids = std::collections::HashSet::new();
    let mut rendered_bytes = 0_u64;
    for StudySource {
        source,
        render_edits,
    } in sources
    {
        ensure!(
            !source.id.is_empty()
                && source.id.len() <= 80
                && source
                    .id
                    .bytes()
                    .all(|c| c.is_ascii_alphanumeric() || c == b'-')
                && ids.insert(source.id.clone()),
            "invalid or duplicate source ID"
        );
        let bytes = candidates::fixture_data(&root, &source.fixture)?;
        let original = candidates::decode_fixture(&bytes)?;
        rows.push(json!({"source": source.id, "observation":
            quality::observation("original", source.fixture.file, &bytes, &original)}));
        if !render_edits {
            continue;
        }
        let working = if original.width().max(original.height()) > 400 {
            ensure!(
                mode == "approved",
                "historical original exceeds 400-pixel bound"
            );
            original.resize(400, 400, imageops::FilterType::Triangle)
        } else {
            original
        }
        .into_rgb8();
        let working = DynamicImage::ImageRgb8(working);
        let seed = 271828 ^ u64::from_str_radix(&source.fixture.sha256[..16], 16)?;
        for kind in STUDY_HISTORICAL.into_iter().chain(CELLS) {
            let (edited, jpeg) = match kind {
                "full-png" => (working.clone(), None),
                "full-jpeg20" => (working.clone(), Some(20)),
                "tiny-png" => (working.resize(32, 32, imageops::FilterType::Triangle), None),
                _ if CELLS.contains(&kind) => edit(working.as_rgb8().unwrap(), kind, seed),
                _ => external::transform(&working, kind),
            };
            let ext = if jpeg.is_some() { "jpg" } else { "png" };
            let file = format!("study-edits/{}-{kind}.{ext}", source.id);
            let sha256 = write_variant(&edited, &root.join(&file), jpeg)?;
            let spec = ReviewedFile { file, sha256 };
            let encoded = candidates::fixture_data(&root, &spec)?;
            rendered_bytes += encoded.len() as u64;
            ensure!(
                rendered_bytes <= 2 * 1024 * 1024 * 1024,
                "edit storage budget exceeded"
            );
            let decoded = candidates::decode_fixture(&encoded)?;
            rows.push(json!({"source": source.id, "observation":
                quality::observation(kind, spec.file, &encoded, &decoded)}));
        }
    }
    serde_json::to_writer(
        fs::File::create_new(root.join("study-renders.json"))?,
        &rows,
    )?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::ImageFormat;
    use std::{f64::consts::FRAC_PI_2, io::Cursor};

    #[test]
    fn tone_range_and_seeded_noise() {
        let pixel = RgbImage::from_pixel(1, 1, Rgb([250, 6, 28]));
        assert_eq!(adjust(pixel, [24, -12, -24]).get_pixel(0, 0).0, [255, 0, 4]);
        assert_eq!(
            [0, 127, 128, 129, 255].map(contrast),
            [51, 127, 128, 129, 204]
        );
        let flat = RgbImage::from_pixel(50, 40, Rgb([128; 3]));
        let a = noise(flat.clone(), 271828);
        assert_eq!(a, noise(flat.clone(), 271828));
        assert_ne!(a, noise(flat.clone(), 271829));
        assert!(a.iter().all(|value| (108..=148).contains(value)));
        assert_eq!(imageops::blur(&flat, 2.0), flat);
        let gray = edit(
            &RgbImage::from_pixel(2, 2, Rgb([0, 255, 0])),
            "grayscale",
            0,
        )
        .0
        .into_rgb8();
        assert_eq!(gray.get_pixel(0, 0).0, [182; 3]);
    }

    #[test]
    fn geometry_and_erasure() {
        let raster = RgbImage::from_fn(3, 3, |x, y| Rgb([(10 * y + x) as u8; 3]));
        assert_eq!(rotate(&raster, 0.0), raster);
        assert_eq!(rotate(&raster, FRAC_PI_2), imageops::rotate90(&raster));
        assert_eq!(
            rotate(&raster, 15_f64.to_radians()).get_pixel(1, 1).0,
            [11; 3]
        );
        let edge = RgbImage::from_fn(3, 3, |x, _| Rgb([if x == 0 { 0 } else { 100 }; 3]));
        let sample = rotate(&edge, 45_f64.to_radians());
        assert_eq!(sample.get_pixel(0, 1).0, [29; 3]); // source x = 1 - sqrt(1/2)
        let mut a = RgbImage::from_pixel(12, 8, Rgb([1; 3]));
        let b = a.clone();
        a.put_pixel(6, 4, Rgb([255; 3]));
        assert_eq!(occlude(a), occlude(b.clone()));
        let masked = occlude(b.clone());
        assert_eq!(masked.pixels().filter(|p| p.0 == [32; 3]).count(), 16);
        assert_eq!(edit(&b, "squeeze", 0).0.width(), 9);
        assert_eq!(
            edit(&raster, "mirror", 0).0.into_rgb8().get_pixel(0, 2).0,
            [22; 3]
        );
        assert_eq!(edit(&b, "rotate-mask-jpeg", 0).1, Some(60));
    }

    #[test]
    fn rendition_decoder_retains_codec_axis_and_byte_gates() {
        for format in [ImageFormat::Png, ImageFormat::Jpeg] {
            for (w, h, allowed) in [
                (480, 480, true),
                (1800, 1200, true),
                (4096, 1, true),
                (4097, 120, false),
                (120, 4097, false),
                (3000, 2001, false),
            ] {
                let mut encoded = Cursor::new(Vec::new());
                DynamicImage::new_rgb8(w, h)
                    .write_to(&mut encoded, format)
                    .unwrap();
                assert_eq!(
                    candidates::decode_fixture(encoded.get_ref()).is_ok(),
                    allowed
                );
            }
        }
        assert!(candidates::decode_fixture(b"GIF89a").is_err());
        assert!(candidates::decode_fixture(b"\x89PNG\r\n\x1a\n").is_err());
        let root = std::env::temp_dir().join(uuid::Uuid::new_v4().to_string());
        fs::create_dir(&root).unwrap();
        let bytes = vec![0; dokslifernia_core::MAX_BYTES + 1];
        fs::write(root.join("too-large.png"), &bytes).unwrap();
        let result = candidates::fixture_data(
            &root,
            &ReviewedFile {
                file: "too-large.png".into(),
                sha256: dokslifernia_core::sha256(&bytes),
            },
        );
        fs::remove_dir_all(root).unwrap();
        assert!(result.is_err());
    }
}
