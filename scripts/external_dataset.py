"""Shared format for frozen NGA benchmark cohorts and deterministic HTTP sampling."""
import csv
import hashlib
import json
import re
import uuid
from collections import Counter
from pathlib import Path

CATALOG = "e7baa332e7e5bef08922101828ca07416694c627"
RIGHTS = "https://www.nga.gov/open-access-images.html"
REVIEWS = Path(__file__).resolve().parents[1] / "datasets"
HISTORICAL = (
    "nga-vessels-review.json", "nga-vessels-1000-review.json",
    "nga-vessels-validation-review.json",
)
ROLES = {"index", "tuning-positive", "tuning-negative", "validation-positive",
         "validation-negative"}
MANDATORY = ("exact", "resize", "jpeg", "resize-jpeg", "negative")
EXPLORATORY = ("crop", "overlay", "screenshot", "rotation", "extreme")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    data = path.read_bytes()
    return json.loads(data), digest(data)


def write_new(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}", value)


def is_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value)


def rendition(image):
    return f"https://api.nga.gov/iiif/{image}/full/!400,400/0/default.jpg"


def validate_plan(plan):
    require(type(plan["version"]) is int and plan["version"] == 1 and plan["mode"] in {"pilot", "approved"}
            and plan["catalog_commit"] == CATALOG, "unsupported external plan")
    require(identifier(plan["seed"]) and isinstance(plan["review_sha256"], list)
            and plan["review_sha256"]
            and all(is_digest(sha) for sha in plan["review_sha256"]), "missing seed or review digest")
    require(isinstance(plan["sampling"], str) and plan["sampling"].strip(), "missing sampling protocol")
    require(isinstance(plan["items"], list) and plan["items"], "empty external plan")
    seen = {key: set() for key in ("object", "image", "sha256", "work_group")}
    for item in plan["items"]:
        image = item["image"]
        require(image == str(uuid.UUID(image)) and re.fullmatch(r"[0-9]+", item["object"])
                and is_digest(item["sha256"]) and identifier(item["work_group"])
                and identifier(item["stratum"]) and item["role"] in ROLES
                and isinstance(item["title"], str) and item["title"].strip(),
                "invalid frozen item identity, role or stratum")
        require(item["non_person_approved"] is True and item["rights_reviewed"] is True
                and item["license"] in {"Public Domain", "CC0"}
                and item["rights_url"] == RIGHTS and item["source_url"] == rendition(image)
                and isinstance(item["review_reference"], str) and item["review_reference"].strip(),
                f"item {image} lacks explicit reviewed authorization")
        for key, values in seen.items():
            require(item[key] not in values, f"duplicate {key} {item[key]} across frozen roles")
            values.add(item[key])
    if plan["mode"] == "approved":
        historical = [item for name in HISTORICAL for item in
                      read_json(REVIEWS / name)[0]["items"]]
        prior = {key: {item[key] for item in historical} for key in ("object", "image", "sha256")}
        for item in plan["items"]:
            if item["role"].startswith("validation-"):
                require(all(item[key] not in values for key, values in prior.items()),
                        f"previously evaluated item {item['image']} in validation")
    return plan


def index_items(plan):
    return [item for item in plan["items"] if not item["role"].endswith("-negative")]


def query_items(plan, cohort):
    require(cohort in {"tuning", "validation"}, "unknown evaluation cohort")
    return [item for item in plan["items"] if item["role"].startswith(cohort + "-")]


def strata(items):
    return dict(sorted(Counter(item["stratum"] for item in items).items()))


def query_id(item, kind):
    return f"{item['object']}-{kind}"


def query_specs(plan, cohort):
    specs = {}
    for item in query_items(plan, cohort):
        kinds = ("negative",) if item["role"].endswith("-negative") else (
            *MANDATORY[:-1], *EXPLORATORY)
        for kind in kinds:
            specs[query_id(item, kind)] = (item, kind)
    return specs


def http_sample(queries, seed):
    sample = []
    for kind in MANDATORY:
        choices = [row for row in queries if row["kind"] == kind]
        choices.sort(key=lambda row: digest(f"{seed}:{row['id']}".encode()))
        sample.extend(choices[:4])
    return sample


BLOBS = {"objects.csv": "32a5951694323c42de216459af3b511c4e70facc",
         "published_images.csv": "9a24eb8b3b4cf6917f82f6d06fc7068c988268a9"}


def catalog_rows(root, name):
    path = root / name
    with path.open("rb") as stream:
        blob = hashlib.sha1(f"blob {path.stat().st_size}\0".encode())
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            blob.update(chunk)
    require(blob.hexdigest() == BLOBS[name], f"{name} differs from pinned NGA catalog {CATALOG}")
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def catalog(root):
    fields = ("objectid", "title", "classification", "parentid", "portfolio", "series")
    objects = {row["objectid"]: {key: row[key] for key in fields}
               for row in catalog_rows(root, "objects.csv")}
    for row in catalog_rows(root, "published_images.csv"):
        obj = objects.get(row["depictstmsobjectid"])
        if obj and row["openaccess"] == "1" and row["viewtype"] == "primary":
            yield obj, row["uuid"]
