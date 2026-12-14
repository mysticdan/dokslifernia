#!/usr/bin/env python3
"""Freeze and score C2.4 development observations with the existing Rust ranker."""
import argparse
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from candidates import (
    PAYLOAD, PLAN_SHA, SCORE_LIMIT, WAVELET_SOURCE, git, read_run, score_plan, validate_ranks,
)
from fixtures import digest, fixture_bytes, read_json, require, write_new
from quality import accepted, label_collisions, latency, upper_bound
from transforms import CELLS, CUTOFFS, LOCK, check_erasure, wilson

METHODS = (*CUTOFFS, "luma", "hybrid")
PAYLOADS = dict(PAYLOAD, luma=32)
SCORE_LIMIT["luma"] = 16 * 16_320**2
HISTORICAL = ("resize", "jpeg", "resize-jpeg", "crop", "overlay", "screenshot", "rotation",
              "extreme", "full-png", "full-jpeg20", "tiny-png")
KINDS = ("original", *HISTORICAL, *CELLS)
PROTOCOL_FILE = Path("docs/evidence/c2-4/protocol.md")
SOURCE = (*WAVELET_SOURCE, "crates/server/examples/benchmark/hybrid.rs",
          "crates/server/examples/benchmark/transforms.rs", "scripts/copy-research/study.py",
          "scripts/copy-research/transforms.py", "scripts/dataset-review.py", str(PROTOCOL_FILE))
PROTOCOL = {"version": "c2-4/1", "methods": list(METHODS), "fixed_cutoffs": CUTOFFS,
            "raw_cap": 100, "cutoff_cap": 50, "warm_seed": 271828, "warm_per_cell_side": 4,
            "luma_cutoff": "one below nearest NGA extreme tuning negative distance",
            "hybrid_phash_corroboration_top": 10}
GEOMETRY = ("crop", "rotation", "rotate-15", "mirror", "screenshot", "squeeze", "rotate-mask-jpeg")


def render(root, binary, sources, mode):
    write_new(root / "study-sources.json",
              [dict(id=id_, file=row["file"], sha256=row["sha256"], render_edits=not row.get("native_variant"))
               for id_, row in sources.items()])
    subprocess.run([binary, "prepare-copy-study", root, mode], check=True, timeout=600)
    manifest, manifest_sha = read_json(root / "study-renders.json")
    require([(r["source"], r["observation"]["kind"]) for r in manifest] ==
            [(id_, kind) for id_, row in sources.items()
             for kind in (("original",) if row.get("native_variant") else KINDS)], "missing or reordered render")
    queries = []
    for entry in manifest:
        id_, row = entry["source"], entry["observation"]
        base = sources[id_]
        kind = row["kind"]
        if base.get("native_variant"):
            kind = "natural-variant"
        if row["kind"] == "original":
            require(all(row[k] == base[k] for k in ("file", "sha256")), "original rendition changed")
        else:
            require(row["file"].startswith(f"study-edits/{id_}-{kind}."), "unexpected render path")
        require(len(fixture_bytes(root, row)) == row["bytes"], "render byte count changed")
        queries.append(dict(row, kind=kind, id=f"{id_}-{kind}", work=base["work"], source=base["source"],
                            stratum=base["stratum"], cohort=base["cohort"], expected=base["expected"],
                            source_sha256=base["sha256"], hard_negative=base.get("hard_negative", False)))
    label_collisions(queries)
    return {"queries": queries, "render_manifest_sha256": manifest_sha,
            "query_bytes": sum(r["bytes"] for r in queries),
            "rendered_bytes": sum(r["observation"]["bytes"] for r in manifest
                                  if r["observation"]["kind"] != "original")}


