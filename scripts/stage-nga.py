#!/usr/bin/env python3
"""Stage the byte-pinned, visually reviewed NGA benchmark collection."""
import hashlib
import json
import re
import sys
import uuid
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, target):
        return None


def main():
    root = Path(sys.argv[1])
    review_path = (Path(sys.argv[2]) if len(sys.argv) > 2 else
                   Path(__file__).resolve().parents[1] / "datasets/nga-vessels-review.json")
    review = json.loads(review_path.read_text())
    if len(sys.argv) > 3:
        holdout = json.loads(Path(sys.argv[3]).read_text())
        if holdout["catalog_commit"] != review["catalog_commit"]:
            raise ValueError("index and held-out review use different catalog revisions")
        if any(item["split"] != "negative" for item in holdout["items"]):
            raise ValueError("holdout review can only supply negative images")
        index = [item for item in review["items"] if item["split"] == "index"]
        if {item["object"] for item in index} & {item["object"] for item in holdout["items"]}:
            raise ValueError("index and holdout include the same catalog object")
        if {item["sha256"] for item in index} & {item["sha256"] for item in holdout["items"]}:
            raise ValueError("index and holdout include the same image bytes")
        review["items"] = index + holdout["items"]
    (root / "images").mkdir(parents=True, exist_ok=True)
    entries, negatives = [], []
    client = build_opener(NoRedirect())
    for item in review["items"]:
        image_id = str(uuid.UUID(item["image"]))
        object_id = item["object"]
        if not re.fullmatch(r"[0-9]+", object_id):
            raise ValueError("invalid NGA object ID")
        relative = f"images/{image_id}.jpg"
        target = root / relative
        if target.exists():
            with target.open("rb") as stream:
                data = stream.read(10485761)
        else:
            url = f"https://api.nga.gov/iiif/{image_id}/full/!400,400/0/default.jpg"
            with client.open(url, timeout=20) as response:
                data = response.read(10485761)
        if len(data) > 10485760 or hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError(f"NGA rendition size or digest changed for {image_id}")
        if not target.exists():
            with target.open("xb") as stream:
                stream.write(data)
        if item["split"] == "negative":
            negatives.append({"file": relative, "sha256": item["sha256"]})
        elif item["split"] == "index":
            entries.append({
                "source_id": image_id,
                "label": item["title"],
                "source_url": f"https://api.nga.gov/iiif/{image_id}/full/!400,400/0/default.jpg",
                "rights_url": "https://www.nga.gov/open-access-images.html",
                "license": "Public Domain",
                "review_reference": f"NGA {review['catalog_commit']}, object {object_id}, visually reviewed rendition {image_id}",
                "non_biometric_reviewed": True,
                "sha256": item["sha256"],
                "file": relative,
            })
        else:
            raise ValueError("invalid collection split")
    for name, payload in [("manifest", {"version": 1, "entries": entries}), ("negatives", negatives)]:
        (root / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(f"Verified {len(entries)} index images and {len(negatives)} held-out images")


if __name__ == "__main__":
    main()
