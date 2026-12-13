"""Validate external query identities and derive quality and latency from raw rows."""
import math
import re
from collections import Counter

from external_dataset import (
    EXPLORATORY, MANDATORY, digest, http_sample, index_items, is_digest, query_items,
    query_specs, read_json, require, strata, validate_plan,
)

ALGORITHM = "phash64-dct-oriented-v2"
CUTOFF = 5
TRANSFORMS = (*MANDATORY, *EXPLORATORY)


def load_queries(root, plan, plan_sha, cohort):
    report, sha = read_json(root / f"queries-{cohort}.json")
    require(report["plan_sha256"] == plan_sha, f"{cohort} query manifest has wrong plan digest")
    specs = query_specs(plan, cohort)
    indexed = {item["sha256"] for item in index_items(plan)}
    rows = report["rows"]
    require(isinstance(rows, list) and len(rows) == len(specs) and rows,
            f"{cohort} query manifest does not cover the frozen groups")
    seen = set()
    for row in rows:
        id_ = row["id"]
        require(id_ in specs and id_ not in seen, f"unexpected or duplicate query {id_}")
        seen.add(id_)
        item, kind = specs[id_]
        original = kind in {"exact", "negative"}
        jpeg = kind in {"jpeg", "resize-jpeg", "extreme"}
        file = (f"images/{item['image']}.jpg" if original
                else f"queries-{cohort}/{id_}.{'jpg' if jpeg else 'png'}")
        require(row["kind"] == kind and row["file"] == file
                and row["expected"] == (None if kind == "negative" else item["sha256"])
                and is_digest(row["sha256"]), f"invalid query specification for {id_}")
        if original:
            require(row["sha256"] == item["sha256"], f"original digest changed for {id_}")
        else:
            require(row["sha256"] not in indexed, f"transformed query {id_} has indexed bytes")
    return rows, sha, specs


def load_rows(report, queries, context, indexed, search):
    for key, value in context.items():
        require(type(report[key]) is type(value) and report[key] == value, f"wrong report {key}")
    rows = report["rows"]
    require(isinstance(rows, list) and len(rows) == len(queries), "incomplete raw query rows")
    output, failed = {}, []
    for row, query in zip(rows, queries):
        id_ = query["id"]
        require(row["id"] == id_ and row["sha256"] == query["sha256"], f"raw query mismatch for {id_}")
        if "error" in row:
            require(isinstance(row["error"], str) and row["error"].strip(), f"invalid error for {id_}")
            failed.append(id_)
            continue
        ms = row["ms"]
        require(type(ms) in (int, float) and 0 < ms and math.isfinite(ms),
                f"invalid latency for {id_}")
        matches = row["matches"]
        require(isinstance(matches, list) and len(matches) <= 50, f"invalid matches for {id_}")
        ranking = []
        for hit in matches:
            sha, distance = hit["sha256"], hit["distance"]
            require(sha in indexed and type(distance) is int and 0 <= distance <= CUTOFF
                    and (sha != query["sha256"] or distance == 0), f"invalid match for {id_}")
            ranking.append((sha != query["sha256"], distance, sha))
        require(ranking == sorted(ranking) and len({rank[2] for rank in ranking}) == len(ranking),
                f"invalid ranking for {id_}")
        if search:
            target, eligible = row["target_distance"], row["target_eligible"]
            require(type(row["perceptual"]) is bool
                    and (target is None and eligible is None if query["kind"] == "negative"
                         else type(target) is int and 0 <= target <= 64 and type(eligible) is bool),
                    f"invalid pHash evidence for {id_}")
            for _, distance, sha in ranking:
                if sha == query["expected"]:
                    require(distance == target, f"target distance mismatch for {id_}")
                if sha != query["sha256"]:
                    require(row["perceptual"], f"perceptual skip returned non-exact hit for {id_}")
        output[id_] = row
    return output, failed


