#!/usr/bin/env python3
"""Stage the byte-pinned, visually reviewed NGA benchmark collection."""
import argparse
import json
import time
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener

from external_dataset import (
    CATALOG, HISTORICAL, REVIEWS, RIGHTS, catalog, digest, read_json, rendition,
    require, validate_plan, write_new,
)

MAX_BYTES = 10 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, target):
        return None


def historical_review(path):
    review, sha = read_json(path)
    require(review["catalog_commit"] == CATALOG and review["review"].strip(),
            "historical review lacks the pinned catalog or visual review reference")
    return review, sha


def pilot():
    review, sha = historical_review(REVIEWS / HISTORICAL[1])
    holdout, held_sha = historical_review(REVIEWS / HISTORICAL[2])
    items = []
    offset = 0
    for item in review["items"]:
        if item["split"] == "negative":
            role = "tuning-negative"
        else:
            require(item["split"] == "index", "invalid historical split")
            role = {0: "validation-positive", 9: "tuning-positive"}.get(offset % 10, "index")
            offset += 1
        items.append(historical_item(item, role, review["review"]))
    for item in holdout["items"]:
        require(item["split"] == "negative", "invalid historical negative")
        items.append(historical_item(item, "validation-negative", holdout["review"]))
    return {"version": 1, "mode": "pilot", "seed": "nga-historical-offsets-9-0",
            "catalog_commit": CATALOG, "review_sha256": [sha, held_sha], "items": items,
            "sampling": "Historical catalog order. Positive offsets 9 and 0 modulo 10. "
                        "Tuning uses the initial negatives; validation uses the later negatives."}


def historical_item(item, role, reference):
    # Replay the committed visual review. Historical grouping uses catalog object IDs.
    return {**item_metadata(item), "work_group": f"nga-{item['object']}",
            "stratum": "nga-vessels-pilot", "role": role, "license": "Public Domain",
            "non_person_approved": True, "rights_reviewed": True,
            "review_reference": reference}


def item_metadata(item):
    return {"object": item["object"], "image": item["image"], "title": item["title"],
            "sha256": item["sha256"], "source_url": rendition(item["image"]),
            "rights_url": RIGHTS}


def approved(path, catalog_dir):
    review, sha = read_json(path)
    pinned = {(obj["objectid"], image) for obj, image in catalog(catalog_dir)}
    items = []
    for item in review["items"]:
        require((item["object"], item["image"]) in pinned,
                f"item {item['image']} is outside the pinned open access primary renditions")
        review_fields = ("role", "work_group", "stratum", "license", "rights_reviewed",
                         "non_person_approved", "review_reference")
        items.append({**item_metadata(item), **{key: item[key] for key in review_fields}})
    return {"version": review["version"], "mode": "approved", "seed": review["seed"],
            "catalog_commit": review["catalog_commit"], "review_sha256": [sha],
            "sampling": review["sampling"], "items": items}


def stage(root, entries, local_only):
    (root / "images").mkdir(parents=True, exist_ok=True)
    manifest, negatives = [], []
    client = build_opener(NoRedirect())
    next_request = 0.0
    for item in entries:
        image = item["image"]
        relative = f"images/{image}.jpg"
        target = root / relative
        if target.exists():
            with target.open("rb") as stream:
                data = stream.read(MAX_BYTES + 1)
        else:
            require(not local_only, f"approved rendition {image} is missing from the local cache")
            time.sleep(max(0, next_request - time.monotonic()))
            with client.open(item["source_url"], timeout=20) as response:
                data = response.read(MAX_BYTES + 1)
            next_request = time.monotonic() + 1
        require(len(data) <= MAX_BYTES and digest(data) == item["sha256"],
                f"NGA rendition size or digest changed for {image}")
        if not target.exists():
            with target.open("xb") as stream:
                stream.write(data)
        entry = {"file": relative, "sha256": item["sha256"]}
        if item["role"].endswith("-negative"):
            negatives.append(entry)
        else:
            manifest.append({**entry, "source_id": image, "label": item["title"],
                             "source_url": item["source_url"], "rights_url": item["rights_url"],
                             "license": item["license"], "non_biometric_reviewed": True,
                             "review_reference": item["review_reference"]})
    for name, payload in [("manifest", {"version": 1, "entries": manifest}), ("negatives", negatives)]:
        (root / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(f"Verified {len(manifest)} index images and {len(negatives)} held-out images")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("review", type=Path, nargs="?")
    parser.add_argument("holdout", type=Path, nargs="?")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pilot", action="store_true")
    mode.add_argument("--approved", type=Path)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--local-only", action="store_true")
    args = parser.parse_args()
    if args.pilot or args.approved:
        if args.review or (bool(args.approved) != bool(args.catalog)):
            parser.error("use --pilot or --approved REVIEW --catalog PINNED_CSV_DIRECTORY")
        plan = validate_plan(pilot() if args.pilot else approved(args.approved, args.catalog))
        args.root.mkdir(parents=True, exist_ok=True)
        frozen = args.root / "external.json"
        if frozen.exists():
            require(read_json(frozen)[0] == plan, "frozen plan changed, use a fresh directory")
        else:
            write_new(frozen, plan)
        stage(args.root, plan["items"], args.local_only)
        return
    if args.catalog:
        parser.error("--catalog requires --approved")
    review, review_sha = historical_review(args.review or REVIEWS / HISTORICAL[0])
    review_digests = [review_sha]
    entries = review["items"]
    if args.holdout:
        holdout, holdout_sha = historical_review(args.holdout)
        review_digests.append(holdout_sha)
        require(all(item["split"] == "negative" for item in holdout["items"]),
                "holdout review can only supply negative images")
        entries = [item for item in entries if item["split"] == "index"] + holdout["items"]
    items = [historical_item(item, "index" if item["split"] == "index" else "validation-negative",
                             f"NGA {CATALOG}, object {item['object']}, visually reviewed rendition {item['image']}")
             for item in entries]
    require(all(item["split"] in {"index", "negative"} for item in entries), "invalid collection split")
    validate_plan({"version": 1, "mode": "pilot", "seed": "legacy", "catalog_commit": CATALOG,
                   "review_sha256": review_digests, "items": items,
                   "sampling": "Historical importer replay."})
    stage(args.root, items, args.local_only)


if __name__ == "__main__":
    main()
