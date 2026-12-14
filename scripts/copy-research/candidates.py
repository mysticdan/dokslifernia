#!/usr/bin/env python3
"""Evaluate the C2.3 or C2.3b descriptors on the frozen C2.1 and C2.2c fixtures."""
import argparse
import gzip
import json
import platform
import resource
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter_ns

from fixtures import digest, read_json, require, write_new
from quality import (
    CAP, PRIMARY, RAW_CAP, accepted, cgroup, frozen_rows, group, latency, metrics,
    reconcile, upper_bound, usage, warm_sample, write_rows,
)

PLAN_SHA = "f4bf4f31903b6b91e02b78db9cc92cab54b40d0650d3a990216417314b575de1"
METHODS = ("phash", "dct", "rgb")
WAVELET = "haar-v1"
PAYLOAD = {"phash": 8, "dct": 70, "rgb": 96, WAVELET: 126}
SCORE_LIMIT = {"phash": 64, "dct": 35 * 32_768**2, "rgb": 48 * 16_320**2,
               WAVELET: 63 * 32_768**2}
PROTOCOL = {
    "version": 1,
    "purpose": "development-only",
    "raw_cap": RAW_CAP,
    "cutoff_cap": CAP,
    "baseline_cutoff": PRIMARY,
    "calibration": "integer distance strictly below nearest tuning extreme negative (0/95)",
    "source_decision_diagnostic": "return first accepted result only when best score is unique",
}
SOURCE = (
    "Cargo.lock", "rust-toolchain.toml", "crates/core/src/lib.rs",
    "crates/server/examples/benchmark.rs", "crates/server/examples/benchmark/candidates.rs",
    "crates/server/examples/benchmark/external.rs", "crates/server/examples/benchmark/quality.rs",
    "scripts/copy-research/candidates.py", "scripts/copy-research/fixtures.py",
    "scripts/copy-research/quality.py",
)
WAVELET_PROTOCOL = dict(PROTOCOL, version=2, methods=[*METHODS, WAVELET])
WAVELET_SOURCE = (
    *SOURCE, "Cargo.toml", "crates/core/Cargo.toml", "crates/server/Cargo.toml",
    "crates/server/examples/benchmark/wavelet.rs",
)


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def json_rows(path):
    with gzip.open(path, "rt") as stream:
        return [json.loads(line) for line in stream]


def inputs(stage, plan_path):
    plan, plan_sha = read_json(plan_path)
    require(plan_sha == PLAN_SHA, "expected the exact C2.2c development plan")
    historical, old_rows = frozen_rows(stage / "archive/nga")
    require(plan["corpora"]["nga"]["index"] == historical["index"], "historical index differs")
    extra = [dict(spec, cohort=cohort) for cohort, specs in historical["cohorts"].items()
             for spec in specs]
    return plan, extra, old_rows


def receive(helper):
    line = helper.stdout.readline()
    require(line, "benchmark helper exited before sending its reply")
    return json.loads(line)


def request(helper, spec):
    helper.stdin.write(json.dumps({key: spec[key] for key in ("file", "sha256")}) + "\n")
    helper.stdin.flush()
    return receive(helper)


def trials(name, queries, historical):
    yield "first", queries
    yield "warm", warm_sample(queries)
    if name == "nga" and historical:
        yield "historical", historical


def run(stage, output, method, binary, protocol=PROTOCOL):
    plan, historical, _ = inputs(stage, stage / "results/plan.json")
    source = WAVELET_SOURCE if protocol == WAVELET_PROTOCOL else SOURCE
    return score_plan(stage, output, method, binary, protocol, plan, PLAN_SHA, source, historical)


