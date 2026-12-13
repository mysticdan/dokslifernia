#!/usr/bin/env python3
"""Enforce synthetic or external deployment benchmark acceptance criteria."""
import argparse
import json
import math
from pathlib import Path

from external_results import verify_external


def verify(search, http, assets):
    errors = []
    for report, key, expected in [
        (search, "assets", assets),
        (search, "queries", 300),
        (search, "exact_queries", 100),
        (search, "near_queries", 100),
        (search, "negative_queries", 100),
        (http, "queries", 21),
        (http, "near_queries", 7),
        (http, "near_recall_at_10", 7),
        (http, "negative_queries", 7),
        (http, "negative_false_matches", 0),
    ]:
        if type(report.get(key)) is not int or report[key] != expected:
            errors.append(f"{key} must equal {expected}")

    for key, low, high in [
        ("exact_recall_at_1", 100, 100),
        ("near_recall_at_10", 90, 100),
        ("negative_false_matches", 0, 1),
    ]:
        value = search.get(key)
        if type(value) is not int or not low <= value <= high:
            errors.append(f"{key} must be an integer in [{low}, {high}]")
    hits = search.get("negative_hits")
    if not isinstance(hits, list) or len(hits) != search.get("negative_false_matches"):
        errors.append("negative_hits must agree with negative_false_matches")

    for report, key, limit in [
        (search, "search_p95_ms", 250),
        (http, "full_query_p95_ms", 3000),
    ]:
        value = report.get(key)
        if type(value) not in (int, float) or not 0 < value <= limit or not math.isfinite(value):
            errors.append(f"{key} must be greater than zero and at most {limit}")
    if http.get("authenticated_html_smoke") is not True:
        errors.append("authenticated HTML investigation must pass")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("assets", type=int)
    parser.add_argument("--external", type=Path, metavar="CORPUS")
    parser.add_argument("--cohort", choices=("tuning", "validation"))
    parser.add_argument("--revision", help="full Git SHA of the benchmark build")
    args = parser.parse_args()
    if bool(args.external) != bool(args.cohort and args.revision) or (
        not args.external and (args.cohort or args.revision)
    ):
        parser.error("--external, --cohort and --revision must be used together")
    if not 100 <= args.assets <= 10000:
        parser.error("assets must be in 100..10000")
    if args.external:
        try:
            summary = verify_external(args.results, args.external, args.cohort,
                                      args.revision, args.assets)
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
            summary = {"passed": False, "status": "FAIL", "errors": [str(error)]}
    else:
        try:
            search = json.loads((args.results / "search.json").read_text())
            http = json.loads((args.results / "http.json").read_text())
            if not isinstance(search, dict) or not isinstance(http, dict):
                raise ValueError("benchmark results must be JSON objects")
            errors = verify(search, http, args.assets)
        except (OSError, ValueError) as error:
            errors = [str(error)]
        summary = {"passed": not errors, "errors": errors}
    encoded = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    (args.results / "acceptance.json").write_text(encoded)
    print(encoded, end="")
    return int(not summary["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
