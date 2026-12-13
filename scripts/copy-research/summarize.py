#!/usr/bin/env python3
"""Validate copy-research evidence and derive metrics from the retained rows."""
import argparse
import gzip
import json
from pathlib import Path

from compare import FEATURES, POINTS, PRIMARY, RANKS, repeat_sample
from external_results import binomial_upper, percentile, wilson
from fixtures import digest, read_json, require, write_new


def lines(path):
    with gzip.open(path, "rt") as stream:
        return [json.loads(line) for line in stream]


def timing(rows, name):
    values = [row[name] / 1_000_000 for row in rows if "error" not in row]
    return {"n": len(values), "p50_ms": percentile(values, .5), "p95_ms": percentile(values, .95)}


def ranked(row, threshold, cap):
    if "error" in row:
        return []
    return [ix for ix, score in row["ranks"][:cap] if score >= threshold]


def metrics(sample, targets, threshold, cap):
    outcomes = [(targets.get(query["expected"]), ranked(row, threshold, cap)) for query, row in sample]
    positives = [(target, hits) for target, hits in outcomes if target is not None]
    negatives = [hits for target, hits in outcomes if target is None]
    errors = [row["id"] for _, row in sample if "error" in row]
    accepted = sum(bool(hits) for _, hits in outcomes)
    correct = sum(bool(hits) and hits[0] == target for target, hits in positives)
    false_matches = sum(bool(hits) for hits in negatives)
    return {"positives": len(positives), "negatives": len(negatives), "failures": errors,
            "accepted": accepted, "correct_first": correct,
            "top1_precision": correct / accepted if accepted else None,
            "negative_hits": false_matches,
            "negative_fraction": false_matches / len(negatives) if negatives and not errors else None,
            "negative_95_upper_if_independent": binomial_upper(false_matches, len(negatives)) if not errors else None,
            "recall": {k: {"hits": hits, "fraction": hits / len(positives) if positives else None,
                           "wilson_95_if_independent": wilson(hits, len(positives))}
                       for k in (1, 10, 100)
                       for hits in [sum(target in found[:k] for target, found in positives)]}}


def validate_rows(plan, raw, index, method, cosine=False):
    expected_index = [item["sha256"] for item in plan["index"]]
    require([row["sha256"] for row in index] == expected_index, "index identities changed")
    require(all(type(row["extract_ns"]) is int and row["extract_ns"] > 0 for row in index),
            "invalid index extraction timing")
    expected = [(cohort, trial, query) for cohort, queries in plan["cohorts"].items()
                for trial, sample in (("first-pass", queries),
                                      ("warm-repeat", repeat_sample(queries, plan["seed"])))
                for query in sample]
    require(len(raw) == len(expected), "incomplete comparison rows")
    lo, hi = (-1.0, 1.0) if cosine else {
        "phash": (-64, 1), "pdq": (-256, 0), "orb": (1, FEATURES), "sift": (1, FEATURES),
    }[method]
    score_type = float if cosine else int
    rows = {}
    for row, (cohort, trial, query) in zip(raw, expected):
        require((row["cohort"], row["trial"], row["id"], row["sha256"]) ==
                (cohort, trial, query["id"], query["sha256"]), "query identity or order changed")
        if "error" in row:
            require(isinstance(row["error"], str) and row["error"].strip(), "empty failure reason")
        else:
            phases = (row["extract_ns"], row["retrieve_ns"], row["local_ns"])
            require(all(type(ns) is int and ns > 0 for ns in phases) and
                    phases[0] + phases[1] <= phases[2], "invalid query timing")
            ranks = row["ranks"]
            require(len(ranks) <= RANKS and len({ix for ix, _ in ranks}) == len(ranks)
                    and (not cosine or len(ranks) == min(RANKS, len(index)))
                    and all(type(ix) is int and 0 <= ix < len(index)
                            and type(score) is score_type and lo <= score <= hi for ix, score in ranks)
                    and ranks == sorted(ranks, key=lambda hit: (-hit[1], hit[0])), "invalid ranking")
        rows.setdefault((cohort, trial), []).append((query, row))
    return rows