def score_plan(stage, output, method, binary, protocol, plan, plan_sha, source, historical=()):
    require(not git("status", "--porcelain"), "measure from a clean committed checkout")
    output.mkdir()
    start, before = perf_counter_ns(), cgroup()
    memory = Path("/sys/fs/cgroup/memory.current")
    samples = [int(before["memory.current"])] if "memory.current" in before else []
    failed, galleries = 0, {}
    for name, corpus in plan["corpora"].items():
        gallery, queries = corpus["index"], corpus["queries"]
        with subprocess.Popen([str(binary.resolve()), "score-copy-fixtures", str(stage / name),
                               method, str(len(gallery))], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as helper:
            index_start = perf_counter_ns()
            index_rows = [dict(request(helper, spec), id=spec["id"], sha256=spec["sha256"])
                          for spec in gallery]
            galleries[name] = dict(receive(helper), index_ns=perf_counter_ns() - index_start,
                                   perceptually_eligible=sum(r["eligible"] for r in index_rows))
            write_rows(output / f"{name}-index.jsonl.gz", index_rows)

            def observations():
                nonlocal failed
                for trial, specs in trials(name, queries, historical):
                    for i, spec in enumerate(specs):
                        start = perf_counter_ns()
                        response = request(helper, spec)
                        elapsed = perf_counter_ns() - start
                        row = {key: spec[key] for key in ("id", "sha256", "cohort")}
                        if "error" in response:
                            failed += 1
                        else:
                            response.update(response.pop("ranking"), local_ns=elapsed)
                        if samples and i % 64 == 0:
                            samples.append(int(memory.read_text()))
                        yield dict(row, **response, trial=trial)
            write_rows(output / f"{name}.jsonl.gz", observations())
            helper.stdin.close()
            require(helper.wait(timeout=30) == 0, "benchmark helper failed")
    write_new(output / "run.json", {
        "protocol": protocol, "method": method, "plan_sha256": plan_sha,
        "checkout_head": git("rev-parse", "HEAD"),
        "source_sha256": {file: digest(Path(file).read_bytes())
                          for file in source},
        "benchmark_sha256": digest(binary.read_bytes()), "concurrency": 1,
        "python": platform.python_version(), "platform": platform.platform(),
        "rustc": subprocess.check_output(["rustc", "-Vv"], text=True).strip(),
        "cpu_model": next((line.partition(":")[2].strip() for line in
                           Path("/proc/cpuinfo").read_text().splitlines()
                           if line.startswith("model name")), None),
        "process": usage(resource.RUSAGE_SELF), "reaped_children": usage(resource.RUSAGE_CHILDREN),
        "cgroup_before": before, "cgroup_after": cgroup(),
        "cgroup_memory_sample_max_bytes": max(samples) if samples else None,
        "wall_seconds": (perf_counter_ns() - start) / 1e9,
        "galleries": galleries,
        "raw_sha256": {path.name: digest(path.read_bytes()) for path in sorted(output.glob("*.gz"))},
        "query_errors": failed,
    })
    return int(failed > 0)


def validate_ranks(row, index, method):
    require("error" not in row, f"query failed: {row['id']}")
    ranks = row["ranks"]
    count, ties = row["eligible_count"], row["top_ties"]
    indices = {i for i, _ in ranks}
    exact = method == "phash" and row["sha256"] in index
    visible_ties = sum(score == ranks[0][1] for _, score in ranks)
    require(type(row["eligible"]) is bool and 0 <= count <= len(index)
            and len(indices) == len(ranks) == min(RAW_CAP, count)
            and all(type(i) is int and type(score) is int and 0 <= i < len(index)
                    and -SCORE_LIMIT[method] <= score <= int(exact)
                    and (score == 1) == (exact and row["sha256"] == index[i])
                    for i, score in ranks)
            and ranks == sorted(ranks, key=lambda val: (-val[1], val[0]))
            and (not exact or bool(ranks) and ranks[0][1] == 1)
            and (row["eligible"] or count == int(exact))
            and visible_ties <= ties <= count
            and (ties == visible_ties or visible_ties == RAW_CAP)
            and all(type(row[key]) is int and row[key] >= 0
                    for key in ("extract_ns", "retrieve_ns", "local_ns"))
            and row["local_ns"] >= row["extract_ns"] + row["retrieve_ns"],
            f"invalid raw ranking: {row['id']}")


def read_run(path, method, plan, historical, protocol=PROTOCOL, *, plan_sha=PLAN_SHA, source=None,
             check=validate_ranks, payloads=PAYLOAD):
    run, _ = read_json(path / "run.json")
    require(run["method"] == method and run["protocol"] == protocol and run["query_errors"] == 0
            and run["plan_sha256"] == plan_sha, "run configuration or query failures")
    if source is None and protocol == WAVELET_PROTOCOL:
        source = WAVELET_SOURCE
    if source is not None:
        require(set(run["source_sha256"]) == set(source), "incomplete source manifest")
    all_rows = {}
    expected_files = {f"{name}{suffix}.jsonl.gz" for name in plan["corpora"]
                      for suffix in ("", "-index")}
    require(set(run["raw_sha256"]) == expected_files, "unexpected rank or index files")
    for file, sha in run["raw_sha256"].items():
        require(digest((path / file).read_bytes()) == sha, f"raw evidence digest changed: {file}")
    for name, corpus in plan["corpora"].items():
        gallery = [r["sha256"] for r in corpus["index"]]
        index_rows = json_rows(path / f"{name}-index.jsonl.gz")
        require([(r["id"], r["sha256"]) for r in index_rows] ==
                [(r["id"], r["sha256"]) for r in corpus["index"]]
                and all(type(r["eligible"]) is bool and type(r["extract_ns"]) is int
                        and r["extract_ns"] >= 0 for r in index_rows),
                "index evidence does not reconcile")
        costs = run["galleries"][name]
        require(costs["descriptor_bytes_per_record"] == payloads[method]
                and costs["gallery_payload_bytes"] == len(gallery) * payloads[method]
                and costs["gallery_reserved_bytes"] >= len(gallery) * (payloads[method] + 32)
                and costs["perceptually_eligible"] == sum(r["eligible"] for r in index_rows),
                "invalid index cost or eligibility count")
        rows = defaultdict(list)
        for row in json_rows(path / f"{name}.jsonl.gz"):
            check(row, gallery, method)
            if method == "hybrid":
                rows[row["trial"]].append(row)
                continue
            exact = method == "phash" and row["sha256"] in gallery
            if row["eligible"]:
                expected_count = costs["perceptually_eligible"]
                if exact and not index_rows[gallery.index(row["sha256"])]["eligible"]:
                    expected_count += 1
                require(row["eligible_count"] == expected_count, "incomplete eligible scan")
            require(all(score == 1 or index_rows[i]["eligible"] for i, score in row["ranks"]),
                    "rank includes an ineligible reference")
            rows[row["trial"]].append(row)
        require(list(rows) == [t for t, _ in trials(name, corpus["queries"], historical)],
                "unexpected result trials")
        for trial, specs in trials(name, corpus["queries"], historical):
            reconcile(specs, rows[trial])
        first = {(row["cohort"], row["id"]): row for row in rows["first"]}
        require(all(same_ranking(row, first[row["cohort"], row["id"]]) for row in rows["warm"]),
                "warm rank or eligibility changed")
        all_rows[name] = rows
    return run, all_rows


def same_ranking(a, b):
    keys = ("eligible", "raw", "union", "corroborated") if "raw" in a else (
        "eligible", "ranks", "eligible_count", "top_ties")
    return all(a[key] == b[key] for key in keys)


def calibrate(specs, rows):
    negatives = [(spec["id"], -row["ranks"][0][1] if row["ranks"] else None)
                 for spec, row in zip(specs, rows, strict=True)
                 if spec["cohort"] == "tuning" and spec["kind"] == "extreme"
                 and spec["expected"] is None]
    require(len(negatives) == 95, "calibration needs all 95 extreme tuning negatives")
    observed = [distance for _, distance in negatives if distance is not None]
    require(observed and min(observed) >= 0, "no valid negative calibration distances")
    floor = min(observed)
    return {"nearest_negative_distance": floor, "cutoff": floor - 1,
            "negatives": len(negatives), "with_raw_ranks": len(observed),
            "limiting_queries": [id_ for id_, value in negatives if value == floor]}


def decisions(sample, cutoff):
    result = Counter(queries=len(sample))
    for spec, row, target in sample:
        hits = accepted(row, cutoff)
        known = spec.get("raster_source_count", 1) > 1
        tied = bool(hits) and row["top_ties"] > 1
        decision = bool(hits) and not tied
        result.update({"no_result": not hits, "tied_abstention": tied,
                       "known_raster_ambiguity": known,
                       "known_raster_ambiguity_assigned": known and decision,
                       "correct_first": decision and hits[0][0] == target,
                       "wrong_first": decision and target is not None and hits[0][0] != target,
                       "false_hits": decision and target is None})
    assigned = result["correct_first"] + result["wrong_first"] + result["false_hits"]
    return dict(result, assigned=assigned,
                precision=result["correct_first"] / assigned if assigned else None)


def summarize_trial(specs, rows, index, points, matched):
    targets = {item["sha256"]: i for i, item in enumerate(index)}
    groups, joint = defaultdict(list), defaultdict(list)
    for spec, row in zip(specs, rows, strict=True):
        sample = (spec, row, targets.get(spec["expected"]))
        key = group(spec)
        groups[key].append(sample)
        joint[key[:3]].append(sample)
    cells = []
    for key, sample in joint.items():
        for label, cutoff in points.items():
            positive = metrics(groups[key + (True,)], cutoff)
            negative = metrics(groups[key + (False,)], cutoff)
            total_accepted = positive.get("accepted", 0) + negative.get("accepted", 0)
            if matched and key[0] in ("tuning", "validation") and negative["requested"]:
                negative["conditional_upper_95"] = upper_bound(negative["false_hits"],
                                                               negative["requested"])
            cells.append(dict(zip(("cohort", "stratum", "cell"), key), policy=label,
                              positive=positive, negative=negative,
                              precision=positive.get("recall_1", 0) / total_accepted
                              if total_accepted else None,
                              unique_first=decisions(sample, cutoff)))
    return cells


def summarize(stage, output, protocol=PROTOCOL):
    plan, historical, c21 = inputs(stage, output / "plan.json")
    report, identity = {}, None
    for method in protocol.get("methods", METHODS):
        run, all_rows = read_run(output / method, method, plan, historical, protocol)
        run_identity = [run[k] for k in ("checkout_head", "source_sha256", "benchmark_sha256")]
        require(identity is None or identity == run_identity, "methods used different builds")
        identity = run_identity
        if method == "phash":
            require(len(c21) == len(all_rows["nga"]["historical"]) and all(
                row["ranks"] == old["ranks"] and row["eligible"] == old["descriptor"]["eligible"]
                for row, old in zip(all_rows["nga"]["historical"], c21)), "C2.1 baseline rank drift")
            for name in plan["corpora"]:
                prior = [r for r in json_rows(stage / "prior/results" / f"{name}.jsonl.gz")
                         if r["trial"] in ("first", "warm")]
                fresh = all_rows[name]["first"] + all_rows[name]["warm"]
                reconcile(prior, fresh)
                require(all(same_ranking(a, b) for a, b in zip(prior, fresh)),
                        "C2.2c baseline rank drift")
        calibration = calibrate(plan["corpora"]["nga"]["queries"], all_rows["nga"]["first"])
        points = {"raw": None, "tuned": calibration["cutoff"]}
        if method == "phash":
            points["production"] = PRIMARY
        corpora = {}
        for name, corpus in plan["corpora"].items():
            raw = all_rows[name]
            corpora[name] = {
                "first_queries": len(raw["first"]), "warm_queries": len(raw["warm"]),
                "first_query_ms": raw["first"][0]["local_ns"] / 1e6,
                "first_ms": latency(raw["first"]), "warm_ms": latency(raw["warm"]),
                "historical_ms": latency(raw.get("historical", [])),
                "cells": summarize_trial(corpus["queries"], raw["first"], corpus["index"], points, True),
            }
            if name == "nga":
                corpora[name]["historical_cells"] = summarize_trial(
                    historical, raw["historical"], corpus["index"], points, False)
        report[method] = {"calibration": calibration, "corpora": corpora}
    write_new(output / "summary.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "summarize"))
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--method", choices=(*METHODS, WAVELET))
    parser.add_argument("--protocol", choices=("c2-3", "c2-3b"), default="c2-3")
    parser.add_argument("--benchmark", type=Path)
    args = parser.parse_args()
    protocol = WAVELET_PROTOCOL if args.protocol == "c2-3b" else PROTOCOL
    if args.mode == "run":
        require(args.method and args.benchmark, "run needs --method and --benchmark")
        require(args.method in protocol.get("methods", METHODS), "method outside protocol")
        return run(args.stage, args.output, args.method, args.benchmark, protocol)
    summarize(args.stage, args.output, protocol)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
