//! Decimated, luma-only Haar over 8×8 block sums from the bounded 32×32 raster.
use super::{admitted, coarse_image, grayscale, SIZE};
use anyhow::Result;
use image::GrayImage;

const GRID: usize = 8;
const BLOCK: usize = SIZE / GRID;
const FEATURES: usize = GRID * GRID - 1;
const QUANTIZATION: f64 = 16_384.0;

// A 2D orthonormal Haar step divides each signed 2×2 sum by two.
// Carry the low-pass sums unscaled into the next step, weighting each
// detail band so all returned coefficients share the denominator N.
fn haar<const N: usize>(mut grid: [[i32; N]; N]) -> [[i32; N]; N] {
    let mut side = N;
    let mut coefficients = [[0; N]; N];
    while side > 1 {
        let half = side / 2;
        let weight = half as i32;
        for y in 0..half {
            for x in 0..half {
                let [a, b] = [grid[2 * y][2 * x], grid[2 * y][2 * x + 1]];
                let [c, d] = [grid[2 * y + 1][2 * x], grid[2 * y + 1][2 * x + 1]];
                grid[y][x] = a + b + c + d;
                coefficients[y][x + half] = (a - b + c - d) * weight;
                coefficients[y + half][x] = (a + b - c - d) * weight;
                coefficients[y + half][x + half] = (a - b - c + d) * weight;
            }
        }
        side = half;
    }
    coefficients[0][0] = grid[0][0];
    coefficients
}

fn features(luma: &GrayImage) -> Option<[i16; FEATURES]> {
    if !admitted(luma) {
        return None;
    }
    let mut blocks = [[0; GRID]; GRID];
    for (x, y, pixel) in luma.enumerate_pixels() {
        blocks[y as usize / BLOCK][x as usize / BLOCK] += i32::from(pixel[0]);
    }
    let coefficients = haar(blocks);
    let ac: [i32; FEATURES] = std::array::from_fn(|i| coefficients[(i + 1) / GRID][(i + 1) % GRID]);
    let squared_norm: i64 = ac.iter().map(|&value| i64::from(value).pow(2)).sum();
    if squared_norm == 0 {
        return None;
    }
    let scale = QUANTIZATION / (squared_norm as f64).sqrt();
    Some(ac.map(|value| (f64::from(value) * scale).round() as i16))
}

