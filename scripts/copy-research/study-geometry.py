#!/usr/bin/env python3
"""Bounded local/learned geometry comparison on the C2.4 frozen observations."""
import argparse
import os
import platform
import resource
from collections import defaultdict
from hashlib import file_digest
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

os.environ["OPENBLAS_NUM_THREADS"] = "1"

import cv2
import numpy as np

from candidates import git, json_rows
from compare import Detector
from fixtures import digest, read_json, require, write_new
from quality import cgroup, latency, reconcile, usage, warm_sample, write_rows
from study import GEOMETRY, SOURCE, cells, decision, measure, plan_at

POINTS = {"orb": (6, 16), "sift": (6, 16), "sscd": (0.75, 0.80)}
HERE = Path("scripts/copy-research")
GEOMETRY_SOURCE = (*SOURCE, *(str(HERE / name) for name in (
    "study-geometry.py", "compare.py", "learned.py", "requirements.txt", "requirements-learned.txt")))


def geometry_plan(plan):
    require(set(plan["corpora"]) == {"nga", "generated"}, "use the approved historical study")
    corpora = {}
    for name, corpus in plan["corpora"].items():
        queries = corpus["queries"]
        if name == "nga":
            works = set()
            for positive in (False, True):
                choices = {r["work"] for r in queries if r["cohort"] == "validation"
                           and (r["expected"] is not None) == positive}
                require(len(choices) >= 20, "incomplete geometry sample")
                works.update(sorted(choices, key=lambda w: (digest(w.encode()), w))[:20])
            queries = [r for r in queries if r["cohort"] == "validation" and r["work"] in works]
        else:
            queries = [r for r in queries if r["stratum"] in ("shared-template", "collision")]
        queries = [r for r in queries if r["kind"] in GEOMETRY]
        require(len(queries) == (280 if name == "nga" else 98), "geometry coverage changed")
        corpora[name] = {"index": corpus["index"], "queries": queries}
    return {"corpora": corpora}


def run(stage, plan, plan_sha, method, output, weights):
    require(not git("status", "--porcelain"), "use a clean committed checkout")
    output.mkdir(mode=0o700)
    start, before = perf_counter_ns(), cgroup()
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    model_info = None
    if method == "sscd":
        from learned import MODEL, SSCD, environment, load_model, torch
        require(weights, "supply the pinned licensed SSCD weights")
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        require(torch.version.cuda is None and torch.version.hip is None, "need CPU Torch")
        begin = perf_counter_ns()
        model = load_model(weights)
        model_info = {"model": MODEL, "load_ns": perf_counter_ns() - begin, "environment": environment()}
    samples, gallery_costs, errors = [], {}, 0
    for name, corpus in plan["corpora"].items():
        root = stage / name
        detector = SSCD(root, model) if method == "sscd" else Detector(method, root, None)
        begin = perf_counter_ns()
        index_rows, descriptions = [], []
        for spec in corpus["index"]:
            value, extract, diagnostics = detector.describe(spec)
            descriptions.append(value)
            index_rows.append(dict(id=spec["id"], sha256=spec["sha256"], extract_ns=extract,
                                   payload_bytes=value.nbytes, **diagnostics))
        if method == "sscd":
            detector.embeddings = np.stack(descriptions)
            storage = detector.embeddings.nbytes
        else:
            detector.descriptions = descriptions
            storage = sum(r["payload_bytes"] for r in index_rows)
        gallery_costs[name] = {"index_ns": perf_counter_ns() - begin, "descriptor_payload_bytes": storage,
                               "gallery_size": len(index_rows)}
        del descriptions
        write_rows(output / f"{name}-index.jsonl.gz", index_rows)

        def observations():
            nonlocal errors
            for trial, specs in (("first", corpus["queries"]), ("warm", warm_sample(corpus["queries"]))):
                for i, spec in enumerate(specs):
                    row = {key: spec[key] for key in ("id", "sha256", "cohort")}
                    begin = perf_counter_ns()
                    try:
                        value, extract, diagnostics = detector.describe(spec)
                        search = perf_counter_ns()
                        ranks = detector.rank(spec, value, diagnostics)
                        end = perf_counter_ns()
                        ties = sum(score == ranks[0][1] for _, score in ranks)
                        row.update(ranks=ranks, top_ties=ties, extract_ns=extract,
                                   retrieve_ns=end - search, local_ns=end - begin, **diagnostics)
                    except (OSError, ValueError, cv2.error) as error:
                        row["error"] = str(error)
                        errors += 1
                    if i % 32 == 0 and Path("/sys/fs/cgroup/memory.current").is_file():
                        samples.append(int(Path("/sys/fs/cgroup/memory.current").read_text()))
                    yield dict(row, trial=trial)
        write_rows(output / f"{name}.jsonl.gz", observations())
    write_new(output / "run.json", {
        "method": method, "plan_sha256": plan_sha, "checkout_head": git("rev-parse", "HEAD"),
        "source_sha256": {file: digest(Path(file).read_bytes()) for file in GEOMETRY_SOURCE},
        "thresholds": list(POINTS[method]), "query_errors": errors, "model": model_info,
        "python": platform.python_version(), "opencv": version("opencv-python-headless"), "numpy": np.__version__,
        "concurrency": 1, "galleries": gallery_costs, "cgroup_before": before, "cgroup_after": cgroup(),
        "cgroup_memory_sample_max_bytes": max(samples, default=None), "process": usage(resource.RUSAGE_SELF),
        "wall_seconds": (perf_counter_ns() - start) / 1e9,
        "raw_sha256": {p.name: digest(p.read_bytes()) for p in sorted(output.glob("*.gz"))},
    })
    return int(bool(errors))