def validate_cohort(corpus):
    index, queries = corpus["index"], corpus["queries"]
    shas = {row["sha256"] for row in index}
    require(1 <= len(index) <= 10_000 and len(index) == len(shas)
            and [r["sha256"] for r in index] == sorted(shas), "invalid frozen digest-ordered gallery")
    require(len({(r["cohort"], r["id"]) for r in queries}) == len(queries) and len(queries) <= 512 * 24,
            "duplicate or excessive queries")
    by_work = {}
    for row in queries:
        same = by_work.setdefault(row["work"], (row["cohort"], row["expected"]))
        require((row["cohort"], row["expected"]) == same, "family crosses cohort or target")
        expected, kind = row["expected"], row["kind"]
        require((expected is None or expected in shas)
                and (row["source_sha256"] in shas) == (expected is not None and kind != "natural-variant")
                and (row["sha256"] not in shas or row["sha256"] == expected)
                and (kind != "original" or expected is None or row["sha256"] == expected)
                and (kind != "natural-variant" or expected is not None and row["sha256"] not in shas),
                f"gallery leakage or changed target: {row['id']}")


def base_plan(corpora, **bindings):
    for corpus in corpora.values():
        validate_cohort(corpus)
    return {"protocol": PROTOCOL, "protocol_text_sha256": digest(PROTOCOL_FILE.read_bytes()),
            "corpora": corpora, **bindings}


def freeze_history(stage, output, binary):
    prior, prior_sha = read_json(stage / "prior/results/plan.json")
    extended, extended_sha = read_json(stage / "extended/results/plan.json")
    historical, hist_sha = read_json(stage / "archive/nga/copy.json")
    require(prior_sha == PLAN_SHA and extended_sha == LOCK.read_text().split()[0]
            and hist_sha == "2c717b4af8e1c4b80bee4d502e4c7d0d13d21f4e85287531f5dc467c8ac2543f",
            "historical development manifests changed")
    require(not output.exists() and not git("status", "--porcelain"), "use fresh output and clean revision")
    corpora = {}
    for name, before in prior["corpora"].items():
        root = stage / name
        if name == "generated":
            subprocess.run([binary, "prepare-copy-quality-controls", root], check=True)
        sources = {r["id"].removesuffix("-original"): dict(r, source=name)
                   for r in before["queries"] if r["kind"] == "original"}
        require(len(sources) == {"nga": 391, "generated": 26}[name], "historical source coverage changed")
        corpus = render(root, binary, sources, "historical")
        corpus["index"] = before["index"]
        corpus["index_image_bytes"] = sum(len(fixture_bytes(root, r)) for r in corpus["index"])
        by_id = {r["id"]: r for r in corpus["queries"]}
        prior_queries = before["queries"] + extended["corpora"][name]["queries"]
        for r in prior_queries:
            require(all(by_id[r["id"]][k] == r[k] for k in ("sha256", "raster", "expected")),
                    f"historical render changed: {r['id']}")
        if name == "generated":
            check_erasure(corpus["queries"])
        else:
            for rows in historical["cohorts"].values():
                for r in rows:
                    id_ = r["id"].removesuffix("-exact").removesuffix("-negative")
                    id_ += "-original" if r["kind"] in ("exact", "negative") else ""
                    require(by_id[id_]["sha256"] == r["sha256"], f"C2.1 query changed: {id_}")
        corpora[name] = corpus
    output.mkdir(mode=0o700)
    write_new(output / "plan.json", base_plan(corpora, prior_sha256=prior_sha,
                                               extended_sha256=extended_sha, c21_sha256=hist_sha))


def freeze_approved(stage, rows, binding, binary):
    gallery = sorted((r for r in rows if r["role"] in {"index", "development-positive"}),
                     key=lambda r: r["sha256"])
    sources = {}
    for r in rows:
        if r["role"] != "index":
            sources[r["id"]] = dict(r, cohort="approved-development")
    corpus = render(stage / "approved", binary, sources, "approved")
    corpus["index"] = gallery
    corpus["index_image_bytes"] = sum(r["bytes"] for r in gallery)
    write_new(stage / "plan.json", base_plan({"approved": corpus}, approved_cohort_sha256=binding))


