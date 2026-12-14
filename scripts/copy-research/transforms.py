#!/usr/bin/env python3
"""Freeze and compare ordinary edits using the existing C2.3b ranker."""
import argparse
import re
import subprocess
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path

from candidates import (
    PLAN_SHA, WAVELET_PROTOCOL, WAVELET_SOURCE, git, read_run, score_plan, summarize_trial,
)
from fixtures import digest, fixture_bytes, read_json, require, write_new
from quality import accepted, check_gallery, label_collisions, latency

EVIDENCE = Path("docs/evidence/c2-3c")
PROTOCOL_FILE = EVIDENCE / "protocol.md"
LOCK = EVIDENCE / "plan.sha256"
CELLS = ("brightness", "contrast", "color-cast", "grayscale", "blur", "noise", "rotate-15",
         "mirror", "squeeze", "occlude", "tone-blur-jpeg", "rotate-mask-jpeg")
CUTOFFS = {"phash": 5, "dct": 3_937_567, "rgb": 3_059_113, "haar-v1": 5_546_246}
PROTOCOL = {
    "version": "c2-3c/1", "purpose": "development-only", "build": "locked release",
    "prior_plan_sha256": PLAN_SHA, "cells": list(CELLS), "fixed_cutoffs": CUTOFFS,
    "raw_cap": 100, "cutoff_cap": 50, "repeat_seed": 271828, "max_warm_per_cell_side": 4,
    "screen": {"minimum_recall_10": 0.90, "maximum_false_match_fraction": 0.01},
}
PRIOR_SUMMARY_SHA = "829ac27f130d3a2c0251d963943efac6ba777a79754ea7526645e8158d7fc25b"
SOURCE = (*WAVELET_SOURCE, "crates/server/examples/benchmark/transforms.rs", str(PROTOCOL_FILE),
          str(LOCK), "scripts/copy-research/transforms.py")
COUNTS = {
    "nga": {("tuning", "nga-vessels-pilot", True): 100,
            ("tuning", "nga-vessels-pilot", False): 95,
            ("validation", "nga-vessels-pilot", True): 100,
            ("validation", "nga-vessels-pilot", False): 96},
    "generated": {("stress", stratum, side): count for stratum, side, count in (
        ("flat", True, 6), ("flat", False, 6), ("shared-template", True, 6),
        ("shared-template", False, 6), ("collision", True, 2))},
}


def freeze(stage, output, binary):
    prior, sha = read_json(stage / "prior/results/plan.json")
    previous, prior_summary_sha = read_json(stage / "prior/results/summary.json")
    require(sha == PLAN_SHA and prior_summary_sha == PRIOR_SUMMARY_SHA, "historical evidence changed")
    require({method: r["calibration"]["cutoff"] for method, r in previous.items()} == CUTOFFS,
            "existing calibration differs")
    require(not output.exists(), "freeze into a fresh result directory")
    require(not git("status", "--porcelain"), "render from a clean committed checkout")
    corpora = {}
    for name, corpus in prior["corpora"].items():
        root = stage / name
        if name == "generated":
            subprocess.run([binary, "prepare-copy-quality-controls", root], check=True)
        index = corpus["index"]
        index_size = sum(len(fixture_bytes(root, row)) for row in index)
        originals = {row["id"].removesuffix("-original"): row
                     for row in corpus["queries"] if row["kind"] == "original"}
        require(Counter((r["cohort"], r["stratum"], r["expected"] is not None)
                        for r in originals.values()) == COUNTS[name], "original coverage differs")
        require(len({row["work"] for row in originals.values()}) == len(originals),
                "query sources repeat a work family")
        sources = [dict(id=id_, file=row["file"], sha256=row["sha256"])
                   for id_, row in originals.items()]
        write_new(root / "transform-sources.json", sources)
        subprocess.run([binary, "prepare-copy-transforms", root], check=True)
        rendered, rendered_sha = read_json(root / "transforms.json")
        queries = bind_renders(root, originals, rendered)
        check_gallery(index, queries)
        label_collisions(queries)
        if name == "generated":
            check_erasure(queries)
        corpora[name] = {
            "index": index, "queries": queries, "render_manifest_sha256": rendered_sha,
            "input_bytes": sum(r["bytes"] for r in originals.values() if r["expected"] is None)
            + index_size, "index_image_bytes": index_size,
            "rendered_bytes": sum(r["bytes"] for r in queries),
        }
    output.mkdir(mode=0o700)
    write_new(output / "plan.json", {
        "protocol": PROTOCOL, "protocol_text_sha256": digest(PROTOCOL_FILE.read_bytes()),
        "prior_summary_sha256": prior_summary_sha, "pilot_sha256": prior["pilot"],
        "corpora": corpora,
    })


def check_erasure(queries):
    erased = [r for r in queries if r["kind"] == "occlude" and r["stratum"] == "collision"]
    targets = {r["expected"] for r in erased}
    require(len(erased) == len(targets) == 2 and None not in targets
            and erased[0]["raster"] == erased[1]["raster"]
            and all(targets <= set(r["raster_targets"]) for r in erased),
            "occlusion did not erase the constructed difference")


