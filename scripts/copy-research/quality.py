#!/usr/bin/env python3
"""Freeze, score and audit the C2.2c SHA-256/pHash development baseline."""
import argparse
import gzip
import json
import platform
import resource
import subprocess
from collections import Counter, defaultdict
from math import ceil, comb
from pathlib import Path
from time import perf_counter_ns

from fixtures import digest, fixture_bytes, historical, read_json, require, write_new

REVISION = "7a2b1fd560d4b230e8bb8c9e004a76da407cf12b"
ALGORITHM = "phash64-dct-oriented-v2"
CELLS = ("original", "full-png", "full-jpeg20", "tiny-png", "extreme")
POINTS = (0, 2, 5, 8, 12)
PRIMARY = 5
CAP, RAW_CAP = 50, 100
FROZEN_MANIFEST = "2c717b4af8e1c4b80bee4d502e4c7d0d13d21f4e85287531f5dc467c8ac2543f"


def encoded(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False).encode()


def frozen_rows(root):
    plan, sha = read_json(root / "copy.json")
    require(sha == FROZEN_MANIFEST, "historical manifest changed")
    run = read_json(root / "runs/phash/run.json")[0]
    require(run["manifest_sha256"] == sha and run["points"] == [-p for p in POINTS]
            and run["primary"] == -PRIMARY and run["max_rank"] == RAW_CAP,
            "historical baseline settings changed")
    with gzip.open(root / "runs/phash/queries.jsonl.gz", "rt") as stream:
        rows = [row for line in stream if (row := json.loads(line))["trial"] == "first-pass"]
    for cohort, specs in plan["cohorts"].items():
        require([(row["id"], row["sha256"]) for row in rows if row["cohort"] == cohort]
                == [(spec["id"], spec["sha256"]) for spec in specs],
                "historical rank rows do not reconcile with the manifest")
    return plan, rows


def checked_sources(root, specs, inputs):
    source_file, sha = read_json(root / "quality.json")
    require(source_file["version"] == 1 and source_file["algorithm"] == ALGORITHM
            and source_file["cutoff"] == PRIMARY and source_file["inputs"] == inputs,
            "unexpected quality fixture inputs or version")
    sources = {source["id"]: source for source in source_file["sources"]}
    require(list(sources) == list(specs) and len(sources) == len(source_file["sources"]),
            "missing, duplicate or reordered source")
    queries = []
    for id_, (cohort, stratum, work, expected, original_sha) in specs.items():
        rows = sources[id_]["rows"]
        require(tuple(row["kind"] for row in rows) == CELLS and rows[0]["sha256"] == original_sha,
                f"missing cell or changed source: {id_}")
        sizes = [(row["width"], row["height"]) for row in rows]
        require(sizes[0] == sizes[1] == sizes[2] and sizes[3] == sizes[4]
                and max(sizes[3]) == 32 and rows[0]["raster"] == rows[1]["raster"],
                f"quality cells do not pair: {id_}")
        for row in rows:
            require(len(fixture_bytes(root, row)) == row["bytes"], "fixture size changed")
            queries.append(dict(row, id=f"{id_}-{row['kind']}", work=work, stratum=stratum,
                                cohort=cohort, expected=expected, source_sha256=original_sha))
    return queries, sha


def label_collisions(queries):
    groups = defaultdict(set)
    for row in queries:
        groups[row["kind"], row["raster"]].add((row["work"], row["expected"]))
    for row in queries:
        equivalent = groups[row["kind"], row["raster"]]
        row["raster_source_count"] = len(equivalent)
        targets = [sha for _, sha in equivalent if sha is not None]
        row["raster_targets"] = sorted(targets) if len(equivalent) > 1 else []


def check_gallery(index, queries):
    indexed = {row["sha256"] for row in index}
    require(len(indexed) == len(index), "duplicate gallery bytes")
    for row in queries:
        positive = row["expected"] is not None
        require((row["source_sha256"] in indexed) == positive
                and (row["expected"] in indexed) == positive
                and (row["sha256"] in indexed) == (positive and row["kind"] == "original")
                and (not positive or row["expected"] == row["source_sha256"]),
                f"gallery leakage or wrong ground truth: {row['id']}")