def selected(row, threshold):
    hits = [i for i, score in row["ranks"][:50] if score >= threshold]
    tied = bool(hits) and row["top_ties"] > 1
    return hits, hits[0] if hits and not tied else None, tied


def raw_rank(row):
    hits = [i for i, _ in row["ranks"]]
    return hits, hits[0] if hits else None, False


def validate_rank(row, method, size):
    ranks = row["ranks"]
    ids = [i for i, _ in ranks]
    lo, hi = (-1, 1) if method == "sscd" else (1, 96)
    require("error" not in row and len(ids) == len(set(ids)) <= min(100, size)
            and all(type(i) is int and 0 <= i < size and lo <= score <= hi for i, score in ranks)
            and ranks == sorted(ranks, key=lambda r: (-r[1], r[0]))
            and row["top_ties"] == sum(score == ranks[0][1] for _, score in ranks)
            and row["local_ns"] >= row["retrieve_ns"] + row["extract_ns"] >= 0,
            "invalid geometric rank or timing")


def summarize(plan, sha, folder):
    report, hit_sets = {}, {}
    revision = None
    for method in (*POINTS, "phash", "rgb"):
        path = folder / method
        run_info, _ = read_json(path / "run.json")
        require(run_info["query_errors"] == 0 and run_info["plan_sha256"] == sha, "geometric run failed")
        revision = revision or run_info["checkout_head"]
        require(revision == run_info["checkout_head"], "geometry revision differs")
        if method in POINTS:
            require(run_info["thresholds"] == list(POINTS[method])
                    and set(run_info["source_sha256"]) == set(GEOMETRY_SOURCE), "geometry config changed")
        for file, expected in run_info["raw_sha256"].items():
            with (path / file).open("rb") as stream:
                require(file_digest(stream, "sha256").hexdigest() == expected, "geometry evidence changed")
        report[method], hit_sets[method] = {}, {}
        for name, corpus in plan["corpora"].items():
            specs = corpus["queries"]
            rows = defaultdict(list)
            for r in json_rows(path / f"{name}.jsonl.gz"):
                rows[r["trial"]].append(r)
            if method in POINTS:
                reconcile(specs, rows["first"])
                reconcile(warm_sample(specs), rows["warm"])
                index_rows = json_rows(path / f"{name}-index.jsonl.gz")
                require([(r["id"], r["sha256"]) for r in index_rows] ==
                        [(r["id"], r["sha256"]) for r in corpus["index"]], "geometry gallery changed")
                require(sum(r["payload_bytes"] for r in index_rows) ==
                        run_info["galleries"][name]["descriptor_payload_bytes"], "geometry storage differs")
                first = {r["id"]: r for r in rows["first"]}
                for r in rows["first"] + rows["warm"]:
                    validate_rank(r, method, len(index_rows))
                    require(r["ranks"] == first[r["id"]]["ranks"], "warm geometry rank changed")
                policies = {str(point): (lambda r, p=point: selected(r, p)) for point in POINTS[method]}
            else:
                wanted = {(r["cohort"], r["id"]): r for r in rows["first"]}
                rows["first"] = [wanted[q["cohort"], q["id"]] for q in specs]
                reconcile(specs, rows["first"])
                rows["warm"] = []
                policies = {"fixed": lambda r: decision(r, method, {"phash": 5, "rgb": 3_059_113}[method])}
            policies["raw"] = raw_rank
            outcomes = []
            for key, sample in cells(corpus, rows["first"]).items():
                for label, classify in policies.items():
                    metrics, hits = measure(sample, classify, conditional=name == "nga")
                    hit_sets[method][name, *key, label] = hits
                    outcomes.append(dict(zip(("scope", "group", "cohort", "kind"), key),
                                         policy=label, **metrics))
            report[method][name] = {"first_ms": latency(rows["first"]), "warm_ms": latency(rows["warm"]),
                                    "first_queries": len(rows["first"]), "warm_queries": len(rows["warm"]),
                                    "cells": outcomes}
    for method in POINTS:
        for name, details in report[method].items():
            for cell in details["cells"]:
                key = (name, *(cell[k] for k in ("scope", "group", "cohort", "kind")))
                geometric = hit_sets[method][key + (cell["policy"],)]
                baseline_point = "raw" if cell["policy"] == "raw" else "fixed"
                for comparator in ("phash", "rgb"):
                    baseline = hit_sets[comparator][key + (baseline_point,)]
                    cell[f"paired_vs_{comparator}"] = {
                        "wins": len(geometric - baseline), "losses": len(baseline - geometric)}
    return {"plan_sha256": sha, "reports": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "summarize"))
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--method", choices=POINTS)
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    plan, sha = plan_at(args.output / "plan.json")
    selected_plan = geometry_plan(plan)
    if args.mode == "run":
        require(args.method, "select a geometric method")
        return run(args.stage, selected_plan, sha, args.method, args.output / args.method, args.weights)
    write_new(args.output / "geometry.json", summarize(selected_plan, sha, args.output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
