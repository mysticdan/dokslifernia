#!/usr/bin/env python3
"""Build a pending candidate manifest and a private human-review packet."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict, deque
from html import escape, unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

SCHEMA = "dokslifernia/candidate-review-v1"
MAX_METADATA_BYTES = 2_000_000
SOURCES = {
    "commons": "https://commons.wikimedia.org/wiki/Commons:REUSE",
    "smithsonian": "https://www.si.edu/openaccess/faq",
    "usda": "https://www.ars.usda.gov/oc/images/copyright/",
    "usgs": "https://www.usgs.gov/information-policies-and-instructions/acknowledging-or-crediting-usgs",
}
USDA = re.compile(
    r'<a href="(/oc/images/photos/[^"]+)"[^>]*>\s*<img\s+src="([^"]+)"\s+alt="([^"]+)"([^>]*?)>',
    re.IGNORECASE,
)
USGS = re.compile(
    r'<a href="(/media/images/[^"#?]+)" aria-label="([^"]+)">\s*'
    r'<div[^>]*>\s*<div[^>]*>\s*<img[^>]+src="([^"]+)"([^>]*?)>',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def clean(text):
    return " ".join(unescape(text).split())


def dimensions(width, height):
    return [int(width), int(height)] if width and height else None


def row(record, title, page, rendition, media_url, size, revision, rights, rights_url,
        rendition_kind):
    return {
        "record_id": record, "title": clean(title), "source_page": page,
        "catalog_rendition": {"id": rendition, "url": media_url, "dimensions": size,
                              "kind": rendition_kind, "revision": revision},
        "rights_hint": rights, "rights_url": rights_url,
    }


def records(source, data):
    if source == "commons":
        for page in json.loads(data)["query"]["pages"]:
            media, = page["imageinfo"]
            meta = media["extmetadata"]
            record = str(page["pageid"])
            license_name = meta.get("LicenseShortName", {}).get("value")
            rights = urlsplit(meta.get("LicenseUrl", {}).get("value", ""))
            cc0 = (license_name == "CC0" and rights.netloc == "creativecommons.org"
                   and rights.scheme in ("http", "https")
                   and rights.path in ("/publicdomain/zero/1.0/", "/publicdomain/zero/1.0/deed.en"))
            available = cc0 and media["mime"] in ("image/jpeg", "image/png")
            candidate = row(
                record, page["title"].removeprefix("File:"), media["descriptionurl"],
                f"{record}@{media['timestamp']}", media["url"].split("?", 1)[0],
                dimensions(media["width"], media["height"]), media["timestamp"],
                "CC0 file metadata" if available else None,
                "https://creativecommons.org/publicdomain/zero/1.0/" if cc0 else SOURCES[source],
                "file-version",
            )
            candidate["catalog_rendition"]["bytes"] = media["size"]
            yield record, candidate
    elif source == "smithsonian":
        for item in json.loads(data)["response"]["rows"]:
            record = item["id"]
            desc = item["content"]["descriptiveNonRepeating"]
            media = next((m for m in desc.get("online_media", {}).get("media", [])
                          if m["type"] == "Images" and m["usage"]["access"] == "CC0"), None)
            if media is None:
                yield record, None
                continue
            source_page = desc.get("record_link") or desc["guid"].replace("http:", "https:", 1)
            yield record, row(
                record, item["title"], source_page, media["id"], media["content"],
                dimensions(media.get("width"), media.get("height")), item["lastTimeUpdated"],
                "CC0 exact catalog media entry", SOURCES[source], "catalog-image",
            )
    else:
        parse = USDA if source == "usda" else USGS
        base = "https://www.ars.usda.gov" if source == "usda" else "https://www.usgs.gov"
        rights = "ARS gallery public-domain policy, check exceptions" if source == "usda" else (
            "USGS gallery public-domain policy, verify authorship and exceptions")
        for path, first, second, attrs in parse.findall(data.decode("utf-8")):
            media, title = (first, second) if source == "usda" else (second, first)
            record = path.rstrip("/").rsplit("/", 1)[-1]
            width = re.search(r'\bwidth="(\d+)"', attrs)
            height = re.search(r'\bheight="(\d+)"', attrs)
            media_url = urljoin(base, unescape(media))
            yield record, row(
                record, title, urljoin(base, path), urlsplit(media_url).path.rsplit("/", 1)[-1],
                media_url, dimensions(width[1], height[1]) if width and height else None,
                None, rights, SOURCES[source], "gallery-thumbnail",
            )


def build(config_path, snapshots):
    config = json.loads(config_path.read_bytes())
    discovered, selected, duplicates, ledger = set(), {}, 0, []
    for batch in config["batches"]:
        key, source = batch["key"], batch["source"]
        require(source in SOURCES and re.fullmatch(r"[a-z0-9-]+", key), "invalid source batch")
        with (snapshots / f"{key}.snapshot").open("rb") as stream:
            data = stream.read(MAX_METADATA_BYTES + 1)
        require(len(data) <= MAX_METADATA_BYTES and digest(data) == batch["sha256"],
                f"changed snapshot: {key}")
        available = dict(records(source, data))
        wanted = set(batch["selected_ids"])
        require(len(wanted) == len(batch["selected_ids"]) and wanted <= available.keys(),
                f"selection does not match the frozen metadata: {key}")
        ledger.append({**{k: batch[k] for k in ("key", "source", "url", "sha256", "captured_utc",
                                               "stratum", "media_type")},
                       "bytes": len(data), "discovered": len(available), "selected": len(wanted)})
        for record, candidate in available.items():
            candidate_id = f"{source}:{record}"
            discovered.add(candidate_id)
            if record not in wanted:
                continue
            require(candidate and candidate["rights_hint"], f"missing rights hint: {candidate_id}")
            if candidate_id in selected:
                duplicates += 1
                continue
            selected[candidate_id] = dict(
                candidate, candidate_id=candidate_id, source=source, snapshot=key,
                stratum=batch["stratum"], media_type=batch["media_type"],
                decision="pending", review_reference=None, work_group=None, copy_relation=None,
                role=None, selected_rendition=None,
            )
    return {
        "schema": SCHEMA, "seed": config["seed"], "snapshots": ledger,
        "discovered_unique_by_source": dict(sorted(Counter(id_.split(":", 1)[0]
                                                            for id_ in discovered).items())),
        "selected_duplicate_occurrences": duplicates,
        "candidates": sorted(selected.values(), key=lambda c: c["candidate_id"]),
    }


def ranked_batch(manifest, limit):
    require(manifest.get("schema") == SCHEMA and "entries" not in manifest, "expected candidate manifest")
    require(1 <= limit <= 100, "review batches support 1 to 100 candidates")
    groups, ids = defaultdict(deque), set()
    seed = manifest["seed"]
    for candidate in sorted(manifest["candidates"],
                            key=lambda c: digest(f'{seed}:{c["candidate_id"]}'.encode())):
        key = candidate["candidate_id"]
        require(key not in ids, f"duplicate candidate: {key}")
        ids.add(key)
        require(candidate["decision"] == "pending" and all(
            candidate[k] is None for k in ("review_reference", "work_group", "copy_relation",
                                          "role", "selected_rendition")),
            f"expected an unreviewed candidate: {key}")
        groups[candidate["source"]].append(candidate)
    # Alternate sources and alternate their strata before drawing a second
    # candidate from a stratum. Each source is independent of file order.
    stratified = {}
    for source, candidates in sorted(groups.items()):
        strata = defaultdict(deque)
        for candidate in candidates:
            strata[candidate["stratum"]].append(candidate)
        stratified[source] = deque(strata[key] for key in sorted(strata))
    batch = []
    while stratified and len(batch) < limit:
        for source in list(stratified):
            strata = stratified[source]
            queue = strata.popleft()
            batch.append(queue.popleft())
            if queue:
                strata.append(queue)
            if not strata:
                del stratified[source]
            if len(batch) == limit:
                break
    return batch


def link(url, label):
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.hostname and parts.username is None
            and parts.password is None, "expected a public HTTPS metadata link")
    return f'<a href="{escape(url, quote=True)}" rel="noreferrer noopener">{escape(label)}</a>'


def review(manifest_path, output, limit):
    raw = manifest_path.read_bytes()
    batch = ranked_batch(json.loads(raw), limit)
    table = []
    for i, candidate in enumerate(batch, 1):
        title = link(candidate["source_page"], candidate["title"])
        rights = link(candidate["rights_url"], candidate["rights_hint"])
        cells = [str(i), escape(candidate["candidate_id"]), escape(candidate["stratum"]), title, rights]
        table.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")
    output.mkdir()
    (output / "review.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'">'
        '<title>Candidate review</title><h1>Candidate review</h1>'
        '<p>Check the individual rights and source first. Inspect the exact eligible rendition locally. '
        'Record the evidence and decision in the accompanying CSV.</p>'
        '<table><caption>Pending metadata candidates</caption><thead><tr>'
        '<th scope="col">Order</th><th scope="col">Candidate</th><th scope="col">Stratum</th>'
        '<th scope="col">Item page</th><th scope="col">Rights evidence lead</th></tr></thead><tbody>'
        + "\n".join(table) + "</tbody></table></html>\n", encoding="utf-8")
    fields = (
        "candidate_id", "manifest_sha256", "decision", "review_reference", "reviewed_utc",
        "item_rights_evidence", "confirmed_license", "rights_reviewed", "non_person_approved",
        "original_sha256", "selected_rendition_id", "selected_filename", "selected_sha256",
        "width", "height", "bytes", "media_type", "stratum", "work_group", "copy_relation",
        "related_candidate_id", "role", "decision_reason",
    )
    manifest_sha = digest(raw)
    with (output / "review.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        for candidate in batch:
            writer.writerow(dict(candidate_id=candidate["candidate_id"], manifest_sha256=manifest_sha,
                                 decision="pending"))
    print(f"{len(batch)} pending rows from {manifest_sha}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    build_args = modes.add_parser("build")
    build_args.add_argument("selection", type=Path)
    build_args.add_argument("snapshots", type=Path)
    build_args.add_argument("output", type=Path)
    review_args = modes.add_parser("review")
    review_args.add_argument("manifest", type=Path)
    review_args.add_argument("output", type=Path)
    review_args.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    if args.mode == "build":
        manifest = build(args.selection, args.snapshots)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    else:
        review(args.manifest, args.output, args.limit)


if __name__ == "__main__":
    main()