def freeze(stage, output):
    nga, generated = stage / "nga", stage / "generated"
    old, _ = frozen_rows(stage / "archive/nga")
    regenerated = historical(nga)
    regenerated["index"].sort(key=lambda row: row["sha256"])
    require(regenerated == old, "regenerated historical manifest differs")
    plan, pilot_sha = read_json(nga / "external.json")
    specs = {}
    for item in plan["items"]:
        if item["role"] != "index":
            cohort, role = item["role"].split("-")
            sha = item["sha256"]
            specs[item["object"]] = (cohort, item["stratum"], item["work_group"],
                                     sha if role == "positive" else None, sha)
    paired, nga_sha = checked_sources(nga, specs, {"pilot_sha256": pilot_sha})
    coverage = Counter((row["cohort"], row["expected"] is not None) for row in paired)
    require(coverage == {("tuning", True): 500, ("tuning", False): 475,
                         ("validation", True): 500, ("validation", False): 480},
            "unexpected NGA coverage")
    for cohort, queries in old["cohorts"].items():
        archived = {row["id"]: row for row in queries}
        staged = [row for row in paired if row["cohort"] == cohort]
        for row in staged:
            if row["kind"] == "extreme" and row["expected"]:
                require(row["sha256"] == archived[row["id"]]["sha256"],
                        f"historical extreme bytes changed: {row['id']}")
            if row["kind"] == "original":
                suffix = "exact" if row["expected"] else "negative"
                key = row["id"].removesuffix("-original") + "-" + suffix
                require(row["sha256"] == archived[key]["sha256"], "original bytes changed")

    specs, gallery = {}, []
    for stratum, count in (("flat", 12), ("shared-template", 12), ("collision", 2)):
        for i in range(count):
            id_ = f"{stratum}-{i:02}"
            source = f"images/{id_}.png"
            sha = digest((generated / source).read_bytes())
            specs[id_] = ("stress", stratum, id_, sha if i < 6 else None, sha)
            if i < 6:
                gallery.append({"id": id_, "file": source, "sha256": sha, "stratum": stratum})
    controls, generated_sha = checked_sources(generated, specs, {"generated_seed": 271828})
    inputs = {"nga": (old["index"], paired), "generated": (gallery, controls)}
    corpora = {}
    for corpus, (index, queries) in inputs.items():
        check_gallery(index, queries)
        label_collisions(queries)
        corpora[corpus] = {"index": sorted(index, key=lambda row: row["sha256"]), "queries": queries}

    pair = [row for row in controls if row["stratum"] == "collision"]
    require(len({row["raster"] for row in pair if row["kind"] == "original"}) == 2 and
            all(len(row["raster_targets"]) == 2
                for row in pair if row["kind"] in ("tiny-png", "extreme")),
            "constructed ambiguity control failed")
    output.mkdir()
    write_new(output / "plan.json", {
        "version": 1, "purpose": "development-only", "baseline": REVISION, "algorithm": ALGORITHM,
        "points": POINTS, "primary": PRIMARY, "historical_manifest": FROZEN_MANIFEST,
        "pilot": pilot_sha, "quality_inputs": {"nga": nga_sha, "generated": generated_sha},
        "corpora": corpora,
    })
    for cohort in old["cohorts"]:
        write_new(nga / f"quality-{cohort}.json", {"plan_sha256": pilot_sha, "rows": [
            dict(row, kind="exact") if row["kind"] == "original" and row["expected"] else row
            for row in paired if row["cohort"] == cohort]})


def rank(query_sha, fingerprint, eligible, index):
    # Index tuples are in ascending digest order. Stable sorting preserves SQL's tie break.
    scores = [(i, 1 if query_sha == sha else -(fingerprint ^ candidate).bit_count())
              for i, (sha, candidate, admitted) in enumerate(index)
              if query_sha == sha or (eligible and admitted)]
    scores.sort(key=lambda row: -row[1])
    ties = sum(row[1] == scores[0][1] for row in scores) if scores else 0
    return scores[:RAW_CAP], len(scores), ties


def describe(helper, spec):
    helper.stdin.write(json.dumps({"file": spec["file"], "sha256": spec["sha256"]}) + "\n")
    helper.stdin.flush()
    line = helper.stdout.readline()
    require(line, "fingerprint helper exited without a result")
    record = json.loads(line)
    require("error" not in record, record.get("error", "fingerprint failed"))
    return record


def group(spec):
    return spec["cohort"], spec["stratum"], spec["kind"], spec["expected"] is not None


def warm_sample(queries):
    groups = defaultdict(list)
    for query in sorted(queries, key=lambda row: digest(f"271828:{row['id']}".encode())):
        groups[group(query)].append(query)
    return [query for rows in groups.values() for query in rows[:4]]


