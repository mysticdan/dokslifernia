#!/usr/bin/env python3
"""Compare individual copy detectors on frozen, digest-checked local fixtures."""
import argparse
import gzip
import json
import platform
import resource
import subprocess
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

import cv2
import numpy as np

from fixtures import digest, fixture_bytes, read_json, require, write_new

# Scores increase with similarity. SHA equality scores +1 in the production baseline.
POINTS = {"phash": (0, -2, -5, -8, -12), "pdq": (-10, -20, -31, -40, -50),
          "orb": (3, 6, 10, 16, 24), "sift": (3, 6, 10, 16, 24)}
PRIMARY = {"phash": -5, "pdq": -31, "orb": 6, "sift": 6}
FEATURES = 96
RATIO = 0.75
PDQ_QUALITY = 50
RANKS = 100
REPEAT_PER_KIND = 4


class Detector:
    def __init__(self, method, root, benchmark):
        self.method, self.root = method, root
        self.helper = None
        self.local = method in {"orb", "sift"}
        if method == "phash":
            self.helper = subprocess.Popen([str(benchmark.resolve()), "describe-copy-fixtures", str(root)],
                                           stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        if method == "pdq":
            import pdqhash
            self.compute_pdq = pdqhash.compute
        if method == "orb":
            self.detect = cv2.ORB_create(nfeatures=FEATURES)
            self.match = cv2.BFMatcher(cv2.NORM_HAMMING)
        if method == "sift":
            self.detect = cv2.SIFT_create(nfeatures=FEATURES)
            self.match = cv2.BFMatcher(cv2.NORM_L2)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.helper:
            self.helper.stdin.close()
            self.helper.stdout.close()
            require(self.helper.wait(timeout=30) == 0, "fingerprint helper failed")

    def describe(self, spec):
        if self.helper:
            self.helper.stdin.write(json.dumps(spec) + "\n")
            self.helper.stdin.flush()
            result = json.loads(self.helper.stdout.readline())
            require("error" not in result, result.get("error", ""))
            return (result["fingerprint"], result["eligible"]), result["extract_ns"], {
                "eligible": result["eligible"]}
        data = fixture_bytes(self.root, spec)
        start = perf_counter_ns()
        # IMREAD_COLOR honors JPEG orientation. Convert after decode for a common path.
        decoded = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        require(decoded is not None, "fixture decode failed")
        if self.method == "pdq":
            bits, quality = self.compute_pdq(cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB), resample=True)
            packed = np.packbits(bits)
            return packed, perf_counter_ns() - start, {"quality": int(quality)}
        gray = cv2.cvtColor(decoded, cv2.COLOR_BGR2GRAY)
        _, descriptors = self.detect.detectAndCompute(gray, None)
        if descriptors is None:
            descriptors = np.empty((0, self.detect.descriptorSize()), dtype=(
                np.uint8 if self.method == "orb" else np.float32))
        descriptors = descriptors[:FEATURES].copy()
        return descriptors, perf_counter_ns() - start, {"features": len(descriptors)}

    def build(self, rows, descriptions, diagnostics):
        self.ids = [row["sha256"] for row in rows]
        if self.method == "phash":
            self.exact = {sha: i for i, sha in enumerate(self.ids)}
            hashes, eligible = zip(*descriptions)
            self.hashes = np.array(hashes, dtype=np.uint64)
            self.eligible = np.array(eligible, dtype=np.bool_)
            return {"hashes": self.hashes, "eligible": self.eligible}
        if self.method == "pdq":
            self.hashes = np.stack(descriptions)
            self.eligible = np.array([row["quality"] >= PDQ_QUALITY for row in diagnostics])
            return {"hashes": self.hashes, "eligible": self.eligible}
        self.descriptions = descriptions
        lengths = [len(features) for features in descriptions]
        return {"features": np.concatenate(descriptions),
                "offsets": np.cumsum([0, *lengths], dtype=np.int32)}

    def rank(self, spec, descriptor, diagnostics):
        if self.method == "phash":
            fingerprint, eligible = descriptor
            scores = -np.bitwise_count(self.hashes ^ np.uint64(fingerprint)).astype(np.int16)
            scores[~(self.eligible & eligible)] = -1000
            if spec["sha256"] in self.exact:
                scores[self.exact[spec["sha256"]]] = 1
        elif self.method == "pdq":
            if diagnostics["quality"] < PDQ_QUALITY:
                return []
            scores = -np.bitwise_count(self.hashes ^ descriptor).sum(axis=1, dtype=np.int16)
            scores[~self.eligible] = -1000
        else:
            if not len(descriptor):
                return []
            scores = np.array([self.local_score(descriptor, asset) for asset in self.descriptions],
                              dtype=np.int16)
            scores[scores == 0] = -1000
        # The manifest is ordered by digest, which breaks ties deterministically.
        order = np.argsort(-scores, kind="stable")[:RANKS]
        return [[int(i), int(scores[i])] for i in order if scores[i] != -1000]

    def local_score(self, query, asset):
        if len(asset) < 2:
            return 0
        pairs = self.match.knnMatch(query, asset, k=2)
        return len({best.trainIdx for best, second in pairs if best.distance < RATIO * second.distance})


