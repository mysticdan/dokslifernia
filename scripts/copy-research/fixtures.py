#!/usr/bin/env python3
"""Freeze the historical NGA replay or a separate generated stress cohort."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from external_dataset import digest, index_items, read_json, require, validate_plan, write_new
from external_results import load_queries

PILOT = "405a8ba1f5d6a8e986e34a07c3c95a177a05718c6cb4b90b736a8aaa9b7bcfa0"
MAX_BYTES = 10 * 1024 * 1024


def fixture_bytes(root, spec):
    path = Path(spec["file"])
    require(not path.is_absolute() and ".." not in path.parts, "invalid local fixture path")
    full = (root / path).resolve(strict=True)
    require(full.is_relative_to(root.resolve()) and full.is_file(), "fixture must be inside staging")
    with full.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES and digest(data) == spec["sha256"],
            f"size or digest changed: {path}")
    return data


def historical(root):
    plan, sha = read_json(root / "external.json")
    require(sha == PILOT, "expected the committed historical NGA pilot")
    validate_plan(plan)
    index = [{"file": f"images/{item['image']}.jpg", "sha256": item["sha256"],
              "id": item["object"], "stratum": item["stratum"]} for item in index_items(plan)]
    cohorts, hashes = {}, {}
    for cohort in ("tuning", "validation"):
        rows, hashes[cohort], specs = load_queries(root, plan, sha, cohort)
        cohorts[cohort] = [dict(row, stratum=specs[row["id"]][0]["stratum"]) for row in rows]
    require(not ({row["sha256"] for row in cohorts["tuning"]}
                 & {row["sha256"] for row in cohorts["validation"]}), "query bytes cross cohorts")
    return {"dataset": "nga-pilot-development", "seed": plan["seed"], "plan_sha256": sha,
            "query_manifests": hashes, "review_sha256": plan["review_sha256"],
            "index": index, "cohorts": cohorts}


def generated(root):
    import cv2
    import numpy as np

    root.mkdir()
    (root / "images").mkdir()
    seed = 271828
    index, queries = [], []

    def write(id_, image, stratum):
        file = f"images/{id_}.png"
        ok, encoded = cv2.imencode(".png", image, [cv2.IMWRITE_PNG_COMPRESSION, 3])
        require(ok, f"cannot encode {id_}")
        data = encoded.tobytes()
        (root / file).write_bytes(data)
        return {"id": id_, "file": file, "sha256": digest(data), "stratum": stratum}

    for stratum in ("flat", "shared-template"):
        for i in range(18):
            id_ = f"{stratum}-{i:02d}"
            image = np.full((192, 256, 3), 60 + i * 5, dtype=np.uint8)
            if stratum == "shared-template":
                # Independently authored motifs reuse the same generated frame and landmarks.
                image[:] = 230
                cv2.rectangle(image, (15, 16), (240, 175), (35, 35, 35), 4)
                rng = np.random.default_rng(seed)
                for x, y, radius in rng.integers([30, 30, 3], [226, 162, 9], (48, 3)):
                    if not (83 <= x <= 173 and 55 <= y <= 137):
                        cv2.circle(image, (int(x), int(y)), int(radius), (100, 100, 100), 2)
                rng = np.random.default_rng(seed + 1 + i)
                points = rng.integers([96, 68], [160, 124], (8, 2), dtype=np.int32)
                cv2.fillPoly(image, [points], (25, 45, 95))
            row = write(id_, image, stratum)
            if i >= 12:
                queries.append(dict(row, kind="negative", expected=None))
                continue
            index.append(row)
            if i < 6:
                queries.append(dict(row, id=f"{id_}-exact", kind="exact", expected=row["sha256"]))
                for kind, edited in (("crop", image[19:-19, 25:-25]),
                                     ("rotation", cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE))):
                    variant = write(f"{id_}-{kind}", edited, stratum)
                    queries.append(dict(variant, kind=kind, expected=row["sha256"]))
    return {"dataset": "generated-stress", "seed": seed, "index": index,
            "cohorts": {"stress": queries}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=("nga", "generated"))
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    plan = historical(args.root) if args.dataset == "nga" else generated(args.root)
    plan["index"].sort(key=lambda row: row["sha256"])
    indexed = {row["sha256"] for row in plan["index"]}
    require(len(indexed) == len(plan["index"]), "duplicate index bytes")
    for cohort in plan["cohorts"].values():
        require(len({row["id"] for row in cohort}) == len(cohort), "duplicate query ID")
        for row in cohort:
            require((row["sha256"] in indexed) == (row["kind"] == "exact")
                    and (row["expected"] in indexed) == (row["kind"] != "negative"),
                    "invalid query overlap or ground truth")
    for row in plan["index"] + [row for cohort in plan["cohorts"].values() for row in cohort]:
        fixture_bytes(args.root, row)
    write_new(args.root / "copy.json", plan)


if __name__ == "__main__":
    main()