def plan_at(path):
    plan, sha = read_json(path)
    require(plan["protocol"] == PROTOCOL
            and plan["protocol_text_sha256"] == digest(PROTOCOL_FILE.read_bytes()), "study protocol changed")
    for corpus in plan["corpora"].values():
        validate_cohort(corpus)
    return plan, sha


def check_row(row, gallery, method):
    if method != "hybrid":
        return validate_ranks(row, gallery, method)
    require("error" not in row, f"hybrid query failed: {row['id']}")
    raw = row["raw"]
    require(len(raw) <= 100 and len(raw) == len(set(raw)) and all(
        type(i) is int and 0 <= i < len(gallery) for i in raw), "invalid hybrid candidates")
    for key in ("union", "corroborated"):
        accepted_ids, assigned, reason = (row[key][k] for k in ("accepted", "assigned", "reason"))
        require(len(accepted_ids) <= 50 and len(accepted_ids) == len(set(accepted_ids))
                and accepted_ids == [i for i in raw if i in accepted_ids]
                and (assigned is None or assigned in accepted_ids)
                and (reason == "no-result") == (not accepted_ids)
                and (assigned is not None) == (reason in ("exact", "visual"))
                and (reason == "exact") == (row["sha256"] in gallery), "invalid hybrid verification")
    keys = ("extract_ns", "retrieve_ns", "local_ns", "fusion_ns", "union_verify_ns", "corroborated_verify_ns")
    require(all(type(row[k]) is int and row[k] >= 0 for k in keys)
            and row["retrieve_ns"] >= row["fusion_ns"]
            and row["local_ns"] >= sum(row[k] for k in keys if k not in ("local_ns", "fusion_ns")),
            "invalid hybrid timing")


def check_hybrid_parity(hybrid, phash, rgb):
    # Reconstruct policy evidence from the independently measured standalone lists.
    p, r = ([entry[0] for entry in row["ranks"]] for row in (phash, rgb))
    merged = list(dict.fromkeys(i for j in range(max(len(p), len(r)))
                                for ids in (p, r) for i in ids[j:j + 1]))[:100]
    require(merged == hybrid["raw"], "hybrid candidates differ from standalone scans")
    p_pass = [i for i, _ in accepted(phash, CUTOFFS["phash"])]
    r_pass = [i for i, _ in accepted(rgb, CUTOFFS["rgb"])]
    exact = p_pass and phash["ranks"][0][1] == 1
    p_best = p_pass[0] if p_pass else None
    r_best = r_pass[0] if r_pass else None
    supported = r_best is not None and rgb["top_ties"] == 1 and r_best in p[:10]
    conflict = p_best is not None and r_best is not None and p_best != r_best
    for key, extra, ambiguous in (
        ("union", r_pass, conflict or bool(r_pass and rgb["top_ties"] > 1)),
        ("corroborated", [r_best] if supported else [], conflict),
    ):
        if exact:
            outcome = {"accepted": [p_best], "assigned": p_best, "reason": "exact"}
        else:
            passing = set(p_pass + extra)
            result = [i for i in merged if i in passing][:50]
            if not result:
                assigned, reason = None, "no-result"
            elif ambiguous or (p_pass and phash["top_ties"] > 1):
                assigned, reason = None, "ambiguous"
            else:
                assigned, reason = p_best if p_best is not None else r_best, "visual"
            outcome = {"accepted": result, "assigned": assigned, "reason": reason}
        require(outcome == hybrid[key], f"hybrid verification differs from standalone evidence: {key}")


def decision(row, method, point):
    if method == "hybrid":
        if point == "raw":
            hits = row["raw"]
            return hits, hits[0] if hits else None, False
        outcome = row[point]
        return outcome["accepted"], outcome["assigned"], outcome["reason"] == "ambiguous"
    raw = point is None
    hits = [i for i, _ in accepted(row, point)]
    tied = bool(hits) and row["top_ties"] > 1 and not raw
    return hits, hits[0] if hits and not tied else None, tied


