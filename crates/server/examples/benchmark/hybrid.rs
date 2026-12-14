//! C2.4 research-only candidate generation and cutoff verification.
use super::{baseline, rank_where, rgb_features, squared_distance, Entry, Ranking, CELLS, RAW_CAP};
use anyhow::Result;
use serde::Serialize;
use serde_json::{json, Value};
use std::{collections::HashSet, time::Instant};

pub(super) struct Features {
    phash: Option<u64>,
    rgb: Option<[i16; CELLS * CELLS * 3]>,
}

pub(super) fn describe(bytes: &[u8]) -> Result<Option<Features>> {
    let phash = baseline(bytes)?;
    let rgb = rgb_features(bytes)?;
    Ok((phash.is_some() || rgb.is_some()).then_some(Features { phash, rgb }))
}

#[derive(Serialize)]
struct Decision {
    accepted: Vec<usize>,
    assigned: Option<usize>,
    reason: &'static str,
}

fn interleave(phash: &Ranking, rgb: &Ranking) -> Vec<usize> {
    let mut seen = HashSet::with_capacity(RAW_CAP);
    (0..RAW_CAP)
        .flat_map(|i| [phash.ranks.get(i), rgb.ranks.get(i)])
        .flatten()
        .filter_map(|&(i, _)| seen.insert(i).then_some(i))
        .take(RAW_CAP)
        .collect()
}

fn verify(raw: &[usize], phash: &Ranking, rgb: &Ranking, corroborate: bool) -> Decision {
    let passing = |ranking: &Ranking, cutoff: i64| -> HashSet<usize> {
        ranking
            .ranks
            .iter()
            .take_while(|r| r.1 >= -cutoff)
            .take(50)
            .map(|r| r.0)
            .collect()
    };
    if let Some(&(id, 1)) = phash.ranks.first() {
        return Decision {
            accepted: vec![id],
            assigned: Some(id),
            reason: "exact",
        };
    }
    let phash_passing = passing(phash, 5);
    let mut rgb_passing = passing(rgb, 3_059_113);
    let phash_best = phash
        .ranks
        .first()
        .map(|r| r.0)
        .filter(|i| phash_passing.contains(i));
    let rgb_best = rgb
        .ranks
        .first()
        .map(|r| r.0)
        .filter(|i| rgb_passing.contains(i));
    let rgb_supported =
        rgb_best.filter(|id| rgb.top_ties == 1 && phash.ranks.iter().take(10).any(|r| r.0 == *id));
    if corroborate {
        rgb_passing.retain(|&i| Some(i) == rgb_supported);
    }
    let accepted = raw
        .iter()
        .copied()
        .filter(|id| phash_passing.contains(id) || rgb_passing.contains(id))
        .take(50)
        .collect::<Vec<_>>();
    let (assigned, reason) = if accepted.is_empty() {
        (None, "no-result")
    } else if phash_best.is_some() && phash.top_ties > 1
        || !corroborate && rgb_best.is_some() && rgb.top_ties > 1
        || phash_best.zip(rgb_best).is_some_and(|(p, r)| p != r)
    {
        (None, "ambiguous")
    } else {
        (
            phash_best.or(if corroborate { rgb_supported } else { rgb_best }),
            "visual",
        )
    };
    Decision {
        accepted,
        assigned,
        reason,
    }
}

pub(super) fn compare(query: &Entry<Features>, gallery: &[Entry<Features>]) -> Value {
    let start = Instant::now();
    let phash = rank_where(query, gallery, true, |a, b| {
        Some(i64::from((a.phash? ^ b.phash?).count_ones()))
    });
    let rgb = rank_where(query, gallery, false, |a, b| {
        Some(squared_distance(a.rgb.as_ref()?, b.rgb.as_ref()?))
    });
    let scan_ns = start.elapsed().as_nanos();
    let start = Instant::now();
    let raw = interleave(&phash, &rgb);
    let fusion_ns = start.elapsed().as_nanos();
    let start = Instant::now();
    let union = verify(&raw, &phash, &rgb, false);
    let union_ns = start.elapsed().as_nanos();
    let start = Instant::now();
    let corroborated = verify(&raw, &phash, &rgb, true);
    let corroborated_ns = start.elapsed().as_nanos();
    json!({
        "ranking": {"raw": raw, "union": union, "corroborated": corroborated},
        "retrieve_ns": scan_ns + fusion_ns, "fusion_ns": fusion_ns,
        "union_verify_ns": union_ns, "corroborated_verify_ns": corroborated_ns,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ranking(rows: &[(usize, i64)], top_ties: usize) -> Ranking {
        Ranking {
            ranks: rows.into(),
            top_ties,
            eligible_count: rows.len(),
        }
    }

    #[test]
    fn acceptance_conflict_and_exact_priority() {
        let p = ranking(&[(3, -2), (4, -9)], 1);
        let r = ranking(&[(4, -1), (3, -3_059_114)], 1);
        assert_eq!(interleave(&p, &r), [3, 4]);
        let conflict = verify(&[3, 4], &p, &r, true);
        assert_eq!(conflict.accepted, [3, 4]);
        assert_eq!(conflict.reason, "ambiguous");
        assert_eq!(conflict.assigned, None);
        let exact = verify(&[3, 4], &ranking(&[(3, 1)], 1), &r, false);
        assert_eq!(
            (exact.accepted, exact.assigned, exact.reason),
            (vec![3], Some(3), "exact")
        );
        let p = ranking(&[(3, -6)], 1);
        assert!(verify(&[3, 4], &p, &r, true).accepted.is_empty());
        assert_eq!(verify(&[3, 4], &p, &r, false).assigned, Some(4));
    }
}