def percentile(values, fraction):
    return sorted(values)[math.ceil(len(values) * fraction) - 1] if values else None


def wilson(hits, n):
    if not n:
        return None
    z = 1.959963984540054
    p = hits / n
    scale = 1 + z * z / n
    center = (p + z * z / (2 * n)) / scale
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / scale
    return [max(0, center - half), min(1, center + half)]


def binomial_upper(hits, n):
    """One-sided exact 95% bound, conditional on independent Bernoulli trials."""
    if not n:
        return None
    if hits == n:
        return 1.0
    if not hits:
        return -math.expm1(math.log(0.05) / n)
    log_choose = [math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
                  for k in range(hits + 1)]
    lo, hi = hits / n, 1.0
    for _ in range(50):
        p = (lo + hi) / 2
        log_p, log_q = math.log(p), math.log1p(-p)
        cdf = math.fsum(math.exp(c + k * log_p + (n - k) * log_q)
                        for k, c in enumerate(log_choose))
        if cdf > 0.05:
            lo = p
        else:
            hi = p
    return hi


def quality(queries, rows, kind):
    missing = [query["id"] for query in queries if query["id"] not in rows]
    ranks, negative_hits = {}, []
    reasons = Counter()
    for query in queries:
        id_ = query["id"]
        if id_ not in rows:
            continue
        row = rows[id_]
        if kind == "negative":
            if row["matches"]:
                negative_hits.append(id_)
            continue
        found = [hit["sha256"] for hit in row["matches"]]
        target = query["expected"]
        ranks[id_] = found.index(target) + 1 if target in found else None
        if ranks[id_] is None and "perceptual" in row:
            if not row["perceptual"]:
                reasons["query-exact-only"] += 1
            elif not row["target_eligible"]:
                reasons["target-exact-only"] += 1
            elif row["target_distance"] > CUTOFF:
                reasons["beyond-cutoff"] += 1
            else:
                reasons["eligible-target-absent"] += 1
    n = len(queries)
    result = {"queries": n, "failed": missing}
    if kind == "negative":
        count = len(negative_hits)
        result.update(false_matches=count, false_match_ids=negative_hits,
                      observed_fraction=count / n if n and not missing else None,
                      upper_95_if_independent=binomial_upper(count, n) if not missing else None)
    else:
        for name, cutoff in (("recall_at_1", 1), ("recall_at_10", 10)):
            hits = sum(rank is not None and rank <= cutoff for rank in ranks.values())
            result[name] = {"hits": hits, "fraction": hits / n if n and not missing else None,
                            "wilson_95_if_independent": wilson(hits, n) if not missing else None}
        result.update(missed_at_10=[id_ for id_, rank in ranks.items() if rank is None or rank > 10],
                      absent_target_reasons=dict(reasons))
    return result


def summarize(queries, rows, specs):
    result = {}
    for kind in TRANSFORMS:
        sample = [query for query in queries if query["kind"] == kind]
        if not sample:
            continue
        groups = {}
        for query in sample:
            groups.setdefault(specs[query["id"]][0]["stratum"], []).append(query)
        result[kind] = {**quality(sample, rows, kind), "strata": {
            name: quality(group, rows, kind) for name, group in sorted(groups.items())
        }}
    return result


