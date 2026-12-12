#!/usr/bin/env python3
"""Verify locked registry versions against the crates.io sparse index."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
import tomllib
from urllib.request import urlopen


INDEX = "https://index.crates.io"
CRATES_IO = "registry+https://github.com/rust-lang/crates.io-index"


def sparse_path(name):
    if not re.fullmatch(r"[a-z0-9_-]+", name):
        raise ValueError(f"invalid crates.io package name: {name!r}")
    if len(name) < 3:
        return f"{len(name)}/{name}"
    if len(name) == 3:
        return f"3/{name[0]}/{name}"
    return f"{name[:2]}/{name[2:4]}/{name}"


def index_versions(name):
    with urlopen(f"{INDEX}/{sparse_path(name)}", timeout=15) as response:
        return {record["vers"]: record for record in map(json.loads, response)}


def check(lockfile, lookup=index_versions):
    packages = tomllib.loads(lockfile.read_text())["package"]
    errors, yanked = [], []
    registry = {}
    for package in packages:
        source = package.get("source", "")
        if source == CRATES_IO:
            registry.setdefault(package["name"], []).append(package)
        elif source.startswith(("registry+", "sparse+")):
            errors.append(f"unsupported registry: {source} ({package['name']})")
    if not registry:
        errors.append("no crates.io packages found in the lockfile")

    def check_crate(entry):
        name, locked = entry
        try:
            versions = lookup(name)
        except (OSError, ValueError, KeyError, TypeError) as error:
            return [(f"{name} {package['version']}", None, str(error)) for package in locked]
        results = []
        for package in locked:
            label = f"{name} {package['version']}"
            record = versions.get(package["version"], {})
            status = record.get("yanked")
            if type(status) is not bool or record.get("cksum") != package["checksum"]:
                results.append((label, None, "missing version, invalid yank flag or checksum mismatch"))
            else:
                results.append((label, status, None))
        return results

    checked = 0
    with ThreadPoolExecutor(max_workers=12) as pool:
        for results in pool.map(check_crate, sorted(registry.items())):
            for label, status, error in results:
                if error is not None:
                    errors.append(f"{label}: {error}")
                else:
                    checked += 1
                    if status:
                        yanked.append(label)
    return {"index": INDEX, "status": "INCOMPLETE" if errors else "COMPLETE",
            "expected": sum(map(len, registry.values())), "checked": checked,
            "yanked": yanked, "errors": errors}


if __name__ == "__main__":
    result = check(Path(sys.argv[1]))
    evidence = json.dumps(result, indent=2) + "\n"
    Path(sys.argv[2]).write_text(evidence)
    print(evidence, end="")
    raise SystemExit(int(result["status"] == "INCOMPLETE"))
