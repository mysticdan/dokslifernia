#!/usr/bin/env python3
"""Measure sequential HTTP investigations using the generated fixture set."""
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


def main():
    root = Path(sys.argv[1])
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
    boundary = b"--dokslifernia-bench-boundary"
    manifest = json.loads((root / "queries.json").read_text())
    queries = [entry for kind in ("exact", "near", "negative")
               for entry in [item for item in manifest if item["kind"] == kind][::6][:7]]
    timings = []
    near_queries = near_hits = negative_queries = negative_hits = 0
    for item in queries:
        filename = root / item["file"]
        body = (boundary + b'\r\nContent-Disposition: form-data; name="image"; filename="image"\r\n\r\n'
                + filename.read_bytes() + b"\r\n" + boundary + b"--\r\n")
        request = Request(origin + "/api/investigate", data=body, headers=headers)
        start = time.perf_counter()
        with client.open(request, timeout=15) as response:
            assert response.headers["Cache-Control"] == "no-store"
            data = json.load(response)
        timings.append(1000 * (time.perf_counter() - start))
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
        assert data["factual_authenticity"] == "undetermined"
    page_body = (boundary + b'\r\nContent-Disposition: form-data; name="csrf"\r\n\r\n'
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


if __name__ == "__main__":
    main()