def measure(sample, classify, *, conditional=False):
    counts = Counter()
    hits10 = set()
    family = []
    for spec, row, target in sample:
        hits, assigned, tied = classify(row)
        kin = spec["work"]
        known = spec["raster_source_count"] > 1
        counts.update({"queries": 1, "positive": target is not None, "negative": target is None,
                       "with_candidates": bool(hits), "coverage": assigned is not None,
                       "abstained": assigned is None, "no_result": not hits, "score_ambiguity": tied,
                       "known_raster_ambiguity": known, "known_ambiguity_assigned": known and assigned is not None,
                       "correct_first": assigned is not None and assigned == target,
                       "wrong_first": assigned is not None and assigned != target and target is not None,
                       "incorrect_ranked_first": bool(hits) and hits[0] != target and target is not None,
                       "negative_with_candidates": target is None and bool(hits),
                       "negative_assigned": target is None and assigned is not None})
        for k in (1, 10, 100):
            counts[f"recall_{k}"] += target is not None and target in hits[:k]
        key = (spec["cohort"], spec["id"])
        if target is not None and target in hits[:10]:
            hits10.add(key)
        family.append((kin, target is None, bool(hits), assigned is not None and assigned != target))
    negative_families = {work for work, negative, _, _ in family if negative}
    negative_hits = {work for work, negative, hit, _ in family if negative and hit}
    wrong = {work for work, _, _, wrong in family if wrong}
    result = dict(counts, precision=counts["correct_first"] / counts["coverage"] if counts["coverage"] else None,
                  coverage_fraction=counts["coverage"] / counts["queries"],
                  false_match_fraction=counts["negative_with_candidates"] / counts["negative"]
                  if counts["negative"] else None,
                  negative_families=len(negative_families), negative_hit_families=len(negative_hits),
                  incorrectly_assigned_families=len(wrong), families=len({row[0] for row in family}))
    if conditional:
        if counts["positive"]:
            result["conditional_recall_10_wilson_95"] = wilson(counts["recall_10"], counts["positive"])
        if counts["negative"]:
            result["conditional_false_match_upper_95"] = upper_bound(counts["negative_with_candidates"],
                                                                      counts["negative"])
    return result, hits10


def cells(corpus, rows):
    gallery = {r["sha256"]: i for i, r in enumerate(corpus["index"])}
    by_cell = defaultdict(list)
    for spec, row in zip(corpus["queries"], rows, strict=True):
        scopes = [("all", "*"), ("source", spec["source"]), ("stratum", spec["stratum"]),
                  ("source-stratum", f"{spec['source']}/{spec['stratum']}")]
        if spec["hard_negative"]:
            scopes.append(("hard-negative", "*"))
        for scope, key in scopes:
            by_cell[scope, key, spec["cohort"], spec["kind"]].append((spec, row, gallery.get(spec["expected"])))
    return by_cell


