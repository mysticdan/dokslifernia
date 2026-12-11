use anyhow::{ensure, Result};
use image::{ImageFormat, ImageReader};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::io::Cursor;

pub const MAX_BYTES: usize = 10 * 1024 * 1024;
pub const MAX_PIXELS: u64 = 20_000_000;
pub const ALGORITHM: &str = "phash64-dct-v1";

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Evidence {
    pub sha256: String,
    pub fingerprint: i64,
    pub algorithm: String,
    pub format: String,
    pub width: u32,
    pub height: u32,
    pub metadata_claims: Vec<(String, String)>,
    pub provenance: String,
}
pub fn inspect(bytes: &[u8]) -> Result<Evidence> {
    ensure!(bytes.len() <= MAX_BYTES, "upload too large");
    let format = image::guess_format(bytes)?;
    ensure!(matches!(format, ImageFormat::Jpeg | ImageFormat::Png), "unsupported format");
    let mut reader = ImageReader::with_format(Cursor::new(bytes), format);
    let (w,h) = ImageReader::with_format(Cursor::new(bytes), format).into_dimensions()?;
    ensure!(w > 0 && h > 0 && u64::from(w)*u64::from(h) <= MAX_PIXELS, "pixel limit");
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(MAX_PIXELS as u32);
    limits.max_image_height = Some(MAX_PIXELS as u32);
    limits.max_alloc = Some(128 * 1024 * 1024);
    reader.limits(limits);
    let img = reader.decode()?;
    let small = img.resize_exact(32,32,image::imageops::FilterType::Triangle).to_luma8();
    let mut coeff = [0f64;64];
    for v in 0..8 { for u in 0..8 {
        let mut sum = 0.;
        for y in 0..32 { for x in 0..32 {
            sum += f64::from(small.get_pixel(x,y)[0])
                * ((2*x+1) as f64*u as f64*std::f64::consts::PI/64.).cos()
                * ((2*y+1) as f64*v as f64*std::f64::consts::PI/64.).cos();
        }}
        coeff[v*8+u] = sum;
    }}
    let mut ac = coeff[1..].to_vec();
    ac.sort_by(f64::total_cmp);
    let median = ac[ac.len()/2];
    let fingerprint = coeff.iter().enumerate().skip(1).fold(0u64, |acc,(i,c)| acc | (u64::from(*c > median)<<i)) as i64;
    let mut metadata_claims = Vec::new();
    if let Ok(exif) = exif::Reader::new().read_from_container(&mut Cursor::new(bytes)) {
        for field in exif.fields().filter(|f| matches!(f.tag, exif::Tag::Make | exif::Tag::Model | exif::Tag::Software | exif::Tag::Orientation | exif::Tag::DateTimeOriginal)).take(20) {
            metadata_claims.push((field.tag.to_string(),field.display_value().with_unit(&exif).to_string().chars().take(256).collect()));
        }
    }
    Ok(Evidence { sha256: hex::encode(Sha256::digest(bytes)), fingerprint, algorithm: ALGORITHM.into(), format: format!("{format:?}"), width:w,height:h,metadata_claims,provenance:"indeterminate: C2PA validator not integrated".into() })
}
pub fn distance(a:i64,b:i64)->u32 { (a^b).count_ones() }
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn distance_invariants(){ assert_eq!(distance(0,-1),64); assert_eq!(distance(5,5),0); assert_eq!(distance(3,9),distance(9,3)); }
    #[test] fn malformed_rejected(){ assert!(inspect(b"not an image").is_err()); }
    #[test] fn oversized_rejected(){ assert!(inspect(&vec![0;MAX_BYTES+1]).is_err()); }
}