def repeat_sample(queries, seed):
    groups = {}
    for row in sorted(queries, key=lambda row: digest(f"{seed}:{row['id']}".encode())):
        groups.setdefault(row["kind"], []).append(row)
    return [row for group in groups.values() for row in group[:REPEAT_PER_KIND]]


def evaluate(detector, cohorts, seed, stream):
    failed = 0
    for cohort, queries in cohorts.items():
        repeat = repeat_sample(queries, seed)
        for trial, sample in (("first-pass", queries), ("warm-repeat", repeat)):
            for query in sample:
                row = {"cohort": cohort, "trial": trial, "id": query["id"], "sha256": query["sha256"]}
                start = perf_counter_ns()
                try:
                    descriptor, extract_ns, diagnostic = detector.describe(query)
                    search = perf_counter_ns()
                    ranking = detector.rank(query, descriptor, diagnostic)
                    end = perf_counter_ns()
                    row.update(extract_ns=extract_ns, retrieve_ns=end - search, local_ns=end - start,
                               descriptor=diagnostic, ranks=ranking)
                except (OSError, ValueError, cv2.error) as error:
                    row["error"] = str(error)
                    failed += 1
                print(json.dumps(row, separators=(",", ":"), allow_nan=False), file=stream)
            stream.flush()
            print(f"{detector.method} {cohort} {trial}: {len(sample)} queries", flush=True)
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest_sha256")
    parser.add_argument("method", choices=tuple(POINTS))
    parser.add_argument("out", type=Path)
    parser.add_argument("--benchmark", type=Path)
    args = parser.parse_args()
    require(args.method != "phash" or args.benchmark, "supply the locked Rust benchmark example")
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    plan, sha = read_json(args.root / "copy.json")
    require(sha == args.manifest_sha256, "frozen comparison manifest changed")
    args.out.mkdir()
    start = perf_counter_ns()
    with Detector(args.method, args.root, args.benchmark) as detector:
        descriptors, diagnostics = [], []
        with gzip.open(args.out / "index.jsonl.gz", "xt") as index:
            for spec in plan["index"]:
                descriptor, ns, diagnostic = detector.describe(spec)
                descriptors.append(descriptor)
                diagnostics.append(diagnostic)
                print(json.dumps({"sha256": spec["sha256"], "extract_ns": ns, **diagnostic}), file=index)
        arrays = detector.build(plan["index"], descriptors, diagnostics)
        del descriptors
        built = perf_counter_ns()
        # Uncompressed payload with digest mapping. The file is measured and left in staging.
        path = args.out / "descriptors.npz"
        identities = np.array([bytes.fromhex(sha) for sha in detector.ids], dtype="V32")
        np.savez(path, identities=identities, **arrays)
        payload = arrays.get("features" if detector.local else "hashes").nbytes
        with gzip.open(args.out / "queries.jsonl.gz", "xt") as stream:
            failures = evaluate(detector, plan["cohorts"], plan["seed"], stream)
    usage = {}
    for who, flag in (("runner", resource.RUSAGE_SELF), ("reaped_helper", resource.RUSAGE_CHILDREN)):
        stats = resource.getrusage(flag)
        usage[who] = {"cpu_s": stats.ru_utime + stats.ru_stime, "peak_rss_kib": stats.ru_maxrss}
    write_new(args.out / "run.json", {
        "manifest_sha256": sha, "method": args.method, "dataset": plan["dataset"],
        "assets": len(plan["index"]), "index_build_ns": built - start, "wall_ns": perf_counter_ns() - start,
        "descriptor_bytes": payload, "descriptor_archive_bytes": path.stat().st_size,
        "descriptor_archive_sha256": digest(path.read_bytes()), "usage": usage, "failed_queries": failures,
        "primary": PRIMARY[args.method], "points": POINTS[args.method], "max_rank": RANKS,
        "local_feature_limit": FEATURES, "local_ratio": RATIO, "pdq_quality_floor": PDQ_QUALITY,
        "python": platform.python_version(), "opencv": cv2.__version__, "opencv_threads": cv2.getNumThreads(),
        "opencv_opencl": cv2.ocl.useOpenCL(), "opencv_cpu": cv2.getCPUFeaturesLine(),
        "numpy": np.__version__, "pdqhash": version("pdqhash"),
    })
    (args.out / "opencv-build.txt").write_text(cv2.getBuildInformation())
    return int(failures != 0)


if __name__ == "__main__":
    raise SystemExit(main())