def sql_parity(sql, plan, cohort, sample, manifest):
    search, _ = read_json(sql / cohort / "search.json")
    keys = [item["sha256"] for item in plan["index"]]
    require(search["algorithm"] == "phash64-dct-oriented-v2" and search["cutoff"] == 5
            and search["assets"] == len(keys) and search["index_sha256"] == digest("\n".join(keys).encode())
            and search["plan_sha256"] == plan["plan_sha256"]
            and search["queries_sha256"] == plan["query_manifests"][cohort]
            and search["cohort"] == cohort and len(search["rows"]) == len(sample),
            f"SQL settings or corpus differ for {manifest} {cohort}")
    differing = []
    for (query, row), expected in zip(sample, search["rows"]):
        want = [(hit["sha256"], hit["distance"]) for hit in expected.get("matches", [])]
        have = [(keys[ix], max(0, -score)) for ix, score in row.get("ranks", [])[:50] if score >= -5]
        if (query["id"], query["sha256"], have) != (expected["id"], expected["sha256"], want) or (
            "error" in expected or "error" in row or expected["perceptual"] != row["descriptor"]["eligible"]
        ):
            differing.append(query["id"])
    return {"revision": search["revision"], "queries": len(sample), "differing": differing}


def summarize(plan, sha, folder, method, sql, *, cosine_points=None):
    primary, points = cosine_points if cosine_points is not None else (PRIMARY[method], POINTS[method])
    run, _ = read_json(folder / "run.json")
    index = lines(folder / "index.jsonl.gz")
    raw = lines(folder / "queries.jsonl.gz")
    require(run["assets"] == len(plan["index"]) and run["manifest_sha256"] == sha
            and run["method"] == method and run["primary"] == primary
            and run["points"] == list(points) and run["max_rank"] == RANKS
            and run["failed_queries"] == sum("error" in row for row in raw), "run context mismatch")
    rows = validate_rows(plan, raw, index, method, cosine=cosine_points is not None)
    targets = {row["sha256"]: ix for ix, row in enumerate(plan["index"])}
    cap = 50 if method == "phash" else RANKS
    result = {"run": run, "index_extraction": timing(index, "extract_ns"), "cohorts": {}}
    for cohort in plan["cohorts"]:
        sample = rows[cohort, "first-pass"]
        groups = {}
        for query, row in sample:
            groups.setdefault((query["kind"], query["stratum"]), []).append((query, row))
        phases = ("extract_ns", "retrieve_ns", "local_ns")
        first = sample[0][1]
        first_ranks = {row["id"]: row.get("ranks") for _, row in sample}
        summary = {
            "first_query": {k: first[k] for k in ("id", *phases, "error") if k in first},
            "first_pass_timing": {key: timing([row for _, row in sample], key) for key in phases},
            "warm_repeat_timing": {key: timing([row for _, row in rows[cohort, "warm-repeat"]], key)
                                   for key in phases},
            "repeat_differences": [row["id"] for _, row in rows[cohort, "warm-repeat"]
                                   if row.get("ranks") != first_ranks[row["id"]]],
            "operating_points": {point: metrics(sample, targets, point, cap) for point in points},
            "by_transform_and_stratum": {f"{kind}/{stratum}": {
                "primary": metrics(group, targets, primary, cap),
                "ranking": metrics(group, targets, -1000, RANKS),
                "abstention_or_no_candidates": sum(not row.get("ranks") and "error" not in row
                                                   for _, row in group),
            } for (kind, stratum), group in groups.items()},
        }
        if method == "phash" and sql:
            summary["production_sql_parity"] = sql_parity(sql, plan, cohort, sample, sha)
        result["cohorts"][cohort] = summary
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("runs", type=Path, help="directory containing one subdirectory per method")
    parser.add_argument("output", type=Path)
    parser.add_argument("--production", type=Path)
    args = parser.parse_args()
    plan, sha = read_json(args.manifest)
    result = {method: summarize(plan, sha, args.runs / method, method, args.production) for method in POINTS}
    write_new(args.output, result)
    failures = any(value["run"]["failed_queries"] for value in result.values())
    differing = any(row["repeat_differences"] or row.get("production_sql_parity", {}).get("differing")
                    for summary in result.values() for row in summary["cohorts"].values())
    return int(failures or differing)


if __name__ == "__main__":
    raise SystemExit(main())