def observe(helper, spec, corpus, trial, index):
    row = {key: spec[key] for key in ("id", "sha256", "cohort")}
    row.update(corpus=corpus, trial=trial)
    start = perf_counter_ns()
    try:
        descriptor = describe(helper, spec)
        search = perf_counter_ns()
        ranks, eligible_count, top_ties = rank(spec["sha256"], descriptor["fingerprint"],
                                               descriptor["eligible"], index)
        end = perf_counter_ns()
        row.update(eligible=descriptor["eligible"], eligible_count=eligible_count,
                   top_ties=top_ties, ranks=ranks, extract_ns=descriptor["extract_ns"],
                   retrieve_ns=end - search, local_ns=end - start)
    except (OSError, ValueError) as error:
        row.update(error=str(error))
    return row


def write_rows(path, rows):
    with path.open("xb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
        for row in rows:
            stream.write(encoded(row) + b"\n")


def usage(scope):
    counters = resource.getrusage(scope)
    return {"cpu_seconds": counters.ru_utime + counters.ru_stime, "peak_rss_kib": counters.ru_maxrss}


def cgroup():
    root = Path("/sys/fs/cgroup")
    return {name: (root / name).read_text().strip() for name in (
        "cpu.max", "memory.max", "memory.current", "memory.peak", "cpu.stat", "memory.events")
            if (root / name).is_file()}


def score(stage, output, binary):
    plan, plan_sha = read_json(output / "plan.json")
    old, _ = frozen_rows(stage / "archive/nga")
    require(plan["baseline"] == REVISION and plan["points"] == list(POINTS), "protocol changed")
    before, start = cgroup(), perf_counter_ns()
    memory_current = Path("/sys/fs/cgroup/memory.current")
    samples = [int(before["memory.current"])] if "memory.current" in before else []
    runs, failed = {}, 0
    for name, corpus in plan["corpora"].items():
        root = stage / name
        with subprocess.Popen([str(binary.resolve()), "describe-copy-fixtures", str(root)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as helper:
            index_start = perf_counter_ns()
            index = []
            for spec in corpus["index"]:
                item = describe(helper, spec)
                index.append((spec["sha256"], item["fingerprint"], item["eligible"]))
            runs[name] = {"index_count": len(index), "perceptually_eligible": sum(row[2] for row in index),
                          "index_ns": perf_counter_ns() - index_start,
                          "phash_payload_bytes": 8 * len(index)}

            def rows():
                nonlocal failed
                queries = corpus["queries"]
                trials = [("first", queries), ("warm", warm_sample(queries))]
                if name == "nga":
                    trials.append(("historical", [dict(row, cohort=cohort)
                                                  for cohort, specs in old["cohorts"].items()
                                                  for row in specs]))
                for trial, sample in trials:
                    for number, spec in enumerate(sample):
                        row = observe(helper, spec, name, trial, index)
                        failed += "error" in row
                        if samples and number % 64 == 0:
                            samples.append(int(memory_current.read_text()))
                        yield row

            write_rows(output / f"{name}.jsonl.gz", rows())
            helper.stdin.close()
            require(helper.wait(timeout=30) == 0, "fingerprint helper failed")
    write_new(output / "run.json", {
        "plan_sha256": plan_sha, "benchmark_sha256": digest(binary.read_bytes()),
        "checkout_head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source_sha256": {name: digest(Path(name).read_bytes()) for name in (
            "scripts/copy-research/quality.py", "crates/server/examples/benchmark.rs",
            "crates/server/examples/benchmark/external.rs", "crates/server/examples/benchmark/quality.rs",
            "Cargo.lock")},
        "python": platform.python_version(), "platform": platform.platform(),
        "concurrency": 1, "cgroup_before": before, "cgroup_after": cgroup(),
        "cgroup_memory_sample_max_bytes": max(samples) if samples else None,
        "wall_seconds": (perf_counter_ns() - start) / 1e9, "corpora": runs,
        "process": usage(resource.RUSAGE_SELF), "reaped_children": usage(resource.RUSAGE_CHILDREN),
        "raw_sha256": {path.name: digest(path.read_bytes()) for path in output.glob("*.jsonl.gz")},
        "query_errors": failed,
    })
    return int(failed > 0)


def accepted(row, cutoff):
    return row["ranks"] if cutoff is None else [entry for entry in row["ranks"][:CAP]
                                                if entry[1] >= -cutoff]


def upper_bound(hits, total):
    """One-sided 95% exact binomial bound, conditional on independent trials."""
    if not total or hits == total:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(50):
        p = (lo + hi) / 2
        tail = sum(comb(total, i) * p**i * (1-p)**(total-i) for i in range(hits + 1))
        if tail > .05:
            lo = p
        else:
            hi = p
    return hi


def metrics(sample, cutoff):
    out = Counter(requested=len(sample))
    margins = Counter()
    candidates = Counter()
    for spec, row, target in sample:
        if "error" in row:
            out["errors"] += 1
            continue
        hits = accepted(row, cutoff)
        out["eligible"] += row["eligible"]
        out["guarded"] += not row["eligible"]
        out["empty_raw"] += not row["ranks"]
        out["below_cutoff"] += bool(row["ranks"]) and not hits
        out["accepted"] += bool(hits)
        out["multiple"] += len(hits) > 1
        out["top_tied"] += len(hits) > 1 and hits[0][1] == hits[1][1]
        ambiguous = spec.get("raster_source_count", 1) > 1
        out["known_raster_ambiguity"] += ambiguous
        out["known_raster_ambiguity_accepted"] += ambiguous and bool(hits)
        candidates[len(hits)] += 1
        if hits and len(hits) > 1 and hits[0][1] <= 0:
            margins[hits[0][1] - hits[1][1]] += 1
        if target is None:
            out["false_hits"] += bool(hits)
        else:
            out["wrong_first"] += bool(hits) and hits[0][0] != target
            for k in (1, 10, 100):
                out[f"recall_{k}"] += any(i == target for i, _ in hits[:k])
    wrong = out["wrong_first"] + out["false_hits"]
    return dict(out, candidates=dict(sorted(candidates.items())), margins=dict(sorted(margins.items())),
                conditional_first_error=(wrong / out["accepted"] if out["accepted"] else None))


def latency(rows):
    def percentiles(key):
        ordered = sorted(row[key] / 1e6 for row in rows if "error" not in row)
        if not ordered:
            return None
        return [ordered[ceil(q * len(ordered)) - 1] for q in (.5, .95)]
    return {key: percentiles(key) for key in ("extract_ns", "retrieve_ns", "local_ns")}


def reconcile(specs, rows):
    # Equality of ordered identities checks coverage, duplicates and digests together.
    require([(q["cohort"], q["id"], q["sha256"]) for q in specs]
            == [(r["cohort"], r["id"], r["sha256"]) for r in rows], "missing or changed result row")


def check_ranks(rows, index):
    for row in rows:
        if "error" in row:
            continue
        ranks = row["ranks"]
        indices = {i for i, _ in ranks}
        require(len(indices) == len(ranks) == min(RAW_CAP, row["eligible_count"])
                and row["eligible_count"] <= len(index)
                and all(0 <= i < len(index) and -64 <= score <= 1
                        and (score == 1) == (row["sha256"] == index[i]["sha256"])
                        for i, score in ranks)
                and ranks == sorted(ranks, key=lambda item: (-item[1], item[0])),
                f"invalid raw ranking: {row['id']}")


def sql_parity(path, specs, rows, index, plan_sha, query_sha):
    data = read_json(path)[0]
    require(data["assets"] == len(index) and data["algorithm"] == ALGORITHM
            and data["cutoff"] == PRIMARY and data["plan_sha256"] == plan_sha
            and data["queries_sha256"] == query_sha
            and data["index_sha256"] == digest("\n".join(item["sha256"] for item in index).encode()),
            "SQL replay used a different index or policy")
    sql = [dict(row, cohort=data["cohort"]) for row in data["rows"]]
    reconcile(specs, sql)
    for row, other in zip(rows, sql):
        require("error" not in row and "error" not in other and
                row["eligible"] == other["perceptual"], f"SQL query failed: {row['id']}")
        baseline = [(index[i]["sha256"], max(0, -score)) for i, score in accepted(row, PRIMARY)]
        require(baseline == [(hit["sha256"], hit["distance"]) for hit in other["matches"]],
                f"SQL rank mismatch: {row['id']}")
    times = sorted(row["ms"] for row in sql)
    return {"queries": len(sql), "p50_ms": times[ceil(.5 * len(times)) - 1],
            "p95_ms": times[ceil(.95 * len(times)) - 1]}


def summarize(stage, output, production):
    plan, sha = read_json(output / "plan.json")
    run = read_json(output / "run.json")[0]
    require(run["plan_sha256"] == sha, "run used a different plan")
    old, archived = frozen_rows(stage / "archive/nga")
    report = {}
    for name, corpus in plan["corpora"].items():
        path = output / f"{name}.jsonl.gz"
        require(digest(path.read_bytes()) == run["raw_sha256"][path.name], "raw rank digest changed")
        with gzip.open(path, "rt") as stream:
            trials = defaultdict(list)
            for line in stream:
                row = json.loads(line)
                require(row["corpus"] == name and row["trial"] in ("first", "warm", "historical"),
                        "unexpected result row")
                trials[row["trial"]].append(row)
        queries, index = corpus["queries"], corpus["index"]
        reconcile(queries, trials["first"])
        reconcile(warm_sample(queries), trials["warm"])
        for sample in trials.values():
            check_ranks(sample, index)
        first = {(row["cohort"], row["id"]): row for row in trials["first"]}
        for row in trials["warm"]:
            previous = first[row["cohort"], row["id"]]
            require("error" in row or "error" in previous or row["ranks"] == previous["ranks"],
                    f"repeated rank changed: {row['id']}")
        targets = {row["sha256"]: i for i, row in enumerate(index)}
        grouped = defaultdict(list)
        for spec, row in zip(queries, trials["first"]):
            grouped[group(spec)].append((spec, row, targets.get(spec["expected"])))
        groups = []
        for (cohort, stratum, cell, positive), sample in grouped.items():
            points = {str(p): metrics(sample, p) for p in (None, *POINTS)}
            entry = {"cohort": cohort, "stratum": stratum, "cell": cell, "positive": positive,
                     "points": points, "first_pass_ms": latency([row for _, row, _ in sample])}
            if name == "nga" and not positive:
                for point in points.values():
                    if not point.get("errors"):
                        point["conditional_upper_95"] = upper_bound(point["false_hits"], point["requested"])
            if cell != "full-png" and not points[str(PRIMARY)].get("errors"):
                reference = grouped[cohort, stratum, "full-png", positive]
                if not any("error" in row for _, row, _ in reference):
                    def success(row, target):
                        hits = accepted(row, PRIMARY)
                        return any(i == target for i, _ in hits[:10]) if positive else bool(hits)
                    reference_outcomes = {spec["work"]: success(row, target)
                                          for spec, row, target in reference}
                    pairs = [(reference_outcomes[spec["work"]], success(row, target))
                             for spec, row, target in sample]
                    entry["paired_vs_full_png"] = {"off_to_on": pairs.count((False, True)),
                                                   "on_to_off": pairs.count((True, False))}
            groups.append(entry)
        first_query = trials["first"][0].get("local_ns")
        result = {"groups": groups, "first_pass_ms": latency(trials["first"]),
                  "warm_ms": latency(trials["warm"]), "first_queries": len(trials["first"]),
                  "warm_queries": len(trials["warm"]),
                  "first_query_ms": first_query / 1e6 if first_query is not None else None,
                  "paired_encoded_bytes": sum(row["bytes"] for row in queries if row["kind"] != "original")}
        if name == "nga":
            specs = [dict(row, cohort=cohort) for cohort, rows in old["cohorts"].items() for row in rows]
            reconcile(specs, trials["historical"])
            require(len(archived) == len(trials["historical"]) and all(
                row.get("ranks") == prior["ranks"] and row.get("eligible") == prior["descriptor"]["eligible"]
                for row, prior in zip(trials["historical"], archived)), "historical eligibility or rank mismatch")
            result["historical_rank_parity"] = len(archived)
            if production:
                result["sql_parity"] = {}
                for cohort in old["cohorts"]:
                    result["sql_parity"][cohort] = sql_parity(
                        production / cohort / "quality-search.json",
                        [row for row in queries if row["cohort"] == cohort],
                        [row for row in trials["first"] if row["cohort"] == cohort], index,
                        plan["pilot"], digest((stage / "nga" / f"quality-{cohort}.json").read_bytes()))
        report[name] = result
    write_new(output / "summary.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "score", "summarize"))
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("--production", type=Path)
    args = parser.parse_args()
    if args.mode == "freeze":
        freeze(args.stage, args.output)
    elif args.mode == "score":
        require(args.benchmark is not None, "score requires --benchmark")
        return score(args.stage, args.output, args.benchmark)
    else:
        summarize(args.stage, args.output, args.production)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
