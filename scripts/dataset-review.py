#!/usr/bin/env python3
"""Build a pending candidate manifest and a private human-review packet."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta
from html import escape, unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from external_dataset import HISTORICAL, REVIEWS

SCHEMA = "dokslifernia/candidate-review-v1"
BATCH_SCHEMA = "dokslifernia/private-review-batch-v1"
COHORT_SCHEMA = "dokslifernia/approved-development-cohort-v1"
MAX_METADATA_BYTES = 2_000_000
MAX_BYTES = 10 * 1024 * 1024
ROLES = {"index", "development-positive", "development-negative", "development-variant"}
FIELDS = (
    "candidate_id", "manifest_sha256", "decision", "review_reference", "reviewed_utc",
    "item_rights_evidence", "rights_basis", "credit", "confirmed_license", "rights_reviewed",
    "non_person_approved", "original_sha256", "selected_rendition_id", "selected_rendition_url",
    "selected_filename", "selected_sha256", "format", "width", "height", "bytes", "media_type",
    "stratum", "work_group", "copy_relation", "related_candidate_id", "relation_evidence",
    "role", "decision_reason",
)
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


def ranked_candidates(manifest, *, photographs_first=True):
    require(manifest.get("schema") == SCHEMA and "entries" not in manifest, "expected candidate manifest")
    priorities, ids = defaultdict(list), set()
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
        priority = int(photographs_first and candidate["media_type"] != "presumed-photograph")
        priorities[priority].append(candidate)
    return [candidate for _, group in sorted(priorities.items()) for candidate in interleave(group)]


def interleave(candidates):
    # Alternate sources and alternate their strata before drawing a second
    # candidate from a stratum. Each source is independent of file order.
    groups = defaultdict(list)
    for candidate in candidates:
        groups[candidate["source"]].append(candidate)
    stratified = {}
    for source, candidates in sorted(groups.items()):
        strata = defaultdict(deque)
        for candidate in candidates:
            strata[candidate["stratum"]].append(candidate)
        stratified[source] = deque(strata[key] for key in sorted(strata))
    while stratified:
        for source in list(stratified):
            strata = stratified[source]
            queue = strata.popleft()
            yield queue.popleft()
            if queue:
                strata.append(queue)
            if not strata:
                del stratified[source]


def public_link(url):
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.hostname and parts.username is None
            and parts.password is None, "expected a public HTTPS metadata link")
    return url


def link(url, label):
    return f'<a href="{escape(public_link(url), quote=True)}" rel="noreferrer noopener">{escape(label)}</a>'


def read_json(path):
    raw = path.read_bytes()
    return json.loads(raw), digest(raw)


def read_packets(packets, manifest, manifest_sha, *, legacy=False):
    candidates = {c["candidate_id"] for c in ranked_candidates(manifest)}
    rows, sheets = {}, []
    for packet in packets:
        raw = (packet / "review.csv").read_bytes()
        reader = csv.DictReader(raw.decode("utf-8-sig").splitlines(keepends=True))
        batch = list(reader)
        binding = packet / "batch.json"
        if binding.is_file():
            require(set(reader.fieldnames or []) == set(FIELDS)
                    and len(reader.fieldnames) == len(FIELDS), "invalid review CSV fields")
            assignment, _ = read_json(binding)
            require(assignment.get("schema") == BATCH_SCHEMA
                    and assignment["manifest_sha256"] == manifest_sha
                    and sorted(assignment["candidate_ids"]) == sorted(r["candidate_id"] for r in batch),
                    "review rows differ from the issued batch")
        else:
            require(legacy and 1 <= len(batch) <= 100, "missing issued batch")
            require(set(r["candidate_id"] for r in batch) <= {
                c["candidate_id"] for c in ranked_candidates(manifest, photographs_first=False)[:100]
            }, "legacy sheet is outside the original first packet")
        require(1 <= len(batch) <= 100, "review batches support 1 to 100 candidates")
        for row in batch:
            id_ = row["candidate_id"]
            require(id_ in candidates and id_ not in rows and row["manifest_sha256"] == manifest_sha
                    and None not in row and None not in row.values(), f"invalid review binding: {id_}")
            rows[id_] = {key: value.strip() for key, value in row.items()}
        sheets.append(digest(raw))
    return rows, sorted(sheets)


def review(manifest_path, output, limit, resume=()):
    require(1 <= limit <= 100, "review batches support 1 to 100 candidates")
    manifest, manifest_sha = read_json(manifest_path)
    issued, _ = read_packets(resume, manifest, manifest_sha, legacy=True)
    batch = [c for c in ranked_candidates(manifest) if c["candidate_id"] not in issued][:limit]
    if not batch:
        print("All candidates have been issued. Reopen existing packets to resume pending rows.")
        return
    table = []
    for i, candidate in enumerate(batch, 1):
        title = link(candidate["source_page"], candidate["title"])
        rights = link(candidate["rights_url"], candidate["rights_hint"])
        cells = [str(i), escape(candidate["candidate_id"]), escape(candidate["stratum"]), title, rights]
        table.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")
    output.mkdir(mode=0o700)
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
    write_json(output / "batch.json", {
        "schema": BATCH_SCHEMA, "manifest_sha256": manifest_sha,
        "candidate_ids": [c["candidate_id"] for c in batch],
    })
    with (output / "review.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        for candidate in batch:
            writer.writerow(dict(candidate_id=candidate["candidate_id"], manifest_sha256=manifest_sha,
                                 decision="pending"))
    print(f"{len(batch)} pending rows from {manifest_sha}")


def write_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def label(value):
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value))


def decision(row, candidates):
    id_, state, role = (row[k] for k in ("candidate_id", "decision", "role"))
    require(state in {"pending", "approved", "rejected"}, f"unknown review decision: {id_}")
    require(not role or (state == "approved" and role in ROLES), f"invalid cohort role: {id_}")
    if state == "pending":
        return
    reviewed = datetime.fromisoformat(row["reviewed_utc"])
    require(reviewed.utcoffset() == timedelta(0) and row["review_reference"]
            and row["decision_reason"], f"missing dated human decision: {id_}")
    if state == "rejected":
        return
    require(row["confirmed_license"] in {"CC0", "Public Domain"}
            and row["rights_reviewed"] == row["non_person_approved"] == "true"
            and all(row[k] for k in ("rights_basis", "credit", "selected_rendition_id", "selected_filename"))
            and row["format"] in {"jpeg", "png"}
            and row["media_type"] in {"photograph", "digitized-artwork", "remote-sensing",
                                      "digitized-document"}
            and label(row["stratum"]) and re.fullmatch(r"[0-9a-f]{64}", row["selected_sha256"])
            and (not row["original_sha256"] or re.fullmatch(r"[0-9a-f]{64}", row["original_sha256"])),
            f"incomplete rights or exact rendition review: {id_}")
    public_link(row["item_rights_evidence"])
    public_link(row["selected_rendition_url"])
    width, height, length = (int(row[k]) for k in ("width", "height", "bytes"))
    require(0 < width <= 8192 and 0 < height <= 8192 and width * height <= 20_000_000
            and 0 < length <= MAX_BYTES, f"rendition exceeds staging bounds: {id_}")
    relation, related = row["copy_relation"], row["related_candidate_id"]
    require(relation in {"", "original", "same-copy", "independent"}
            and ((related in candidates and related != id_ and bool(row["relation_evidence"]))
                 if relation in {"same-copy", "independent"} else not related),
            f"unresolved or invalid image relationship: {id_}")
    if role:
        require(label(row["work_group"]) and relation
                and (role == "development-variant") == (relation == "same-copy"),
                f"invalid curated family or variant role: {id_}")


def check_families(items, historical_digests=()):
    families, digests, renditions = set(), set(historical_digests), set()
    digest_families = {}
    for id_, item in items.items():
        sha = item["selected_sha256"]
        rendition = (item["source"], item["selected_rendition_id"])
        require(sha not in digests and rendition not in renditions, f"duplicate exact rendition: {id_}")
        digests.add(sha)
        renditions.add(rendition)
        group, role, relation = (item[k] for k in ("work_group", "role", "copy_relation"))
        for original in filter(None, (sha, item.get("original_sha256"))):
            previous = digest_families.setdefault(original, group)
            require(previous == group, f"original digest crosses work families: {id_}")
        if role != "development-variant":
            require(group not in families, f"multiple originals or overlapping roles in family: {group}")
            families.add(group)
        if relation in {"same-copy", "independent"}:
            anchor = items.get(item["related_candidate_id"])
            require(anchor and anchor["role"] != "development-variant",
                    f"relationship needs a selected original anchor: {id_}")
            if relation == "same-copy":
                require(anchor["work_group"] == group and anchor["role"] == "development-positive",
                        f"copy needs its indexed positive in the same family: {id_}")
            else:
                require(anchor["work_group"] != group, f"independent image shares anchor family: {id_}")


def check_rendition(row, root, benchmark):
    id_, file = row["candidate_id"], row["selected_filename"]
    relative = Path(file)
    require(not relative.is_absolute() and relative.as_posix() == file and ".." not in relative.parts
            and (root / relative).resolve(strict=True).is_relative_to(root)
            and (root / relative).is_file(),
            f"approved rendition must be inside private staging: {id_}")
    expected = {key: int(row[key]) for key in ("width", "height", "bytes")}
    require(max(expected["width"], expected["height"]) <= 4096
            and expected["width"] * expected["height"] <= 6_000_000,
            f"selected rendition exceeds the experimental axis or pixel limit: {id_}")
    result = subprocess.run([benchmark, "probe-copy-rendition", root, file, row["selected_sha256"]],
                            capture_output=True, text=True, timeout=15)
    require(result.returncode == 0, f"bounded rendition probe failed for {id_}: {result.stderr.strip()}")
    require(json.loads(result.stdout) == dict(expected, format=row["format"]),
            f"reviewed dimensions, format or byte count differ: {id_}")
    return expected


def historical_digests():
    return {item["sha256"] for name in HISTORICAL
            for item in read_json(REVIEWS / name)[0]["items"]}


def checked_families(items):
    historical = historical_digests()
    require(all(r["original_sha256"] not in historical for r in items.values()),
            "approved original digest overlaps the historical NGA review")
    check_families(items, historical)


def cohort(manifest_path, packets, root, output, cohort_id, benchmark):
    require(label(cohort_id), "expected a stable development cohort label")
    manifest, manifest_sha = read_json(manifest_path)
    rows, sheet_hashes = read_packets(packets, manifest, manifest_sha)
    candidates = {c["candidate_id"]: c for c in manifest["candidates"]}
    items = {}
    for id_, row in sorted(rows.items()):
        decision(row, candidates)
        if row["role"]:
            original = candidates[id_]
            items[id_] = dict(row, **{k: original[k] for k in ("source", "source_page", "snapshot",
                                                              "catalog_rendition")})
    require(items, "no explicitly approved and assigned development renditions")
    checked_families(items)
    root = root.resolve(strict=True)
    for row in items.values():
        row.update(check_rendition(row, root, benchmark))
    write_json(output, {
        "schema": COHORT_SCHEMA, "cohort": cohort_id, "manifest_sha256": manifest_sha,
        "review_sheet_sha256": sheet_hashes,
        "snapshots": [s for s in manifest["snapshots"]
                      if s["key"] in {item["snapshot"] for item in items.values()}],
        "decoder_sha256": digest(benchmark.read_bytes()),
        "counts": sorted_counts((r["source"], r["stratum"], r["media_type"], r["role"])
                               for r in items.values()),
        "items": list(items.values()),
    })


def stage_evaluation(cohort_path, expected_sha, root, stage, benchmark):
    from study import freeze_approved

    # The caller supplies the SHA from the curator's frozen private handoff.
    with cohort_path.open("rb") as stream:
        data = stream.read(16 * 1024 * 1024 + 1)
    require(len(data) <= 16 * 1024 * 1024 and digest(data) == expected_sha,
            "frozen private cohort size or digest changed")
    frozen = json.loads(data)
    require(frozen.get("schema") == COHORT_SCHEMA and label(frozen["cohort"])
            and re.fullmatch(r"[0-9a-f]{64}", frozen["manifest_sha256"])
            and frozen["review_sheet_sha256"] and all(
                re.fullmatch(r"[0-9a-f]{64}", sha) for sha in frozen["review_sheet_sha256"])
            and frozen["snapshots"], "expected a frozen approved development cohort")
    rows = frozen["items"]
    items = {row["candidate_id"]: row for row in rows}
    require(1 <= len(rows) == len(items) <= 1000, "expected 1 to 1000 distinct approved items")
    for row in rows:
        decision(row, items)
        require(row["decision"] == "approved" and row["role"] in ROLES
                and row["manifest_sha256"] == frozen["manifest_sha256"] and label(row["source"])
                and row["snapshot"] in {s["key"] for s in frozen["snapshots"]},
                "approved cohort includes an unbound, pending or unassigned item")
    counts = sorted_counts((r["source"], r["stratum"], r["media_type"], r["role"]) for r in rows)
    require(counts == frozen["counts"], "frozen cohort counts differ")
    checked_families(items)
    roles = Counter(row["role"] for row in rows)
    require(roles["development-positive"] and roles["development-negative"]
            and len(rows) - roles["index"] <= 512,
            "need both development query sides and at most 512 query sources")
    require(sum(int(r["bytes"]) for r in rows) <= 1024**3, "approved rendition storage budget exceeded")
    root = root.resolve(strict=True)
    stage.mkdir(mode=0o700)
    site = stage / "approved"
    (site / "files").mkdir(parents=True)
    index_roles = {"index", "development-positive"}
    staged = []
    for i, row in enumerate(sorted(rows, key=lambda r: r["candidate_id"])):
        path = (root / row["selected_filename"]).resolve(strict=True)
        require(path.is_relative_to(root) and path.is_file(), "rendition is outside private staging")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        sha = row["selected_sha256"]
        require(len(data) == int(row["bytes"]) and digest(data) == sha, "reviewed exact bytes changed")
        relative = f"files/{sha}.{row['format']}"
        (site / relative).write_bytes(data)
        check_rendition(dict(row, selected_filename=relative), site.resolve(), benchmark)
        role = row["role"]
        anchor = items.get(row["related_candidate_id"])
        target = (sha if role == "development-positive" else
                  anchor["selected_sha256"] if role == "development-variant" else None)
        staged.append({
            "id": f"r{i:04d}", "file": relative, "sha256": sha, "bytes": len(data),
            "expected": target, "native_variant": role == "development-variant",
            "hard_negative": (role == "development-negative" and row["copy_relation"] == "independent"
                              and anchor["role"] in index_roles),
            "source": row["source"], "stratum": row["stratum"], "role": role, "work": row["work_group"],
        })
    freeze_approved(stage, staged, expected_sha, benchmark)


def sorted_counts(values):
    return [{"group": list(key), "count": count} for key, count in sorted(Counter(values).items())]


def status(manifest_path, packets):
    manifest, manifest_sha = read_json(manifest_path)
    rows, _ = read_packets(packets, manifest, manifest_sha)
    candidates = {c["candidate_id"]: c for c in manifest["candidates"]}
    for row in rows.values():
        decision(row, candidates)
    return sorted_counts((c["source"], c["stratum"], c["media_type"],
                          rows.get(id_, {}).get("decision", "unissued"))
                         for id_, c in candidates.items())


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
    review_args.add_argument("--resume", type=Path, action="append", default=[])
    status_args = modes.add_parser("status")
    status_args.add_argument("manifest", type=Path)
    status_args.add_argument("--packet", type=Path, action="append", default=[])
    cohort_args = modes.add_parser("freeze")
    cohort_args.add_argument("manifest", type=Path)
    cohort_args.add_argument("renditions", type=Path)
    cohort_args.add_argument("output", type=Path)
    cohort_args.add_argument("--packet", type=Path, action="append", required=True)
    cohort_args.add_argument("--cohort", required=True)
    cohort_args.add_argument("--benchmark", type=Path, required=True)
    study_args = modes.add_parser("stage-evaluation")
    study_args.add_argument("cohort_file", type=Path)
    study_args.add_argument("renditions", type=Path)
    study_args.add_argument("stage", type=Path)
    study_args.add_argument("--cohort-sha256", required=True)
    study_args.add_argument("--benchmark", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "build":
        manifest = build(args.selection, args.snapshots)
        write_json(args.output, manifest)
    elif args.mode == "review":
        review(args.manifest, args.output, args.limit, args.resume)
    elif args.mode == "status":
        print(json.dumps(status(args.manifest, args.packet), indent=2))
    elif args.mode == "stage-evaluation":
        sys.path.insert(0, str(Path(__file__).resolve().parent / "copy-research"))
        stage_evaluation(args.cohort_file, args.cohort_sha256, args.renditions,
                         args.stage, args.benchmark.resolve(strict=True))
    else:
        cohort(args.manifest, args.packet, args.renditions, args.output,
               args.cohort, args.benchmark.resolve(strict=True))


if __name__ == "__main__":
    main()
