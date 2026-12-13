#!/usr/bin/env python3
"""Measure sequential authenticated HTTP investigations for benchmark queries."""
import argparse
import json
import math
import os
from pathlib import Path
import ssl
import statistics
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request

from external_dataset import digest, http_sample, read_json, require, validate_plan
from external_results import load_queries


def session():
    origin = os.environ.get("DOKSLIFERNIA_ORIGIN", "http://127.0.0.1:3000")
    password = os.environ["DOKSLIFERNIA_BENCH_PASSWORD"]
    username = os.environ.get("DOKSLIFERNIA_BENCH_USER", "benchmark")
    tls = HTTPSHandler(context=ssl.create_default_context(cafile=os.environ.get("DOKSLIFERNIA_BENCH_CA")))
    client = build_opener(ProxyHandler({}), tls)
    anonymous = Request(origin + "/api/investigate", data=b"", method="POST")
    try:
        client.open(anonymous, timeout=15)
    except HTTPError as error:
        assert error.code == 401, error.code
    else:
        raise RuntimeError("investigation accepted without a session")
    # urllib follows the login redirect. Keep the original cookie and then
    # read CSRF from the authenticated form for the API.
    class CaptureRedirect(HTTPRedirectHandler):
        def redirect_request(self, request, response, code, reason, headers, target):
            assert target.startswith(origin + "/"), "unexpected redirect target"
            cookie = headers["Set-Cookie"]
            assert all(flag in cookie for flag in ["Secure", "HttpOnly", "SameSite=Strict"])
            self.cookie = cookie.split(";", 1)[0]
            redirect = super().redirect_request(request, response, code, reason, headers, target)
            redirect.add_header("Cookie", self.cookie)
            return redirect

    capture = CaptureRedirect()
    client = build_opener(ProxyHandler({}), capture, tls)
    login = Request(origin + "/login", data=urlencode({
        "username": username, "password": password,
    }).encode(), headers={"Origin": origin})
    with client.open(login, timeout=15) as response:
        document = response.read().decode()
    csrf = document.split('name="csrf" value="')[1].split('"')[0]
    headers = {
        "Origin": origin, "Cookie": capture.cookie, "X-CSRF-Token": csrf,
        "Content-Type": "multipart/form-data; boundary=dokslifernia-bench-boundary",
    }
    return origin, client, headers, csrf


BOUNDARY = b"--dokslifernia-bench-boundary"


def image_body(data):
    return (BOUNDARY + b'\r\nContent-Disposition: form-data; name="image"; filename="image"\r\n\r\n'
            + data + b"\r\n" + BOUNDARY + b"--\r\n")


def investigate(origin, client, headers, body):
    request = Request(origin + "/api/investigate", data=body, headers=headers)
    start = time.perf_counter()
    with client.open(request, timeout=15) as response:
        require(response.headers["Cache-Control"] == "no-store", "missing no-store policy")
        data = json.load(response)
    require(data["factual_authenticity"] == "undetermined", "unexpected authenticity claim")
    return data, 1000 * (time.perf_counter() - start)


def synthetic(root):
    origin, client, headers, csrf = session()
    manifest = json.loads((root / "queries.json").read_text())
    queries = [entry for kind in ("exact", "near", "negative")
               for entry in [item for item in manifest if item["kind"] == kind][::6][:7]]
    timings = []
    near_queries = near_hits = negative_queries = negative_hits = 0
    for item in queries:
        filename = root / item["file"]
        body = image_body(filename.read_bytes())
        data, elapsed = investigate(origin, client, headers, body)
        timings.append(elapsed)
        if item["kind"] == "exact":
            assert data["matches"][0]["sha256"] == item["expected"]
        elif item["kind"] == "near":
            near_queries += 1
            near_hits += any(match["sha256"] == item["expected"]
                             and 0 <= match["distance"] <= 5
                             and match["sha256"] != data["evidence"]["sha256"]
                             for match in data["matches"][:10])
        else:
            negative_queries += 1
            negative_hits += bool(data["matches"])
    page_body = (BOUNDARY + b'\r\nContent-Disposition: form-data; name="csrf"\r\n\r\n'
                 + csrf.encode() + b"\r\n" + body)
    report = Request(origin + "/investigate", data=page_body,
                     headers={**headers, "HX-Request": "true"})
    with client.open(report, timeout=15) as response:
        assert b"<h2>Image report</h2>" in response.read()
        assert response.headers["Cache-Control"] == "no-store"
    timings.sort()
    print(json.dumps({
        "queries": len(timings),
        "near_queries": near_queries,
        "near_recall_at_10": near_hits,
        "negative_queries": negative_queries,
        "negative_false_matches": negative_hits,
        "full_query_p50_ms": statistics.median(timings),
        "full_query_p95_ms": timings[math.ceil(.95 * len(timings)) - 1],
        "authenticated_html_smoke": True,
    }, indent=2))


def external(root, cohort):
    plan, plan_sha = read_json(root / "external.json")
    validate_plan(plan)
    queries, queries_sha, _ = load_queries(root, plan, plan_sha, cohort)
    origin, client, headers, _ = session()
    rows = []
    for item in http_sample(queries, plan["seed"]):
        row = {"id": item["id"], "sha256": item["sha256"]}
        try:
            query_bytes = (root / item["file"]).read_bytes()
            require(digest(query_bytes) == item["sha256"], "query digest changed")
            data, elapsed = investigate(origin, client, headers, image_body(query_bytes))
            require(data["evidence"]["sha256"] == item["sha256"], "response digest changed")
            row.update(ms=elapsed, matches=[{"sha256": hit["sha256"], "distance": hit["distance"]}
                                           for hit in data["matches"]])
        except HTTPError as error:
            row["error"] = f"HTTP {error.code}"
        except (OSError, ValueError, KeyError, TypeError):
            row["error"] = "request, input or response validation failed"
        rows.append(row)
    print(json.dumps({
        "revision": os.environ["DOKSLIFERNIA_BENCH_REVISION"],
        "plan_sha256": plan_sha, "queries_sha256": queries_sha, "cohort": cohort, "rows": rows,
    }))
    return int(any("error" in row for row in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--external", choices=("tuning", "validation"))
    args = parser.parse_args()
    return external(args.root, args.external) if args.external else synthetic(args.root)


if __name__ == "__main__":
    sys.exit(main())
