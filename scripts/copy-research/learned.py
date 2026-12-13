#!/usr/bin/env python3
"""Run and verify the CPU-only C2.2 SSCD comparison on frozen C2.1 fixtures."""
import argparse
import gzip
import io
import json
import os
import platform
import resource
import subprocess
from hashlib import file_digest
from pathlib import Path
from time import perf_counter_ns

# Set before NumPy loads. The classical replay also uses one BLAS thread.
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np
import PIL
import torch
from PIL import Image, ImageOps

from compare import RANKS, evaluate
from fixtures import digest, fixture_bytes, read_json, require, write_new
from summarize import summarize

FROZEN = {
    "nga": "2c717b4af8e1c4b80bee4d502e4c7d0d13d21f4e85287531f5dc467c8ac2543f",
    "generated": "6a85ab0dc9c2b871c98e69d48cebbf33c044102bf253376b312bd5ccf13d2b8a",
}
MODEL = {
    "name": "sscd_disc_mixup",
    "format": "torchscript",
    "upstream_commit": "95902662f2217a5f4aa45f2a3fc70a01dfd3b66a",
    "url": "https://dl.fbaipublicfiles.com/sscd-copy-detection/sscd_disc_mixup.torchscript.pt",
    "sha256": "9f26bd4c848cc19b73d2ae92eea6e04886f61a7b764ceb7a13aeee62e6a6db56",
    "bytes": 98791638,
    "dimensions": 512,
    "dtype": "float32",
    "weights_license": "MIT",
    "weights_license_reference": "https://github.com/facebookresearch/sscd-copy-detection/issues/12#issuecomment-1736328008",
}
SIDE = 320
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]
PRIMARY = 0.75
POINTS = (0.5, 0.6, 0.7, PRIMARY, 0.8, 0.9, 0.95, 0.99)
RAW = ("index.jsonl.gz", "queries.jsonl.gz")


def sha256_file(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def source_revision():
    repo = Path(__file__).resolve().parents[2]
    require(not subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=repo), "run from a clean, committed research checkout")
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()


def frozen_plan(root, corpus):
    plan, sha = read_json(root / "copy.json")
    require(sha == FROZEN[corpus], "frozen C2.1 manifest changed")
    return plan, sha


def load_model(path):
    with path.open("rb") as stream:
        data = stream.read(MODEL["bytes"] + 1)
    require(len(data) == MODEL["bytes"] and digest(data) == MODEL["sha256"],
            "SSCD checkpoint size or digest changed")
    return torch.jit.load(io.BytesIO(data), map_location="cpu").eval()


def preprocess(data):
    with Image.open(io.BytesIO(data)) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        square = rgb.resize((SIDE, SIDE), Image.Resampling.BILINEAR)
    chw = np.asarray(square, dtype=np.float32).transpose(2, 0, 1)
    chw /= np.float32(255.0)
    return torch.from_numpy(np.ascontiguousarray((chw - MEAN) / STD)).unsqueeze(0)


class SSCD:
    method = "sscd"

    def __init__(self, root, model):
        self.root = root
        self.model = model

    def describe(self, spec):
        data = fixture_bytes(self.root, spec)
        start = perf_counter_ns()
        batch = preprocess(data)
        try:
            with torch.inference_mode():
                output = self.model(batch)
        except RuntimeError as error:
            raise ValueError(f"SSCD inference failed: {error}") from error
        require(isinstance(output, torch.Tensor) and output.dtype == torch.float32
                and output.device.type == "cpu" and output.shape == (1, MODEL["dimensions"]),
                "unexpected SSCD output type or shape")
        embedding = output.numpy()[0]
        norm = float(np.linalg.norm(embedding))
        require(np.isfinite(norm) and abs(norm - 1.0) <= 1e-4,
                "SSCD output is not a finite unit descriptor")
        return embedding, perf_counter_ns() - start, {"l2_norm": norm}

    def rank(self, _spec, descriptor, _diagnostics):
        scores = np.clip(self.embeddings @ descriptor, -1.0, 1.0)
        order = np.argsort(-scores, kind="stable")[:RANKS]
        return [[int(i), float(scores[i])] for i in order]


