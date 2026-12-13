#!/usr/bin/env python3
"""List unreviewed candidates from local, byte-pinned NGA CSV exports."""
import argparse
import csv
import sys
from pathlib import Path

from external_dataset import CATALOG, HISTORICAL, REVIEWS, catalog, digest, read_json, rendition

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("seed")
    args = parser.parse_args()
    historical = {item["object"] for name in HISTORICAL for item in
                  read_json(REVIEWS / name)[0]["items"]}
    rows = [(obj, image) for obj, image in catalog(args.catalog)
            if obj["objectid"] not in historical]
    rows.sort(key=lambda row: digest(f"{args.seed}:{row[1]}".encode()))
    writer = csv.writer(sys.stdout)
    writer.writerow(["catalog_commit", "object", "image", "title", "classification",
                     "parent", "portfolio", "series", "rendition", "review_status"])
    seen = set()
    for obj, image in rows:
        if obj["objectid"] in seen:
            continue
        seen.add(obj["objectid"])
        writer.writerow([CATALOG, obj["objectid"], image, obj["title"], obj["classification"],
                         obj["parentid"], obj["portfolio"], obj["series"], rendition(image),
                         "UNREVIEWED"])


if __name__ == "__main__":
    main()