def verify_external(results, root, cohort, revision, assets):
    plan, plan_sha = read_json(root / "external.json")
    validate_plan(plan)
    tuning, tune_sha, tune_specs = load_queries(root, plan, plan_sha, "tuning")
    validation, val_sha, val_specs = load_queries(root, plan, plan_sha, "validation")
    require(not ({row["sha256"] for row in tuning} & {row["sha256"] for row in validation}),
            "identical query bytes across tuning and validation")
    queries, query_sha, specs = ((tuning, tune_sha, tune_specs) if cohort == "tuning"
                                 else (validation, val_sha, val_specs))
    indexed = {item["sha256"] for item in index_items(plan)}
    require(len(indexed) == assets, "expected count differs from frozen index")
    require(re.fullmatch(r"[0-9a-f]{40}", revision), "revision must be a full Git SHA")
    context = {"plan_sha256": plan_sha, "queries_sha256": query_sha, "revision": revision,
               "cohort": cohort}
    search, _ = read_json(results / "search.json")
    search_rows, search_failed = load_rows(search, queries, {
        **context, "assets": assets, "index_sha256": digest("\n".join(sorted(indexed)).encode()),
        "algorithm": ALGORITHM, "cutoff": CUTOFF,
    }, indexed, search=True)
    sampled = http_sample(queries, plan["seed"])
    http, _ = read_json(results / "http.json")
    http_rows, http_failed = load_rows(http, sampled, context, indexed, search=False)
    errors = []
    if search_failed or http_failed:
        errors.append("one or more requested queries failed")
    differing = [id_ for id_, row in http_rows.items() if id_ in search_rows
                 and row["matches"] != search_rows[id_]["matches"]]
    if differing:
        errors.append("HTTP and SQL search disagree")
    metrics = summarize(queries, search_rows, specs)
    if set(MANDATORY) - metrics.keys():
        errors.append("missing mandatory query class")
    else:
        exact = metrics["exact"]
        if exact["recall_at_1"]["hits"] != exact["queries"]:
            errors.append("exact Recall@1 below 100%")
        for kind in MANDATORY[1:-1]:
            near = metrics[kind]
            if 10 * near["recall_at_10"]["hits"] < 9 * near["queries"]:
                errors.append(f"{kind} Recall@10 below 90%")
        negative = metrics["negative"]
        if 100 * negative["false_matches"] > negative["queries"]:
            errors.append("observed negative false-match fraction above 1%")

    latency = {}
    for key, rows, failed, limit in [("search", search_rows, search_failed, 250),
                                     ("full_query", http_rows, http_failed, 3000)]:
        values = [row["ms"] for row in rows.values()] if not failed else []
        latency[key] = {"p50_ms": percentile(values, .50), "p95_ms": percentile(values, .95)}
        p95 = latency[key]["p95_ms"]
        if p95 is None or p95 > limit:
            errors.append(f"{key} p95 unavailable or above {limit} ms")

    blocked = []
    if plan["mode"] != "approved" or cohort != "validation":
        blocked.append("requires an approved, previously untouched validation cohort")
    if assets != 10000:
        blocked.append("requires 10000 distinct indexed assets")
    positives = sum(row["kind"] == "exact" for row in queries)
    negatives = sum(row["kind"] == "negative" for row in queries)
    if positives < 100:
        blocked.append("requires at least 100 distinct positive groups per transform")
    if negatives < 300:
        blocked.append("requires at least 300 independent negative work groups")
    status = "FAIL" if errors else "BLOCKED" if blocked else "PASS"
    return {**context, "passed": status == "PASS", "status": status,
            "mode": plan["mode"], "seed": plan["seed"], "catalog_commit": plan["catalog_commit"],
            "sampling": plan["sampling"],
            "assets": assets, "index_sha256": search["index_sha256"],
            "tuning_queries_sha256": tune_sha, "validation_queries_sha256": val_sha,
            "algorithm": ALGORITHM, "cutoff": CUTOFF,
            "errors": errors, "blocked": blocked, "index_strata": strata(index_items(plan)),
            "cohort_strata": strata(query_items(plan, cohort)),
            "negative_target": 1000, "negative_groups": negatives,
            "metrics": metrics, "http_metrics": summarize(sampled, http_rows, specs),
            "latency": latency, "search_failed": search_failed, "http_failed": http_failed,
            "http_sql_disagreements": differing,
            "uncertainty": ("Intervals assume independent binomial trials within each sample. "
                            "Treat them as conditional references unless the design justifies that assumption.")}