def environment():
    cgroup = Path("/sys/fs/cgroup")
    return {
        "os": platform.platform(), "python": platform.python_version(),
        "numpy": np.__version__, "pillow": PIL.__version__, "torch": str(torch.__version__),
        "torch_threads": torch.get_num_threads(), "torch_interop_threads": torch.get_num_interop_threads(),
        "torch_cpu_capability": torch.backends.cpu.get_cpu_capability(),
        "torch_mkldnn_enabled": torch.backends.mkldnn.enabled,
        "cgroup": {name: (cgroup / name).read_text().strip()
                   for name in ("cpu.max", "cpuset.cpus.effective", "memory.max")
                   if (cgroup / name).is_file()},
    }


def run(root, corpus, weights, out):
    revision = source_revision()
    plan, sha = frozen_plan(root, corpus)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    require(torch.version.cuda is None and torch.version.hip is None, "use the locked CPU-only wheel")
    out.mkdir()
    disk = os.statvfs(out)
    started = perf_counter_ns()
    detector = SSCD(root, load_model(weights))
    loaded = perf_counter_ns()
    identities = np.array([bytes.fromhex(row["sha256"]) for row in plan["index"]], dtype="V32")
    detector.embeddings = np.empty((len(identities), MODEL["dimensions"]), dtype=np.float32)
    with gzip.open(out / RAW[0], "xt") as stream:
        for ix, spec in enumerate(plan["index"]):
            embedding, ns, diagnostic = detector.describe(spec)
            detector.embeddings[ix] = embedding
            print(json.dumps({"sha256": spec["sha256"], "extract_ns": ns, **diagnostic},
                             allow_nan=False), file=stream)
    built = perf_counter_ns()
    archive = out / "descriptors.npz"
    np.savez(archive, identities=identities, embeddings=detector.embeddings)
    with gzip.open(out / RAW[1], "xt") as stream:
        failures = evaluate(detector, plan["cohorts"], plan["seed"], stream)
    stats = resource.getrusage(resource.RUSAGE_SELF)
    require(source_revision() == revision, "source revision changed during inference")
    write_new(out / "run.json", {
        "source_revision": revision, "model": MODEL, "manifest_sha256": sha,
        "raw_sha256": {name: sha256_file(out / name) for name in RAW},
        "method": detector.method, "dataset": plan["dataset"], "assets": len(identities),
        "preprocess": {
            "orientation": "EXIF", "colors": "RGB", "size": [SIDE, SIDE], "resize": "PIL bilinear skew",
            "normalization": "ImageNet mean/std", "device": "cpu", "batch": 1,
        },
        "model_verify_load_ns": loaded - started, "index_build_ns": built - loaded,
        "wall_ns": perf_counter_ns() - started,
        "descriptor_bytes": detector.embeddings.nbytes, "descriptor_archive_bytes": archive.stat().st_size,
        "descriptor_archive_sha256": sha256_file(archive),
        "usage": {"runner": {"cpu_s": stats.ru_utime + stats.ru_stime, "peak_rss_kib": stats.ru_maxrss}},
        "disk_bytes": {"capacity": disk.f_blocks * disk.f_frsize, "available": disk.f_bavail * disk.f_frsize},
        "failed_queries": failures, "primary": PRIMARY, "points": POINTS, "max_rank": RANKS,
        "environment": environment(),
    })
    return int(failures != 0)


def verify_and_summarize(root, corpus, folder, revision, output):
    plan, sha = frozen_plan(root, corpus)
    metadata, _ = read_json(folder / "run.json")
    require(len(revision) == 40 and all(c in "0123456789abcdef" for c in revision)
            and metadata["source_revision"] == revision and metadata["model"] == MODEL,
            "source revision or model identity changed")
    require(metadata["raw_sha256"] == {name: sha256_file(folder / name) for name in RAW},
            "raw result digest changed")
    result = summarize(plan, sha, folder, SSCD.method, None, cosine_points=(PRIMARY, POINTS))
    write_new(output, result)
    return int(bool(metadata["failed_queries"] or any(
        cohort["repeat_differences"] for cohort in result["cohorts"].values())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inference = commands.add_parser("run")
    report = commands.add_parser("summarize")
    for command in (inference, report):
        command.add_argument("corpus", choices=tuple(FROZEN))
        command.add_argument("root", type=Path)
    inference.add_argument("weights", type=Path)
    inference.add_argument("out", type=Path)
    report.add_argument("run", type=Path)
    report.add_argument("source_revision")
    report.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "run":
        return run(args.root, args.corpus, args.weights, args.out)
    return verify_and_summarize(args.root, args.corpus, args.run, args.source_revision, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