pub(super) fn describe(bytes: &[u8]) -> Result<Option<[i16; FEATURES]>> {
    Ok(features(&grayscale(&coarse_image(bytes)?)))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::candidates::squared_distance;
    use image::{DynamicImage, ImageFormat, Luma};
    use std::io::Cursor;

    #[test]
    fn tiny_reference_checks_sign_layout_and_scale() {
        assert_eq!(haar([[1, 2], [3, 4]]), [[10, -2], [-4, 0]]);
        let x_ramp = std::array::from_fn(|_| [1, 2, 3, 4]);
        assert_eq!(
            haar(x_ramp),
            [[40, -16, -4, -4], [0, 0, -4, -4], [0; 4], [0; 4]]
        );
        assert_eq!(
            haar([[11, 0, 0, 0], [0; 4], [0; 4], [0; 4]]),
            [[11, 11, 22, 0], [11, 11, 0, 0], [22, 0, 22, 0], [0; 4]]
        );
        assert_eq!(haar([[7; 2]; 2]), [[28, 0], [0, 0]]);
    }

    #[test]
    fn coarse_contrast_is_normalized_and_position_is_preserved() {
        let image = |offset, gain, vertical| {
            GrayImage::from_fn(32, 32, |x, y| {
                Luma([offset + gain * if vertical { y } else { x } as u8])
            })
        };
        let horizontal = features(&image(12, 2, false)).unwrap();
        assert_eq!(Some(horizontal), features(&image(15, 4, false)));
        assert!(horizontal[0] < 0);
        let vertical = features(&image(12, 2, true)).unwrap();
        assert_eq!(vertical[GRID - 1], horizontal[0]);
        assert!(squared_distance(&horizontal, &vertical) > 0);
        assert!(features(&image(12, 0, false)).is_none());

        let checker = GrayImage::from_fn(32, 32, |x, y| Luma([((x + y) % 2 * 255) as u8]));
        assert!(admitted(&checker));
        assert!(features(&checker).is_none());
    }

    #[test]
    fn orthonormal_ac_preserves_centered_normalized_grid_distances() {
        let fixture = |seed: u32| -> [[i32; GRID]; GRID] {
            let mut state = seed;
            std::array::from_fn(|_| {
                std::array::from_fn(|_| {
                    state = state.wrapping_mul(1664525).wrapping_add(1013904223);
                    ((state >> 16) % 4081) as i32
                })
            })
        };
        let normalized = |samples: Vec<f64>| -> Vec<f64> {
            let norm = samples.iter().map(|v| v * v).sum::<f64>().sqrt();
            samples.into_iter().map(|v| v / norm).collect()
        };
        let centered = |grid: [[i32; GRID]; GRID]| {
            let samples: Vec<_> = grid.into_iter().flatten().map(f64::from).collect();
            let mean = samples.iter().sum::<f64>() / samples.len() as f64;
            normalized(samples.into_iter().map(|v| v - mean).collect())
        };
        let ac = |grid| {
            normalized(
                haar(grid)
                    .into_iter()
                    .flatten()
                    .skip(1)
                    .map(f64::from)
                    .collect(),
            )
        };
        let distance =
            |a: &[f64], b: &[f64]| a.iter().zip(b).map(|(a, b)| (a - b).powi(2)).sum::<f64>();
        let quantized = |values: &[f64]| {
            values
                .iter()
                .map(|v| (v * QUANTIZATION).round() / QUANTIZATION)
                .collect::<Vec<_>>()
        };
        let rounding = |n: usize| (n as f64).sqrt() / QUANTIZATION;
        let fixtures = (1..=16)
            .map(fixture)
            .chain([
                std::array::from_fn(|y| std::array::from_fn(|x| (y * 8 + x) as i32)),
                std::array::from_fn(|y| {
                    std::array::from_fn(|x| if (x, y) == (7, 0) { 4080 } else { 0 })
                }),
            ])
            .collect::<Vec<_>>();
        for &left in &fixtures {
            for &right in &fixtures {
                let x = centered(left);
                let y = centered(right);
                let a = ac(left);
                let b = ac(right);
                let expected = distance(&x, &y);
                assert!((distance(&a, &b) - expected).abs() <= 1e-12);
                let error_bound = |n| 2.0 * expected.sqrt() * rounding(n) + rounding(n).powi(2);
                let haar_error = (distance(&quantized(&a), &quantized(&b)) - expected).abs();
                let grid_error = (distance(&quantized(&x), &quantized(&y)) - expected).abs();
                assert!(haar_error <= error_bound(63) + 1e-12);
                assert!(grid_error <= error_bound(64) + 1e-12);
            }
        }
    }

    #[test]
    fn maximum_contrast_and_invalid_images_are_bounded() {
        let maximum = i32::from(u8::MAX) * (BLOCK * BLOCK) as i32;
        let grid =
            std::array::from_fn(|_| std::array::from_fn(|x| if x < 4 { maximum } else { 0 }));
        let coefficients = haar::<GRID>(grid);
        assert_eq!((coefficients[0][0], coefficients[0][1]), (130_560, 130_560));
        let split = GrayImage::from_fn(32, 32, |x, _| Luma([if x < 16 { 255 } else { 0 }]));
        let forward = features(&split).unwrap();
        let inverse = features(&image::imageops::flip_horizontal(&split)).unwrap();
        assert_eq!(forward[0], 16_384);
        assert_eq!(squared_distance(&forward, &inverse), 32_768_i64.pow(2));
        assert!(describe(b"not an image").is_err());
        let mut oversized = Cursor::new(Vec::new());
        DynamicImage::ImageLuma8(GrayImage::new(4097, 1))
            .write_to(&mut oversized, ImageFormat::Png)
            .unwrap();
        assert!(describe(oversized.get_ref()).is_err());
    }
}