def build_results(plan, collected, cutoffs):
    reports, paired_hits = {}, {}
    for method, all_rows in collected.items():
        reports[method], paired_hits[method] = {}, {}
        for name, corpus in plan["corpora"].items():
            raw = all_rows[name]
            points = {"raw": "raw", "union": "union", "corroborated": "corroborated"} if method == "hybrid" else (
                {"raw": None, "cutoff": cutoffs[method]} if method in cutoffs else {"raw": None})
            report = {"first_queries": len(raw["first"]), "warm_queries": len(raw["warm"]),
                      "first_ms": latency(raw["first"]), "warm_ms": latency(raw["warm"]), "cells": []}
            if method == "hybrid":
                report["verification_first_ms"] = {}
                for k in ("fusion_ns", "union_verify_ns", "corroborated_verify_ns"):
                    values = sorted(r[k] / 1e6 for r in raw["first"])
                    report["verification_first_ms"][k.removesuffix("_ns")] = {
                        "p50": median(values), "p95": values[(len(values) * 95 + 99) // 100 - 1]}
            for key, sample in cells(corpus, raw["first"]).items():
                for label, point in points.items():
                    metrics, hits = measure(sample, lambda r: decision(r, method, point), conditional=name == "nga")
                    # Store matched query successes for each cell so repeated edits are never pooled.
                    signal = name, *key, label
                    paired_hits[method][signal] = hits
                    report["cells"].append(dict(zip(("scope", "group", "cohort", "kind"), key),
                                                policy=label, **metrics))
            reports[method][name] = report
    for method, corpora in reports.items():
        for name, report in corpora.items():
            for cell in report["cells"]:
                scope = name, *(cell[k] for k in ("scope", "group", "cohort", "kind"))
                signal = scope + (cell["policy"],)
                operating_point = "raw" if cell["policy"] == "raw" else "cutoff"
                ours = paired_hits[method][signal]
                for comparator in ("phash", "rgb"):
                    if comparator != method and comparator in paired_hits:
                        theirs = paired_hits[comparator][scope + (operating_point,)]
                        cell[f"paired_vs_{comparator}"] = {"wins": len(ours - theirs), "losses": len(theirs - ours)}
    return reports


def summarize(plan, sha, folder):
    collected, run_identity = {}, None
    payloads = dict(PAYLOADS)
    for method in METHODS:
        path = folder / method
        if method == "hybrid":
            # The two fixed descriptors, Option storage, and alignment are all reported.
            payloads[method] = 120
        run, rows = read_run(path, method, plan, (), PROTOCOL, plan_sha=sha, source=SOURCE,
                             check=check_row, payloads=payloads)
        identity = [run[k] for k in ("checkout_head", "source_sha256", "benchmark_sha256")]
        require(run_identity is None or run_identity == identity, "methods used different builds")
        run_identity = identity
        collected[method] = rows
    for name in plan["corpora"]:
        for trial in ("first", "warm"):
            for hybrid, phash, rgb in zip(*(collected[m][name][trial] for m in ("hybrid", "phash", "rgb")),
                                          strict=True):
                check_hybrid_parity(hybrid, phash, rgb)
    cutoffs = dict(CUTOFFS)
    if "nga" in plan["corpora"]:
        negatives = [(q["id"], -r["ranks"][0][1]) for q, r in zip(plan["corpora"]["nga"]["queries"],
                     collected["luma"]["nga"]["first"], strict=True)
                     if q["cohort"] == "tuning" and q["expected"] is None and q["kind"] == "extreme"
                     and r["ranks"]]
        require(negatives, "no eligible luma tuning negatives")
        cutoff = min(n for _, n in negatives) - 1
        cutoffs["luma"] = cutoff
        calibration = {"eligible": len(negatives), "cutoff": cutoff,
                       "limiting_ids": [q for q, n in negatives if n == cutoff + 1]}
    else:
        calibration = None  # New cohorts do not fit a threshold on their own development outcomes.
    return {"cutoffs": cutoffs, "luma_calibration": calibration, "plan_sha256": sha,
            "reports": build_results(plan, collected, cutoffs)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze-history", "run", "summarize"))
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("--method", choices=METHODS)
    args = parser.parse_args()
    if args.mode == "freeze-history":
        freeze_history(args.stage, args.output, args.benchmark.resolve(strict=True))
        return 0
    plan, sha = plan_at(args.plan or args.output / "plan.json")
    if args.mode == "run":
        require(args.method and args.benchmark, "supply method and locked benchmark example")
        return score_plan(args.stage, args.output / args.method, args.method, args.benchmark,
                          PROTOCOL, plan, sha, SOURCE)
    write_new(args.output / "summary.json", summarize(plan, sha, args.output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