def bind_renders(root, originals, rendered):
    require([(r["source"], r["observation"]["kind"]) for r in rendered] ==
            [(id_, cell) for id_ in originals for cell in CELLS], "missing or reordered render")
    queries = []
    for item in rendered:
        id_, row = item["source"], item["observation"]
        base = originals[id_]
        kind = row["kind"]
        width = max(1, 3 * base["width"] // 4) if kind == "squeeze" else base["width"]
        extension = "jpg" if kind.endswith("-jpeg") else "png"
        require(row["file"] == f"transforms/{id_}-{kind}.{extension}"
                and (row["width"], row["height"]) == (width, base["height"])
                and re.fullmatch(r"[0-9a-f]{64}", row["raster"])
                and len(fixture_bytes(root, row)) == row["bytes"], f"invalid render: {id_}/{kind}")
        queries.append(dict(row, id=f"{id_}-{kind}", **{k: base[k] for k in (
            "work", "stratum", "cohort", "expected", "source_sha256")}))
    return queries


def pinned_plan(path):
    plan, sha = read_json(path)
    require(sha == LOCK.read_text().split()[0] and plan["protocol"] == PROTOCOL
            and digest(PROTOCOL_FILE.read_bytes()) == plan["protocol_text_sha256"],
            "expected the frozen C2.3c plan and protocol")
    return plan, sha


def wilson(hits, total):
    p, z = hits / total, 1.959963984540054
    scale = 1 + z**2 / total
    center = (p + z**2 / (2 * total)) / scale
    margin = z * sqrt(p * (1 - p) / total + z**2 / (4 * total**2)) / scale
    return [max(0.0, center - margin), min(1.0, center + margin)]


def matched_hits(specs, rows, index, cutoff):
    ids = {item["sha256"]: i for i, item in enumerate(index)}
    result = defaultdict(dict)
    for spec, row in zip(specs, rows, strict=True):
        if spec["expected"] is not None:
            result[spec["cohort"], spec["stratum"], spec["kind"]][spec["work"]] = any(
                i == ids[spec["expected"]] for i, _ in accepted(row, cutoff)[:10])
    return result


def paired(a, b):
    require(a.keys() == b.keys(), "methods evaluated different work families")
    wins = sum(hit and not b[work] for work, hit in a.items())
    losses = sum(b[work] and not hit for work, hit in a.items())
    return {"wins": wins, "losses": losses, "paired_difference": (wins - losses) / len(a)}


def summarize(output):
    plan, sha = pinned_plan(output / "plan.json")
    report, baseline, identity = {}, {}, None
    for method, cutoff in CUTOFFS.items():
        run, raw = read_run(output / method, method, plan, (), PROTOCOL, plan_sha=sha, source=SOURCE)
        binding = [run[key] for key in ("checkout_head", "source_sha256", "benchmark_sha256")]
        require(identity is None or identity == binding, "methods used different revisions or builds")
        identity = binding
        method_report = {}
        for name, corpus in plan["corpora"].items():
            index, specs = corpus["index"], corpus["queries"]
            rows = raw[name]["first"]
            cells = summarize_trial(specs, rows, index, {"raw": None, "fixed": cutoff}, name == "nga")
            hits = matched_hits(specs, rows, index, cutoff)
            if method == "phash":
                baseline[name] = hits
            for cell in cells:
                key = tuple(cell[k] for k in ("cohort", "stratum", "cell"))
                pos, neg = cell["positive"], cell["negative"]
                if neg["requested"]:
                    cell["false_match_fraction"] = neg["false_hits"] / neg["requested"]
                if name == "nga":
                    cell["conditional_recall_10_wilson_95"] = wilson(pos["recall_10"], pos["requested"])
                if cell["policy"] == "fixed" and key in hits:
                    cell["paired_recall_10_vs_phash"] = paired(hits[key], baseline[name][key])
                    if name == "nga" and cell["cohort"] == "validation":
                        screen = PROTOCOL["screen"]
                        cell["screen_pass"] = (
                            pos["recall_10"] / pos["requested"] >= screen["minimum_recall_10"]
                            and cell["false_match_fraction"] <= screen["maximum_false_match_fraction"]
                        )
            method_report[name] = {
                "first_queries": len(rows), "warm_queries": len(raw[name]["warm"]),
                "first_query_ms": rows[0]["local_ns"] / 1e6,
                "first_ms": latency(rows), "warm_ms": latency(raw[name]["warm"]), "cells": cells,
            }
        report[method] = method_report
    write_new(output / "summary.json", {"plan_sha256": sha, "methods": report})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "run", "summarize"))
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--method", choices=WAVELET_PROTOCOL["methods"])
    parser.add_argument("--benchmark", type=Path)
    args = parser.parse_args()
    if args.mode == "freeze":
        require(args.benchmark, "freeze requires --benchmark")
        freeze(args.stage, args.output, args.benchmark.resolve())
    elif args.mode == "run":
        require(args.benchmark and args.method, "run requires --method and --benchmark")
        plan, sha = pinned_plan(args.output / "plan.json")
        return score_plan(args.stage, args.output / args.method, args.method, args.benchmark,
                          PROTOCOL, plan, sha, SOURCE)
    else:
        summarize(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
