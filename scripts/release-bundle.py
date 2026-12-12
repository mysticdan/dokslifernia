#!/usr/bin/env python3
"""Package the locked Linux build and check its CycloneDX dependency coverage."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
TARGET = "x86_64-unknown-linux-gnu"
BINARIES = {
    "dokslifernia-parser": "core",
    "dokslifernia-server": "server",
    "dokslifernia-worker": "worker",
}


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def sha256(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_file(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def archive_permissions(entry):
    entry.mode = 0o755 if entry.isdir() or entry.name.startswith("dokslifernia/bin/") else 0o644
    return entry


def component(name, version, ref, **details):
    return {"type": "library", "name": name, "version": version, "bom-ref": ref, **details}


def library_package(location):
    canonical = str(Path(location).resolve(strict=True))
    # Account for dpkg's pre-usrmerge paths and loader diversions in Debian.
    for path in (canonical, canonical.removeprefix("/usr"), location):
        result = subprocess.run(["dpkg-query", "-S", path], text=True, capture_output=True)
        owners = {line.split(": ", 1)[0] for line in result.stdout.splitlines()
                  if not line.startswith("diversion ")}
        if result.returncode == 0 and len(owners) == 1:
            return next(iter(owners))
    raise ValueError(f"no unique Debian package owns {location}")


def native_libraries(binary):
    os_release = dict(line.split("=", 1) for line in Path("/etc/os-release").read_text().splitlines()
                      if "=" in line)
    distro = os_release["ID"].strip('"')
    for line in run("ldd", binary).splitlines():
        print(f"{binary.name}: {line}", flush=True)
        if "linux-vdso.so" in line:
            continue
        location = next((part for part in line.split() if part.startswith("/")), None)
        if location is None:
            raise ValueError(f"unable to resolve a native dependency of {binary.name}: {line}")
        package = library_package(location)
        name, version, arch = run("dpkg-query", "-W",
                                  "-f=${Package}\t${Version}\t${Architecture}", package).split("\t")
        purl = f"pkg:deb/{distro}/{name}@{quote(version, safe='')}?arch={arch}"
        yield component(name, version, purl, purl=purl)


def include_native(bom, binary, rust_version):
    root = bom["metadata"]["component"]
    if (bom["bomFormat"], bom["specVersion"], root["name"]) != ("CycloneDX", "1.5", binary.name):
        raise ValueError(f"unexpected SBOM for {binary.name}")
    root["hashes"] = [{"alg": "SHA-256", "content": sha256(binary)}]
    dependencies = {item["ref"]: item for item in bom["dependencies"]}
    native = {item["bom-ref"]: item for item in native_libraries(binary)}
    rust_purl = f"pkg:generic/rust-std@{rust_version}"
    native[rust_purl] = component("rust-std", rust_version, rust_purl, purl=rust_purl)
    if binary.name == "dokslifernia-server":
        htmx = ROOT / "static/htmx.min.js"
        asset_docs = (htmx.parent / "README.md").read_text()
        version = re.search(r"upstream v([\d.]+) distribution", asset_docs).group(1)
        digest = sha256(htmx)
        if digest not in asset_docs:
            raise ValueError("embedded htmx digest differs from the reviewed asset")
        purl = f"pkg:npm/htmx.org@{version}"
        native[purl] = component("htmx.org", version, purl, purl=purl,
                                 hashes=[{"alg": "SHA-256", "content": digest}])
    for item in bom["components"]:
        if item["name"] == "openssl-src":
            # The crate is a build dependency whose compiled OpenSSL ships in the ELF.
            item["scope"] = "required"
            version = item["version"].split("+", 1)[1]
            purl = f"pkg:generic/openssl@{version}"
            native[purl] = component("OpenSSL", version, purl, purl=purl,
                                     cpe=f"cpe:2.3:a:openssl:openssl:{version}:*:*:*:*:*:*:*")
    bom["components"].extend(native.values())
    dependencies[root["bom-ref"]].setdefault("dependsOn", []).extend(sorted(native))
    return {item["bom-ref"] for item in bom["components"]} | {root["bom-ref"]}


def compiled_packages(build_log):
    compiled = set()
    linked = {}
    for line in build_log.read_text().splitlines():
        if not line.startswith("{"):
            continue
        message = json.loads(line)
        if message["reason"] == "compiler-artifact":
            compiled.add(message["package_id"])
        if message["reason"] == "build-script-executed" and message["linked_libs"]:
            linked[message["package_id"]] = message["linked_libs"]
    if not compiled:
        raise ValueError("missing Cargo compiler artifacts")
    return compiled, linked


def check_inventory(compiled, covered):
    missing = compiled - covered
    if missing:
        raise ValueError(f"compiled packages missing from SBOMs: {sorted(missing)}")


def validate_sbom(path):
    subprocess.run(["cyclonedx", "validate", "--input-file", path,
                    "--input-format", "json", "--input-version", "v1_5", "--fail-on-errors"],
                   check=True)


def copy_notices(packages, output):
    rows = ["# Third-party notices", "", "| Cargo package | Version | Declared license |",
            "| --- | --- | --- |"]
    for package in sorted(packages, key=lambda item: (item["name"], item["version"])):
        if package["source"] is None:
            continue
        name, version, license_id = package["name"], package["version"], package["license"]
        rows.append(f'| `{name}` | {version} | {license_id or "See upstream license file"} |')
        source = Path(package["manifest_path"]).parent
        declared = source / package["license_file"] if package["license_file"] else None
        for file in source.rglob("*"):
            if file.is_symlink() or not file.is_file():
                continue
            if file == declared or re.fullmatch(
                r"(license|licence|notice|copying|copyright)([._-].*)?", file.name, re.IGNORECASE
            ):
                target = output / "licenses" / f"{name}-{version}" / file.relative_to(source)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
    rows.extend(["", "Embedded htmx is covered by licenses/htmx-LICENSE.",
                 "Host libraries are identified in the SBOMs and supplied by the operating system."])
    (output / "THIRD-PARTY-NOTICES.md").write_text("\n".join(rows) + "\n")


def package(bin_dir, build_log, destination):
    sha = run("git", "rev-parse", "HEAD")
    rust = run("rustc", "-vV")
    if f"host: {TARGET}" not in rust.splitlines():
        raise ValueError(f"expected a native {TARGET} build")
    rust_version = rust.splitlines()[0].split()[1]
    lock = sha256(ROOT / "Cargo.lock")
    compiled, linked = compiled_packages(build_log)
    metadata = json.loads(run("cargo", "metadata", "--locked", "--format-version", "1",
                              "--filter-platform", TARGET))
    packages = {item["id"]: item for item in metadata["packages"]}
    if not compiled <= packages.keys():
        raise ValueError(f"build packages missing from locked metadata: {sorted(compiled - packages.keys())}")

    generator = run("cargo", "cyclonedx", "--version").rsplit(" ", 1)[-1]
    if generator != "0.5.10":
        raise ValueError(f"unexpected cargo-cyclonedx version: {generator}")
    sbom_paths = {
        binary: ROOT / "crates" / crate / f"{binary}_bin.cdx.json"
        for binary, crate in BINARIES.items()
    }
    if any(file.exists() for file in sbom_paths.values()):
        raise ValueError("remove prior generated SBOMs before packaging")
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "dokslifernia"
        for subdir in ("bin", "sbom", "licenses", "deploy"):
            (output / subdir).mkdir(parents=True)
        try:
            subprocess.run(["cargo", "cyclonedx", "--target", TARGET, "--describe", "binaries",
                            "--format", "json", "--spec-version", "1.5"], cwd=ROOT, check=True)
            if sha256(ROOT / "Cargo.lock") != lock:
                raise ValueError("SBOM generation changed Cargo.lock")
            covered = set()
            digests = {}
            versions = set()
            for binary, file in sbom_paths.items():
                executable = Path(shutil.copy2(bin_dir / binary, output / "bin"))
                bom = json.loads(file.read_text())
                covered.update(include_native(bom, executable, rust_version))
                versions.add(bom["metadata"]["component"]["version"])
                sbom = output / "sbom" / f"{binary}.cdx.json"
                json_file(sbom, bom)
                validate_sbom(sbom)
                digests[binary] = sha256(executable)
            check_inventory(compiled, covered)
            openssl = {lib for ref, libs in linked.items() if packages[ref]["name"] == "openssl-sys"
                       for lib in libs}
            if not {"static=ssl", "static=crypto"} <= openssl:
                raise ValueError("expected vendored static OpenSSL in the release")
            if not any(packages[ref]["name"] == "openssl-src" for ref in compiled):
                raise ValueError("vendored OpenSSL source is missing from the build inventory")
            version, = versions
        finally:
            for file in sbom_paths.values():
                file.unlink(missing_ok=True)
        copy_notices((packages[ref] for ref in compiled), output)
        for source, target in {
            "LICENSE": "LICENSE",
            "Cargo.lock": "Cargo.lock",
            "static/htmx-LICENSE": "licenses/htmx-LICENSE",
            "deploy/runtime-grants.sql": "deploy/runtime-grants.sql",
            "deploy/CANDIDATE_INSTALL.md": "INSTALL.md",
        }.items():
            shutil.copyfile(ROOT / source, output / target)
        rust_docs = Path(run("rustc", "--print", "sysroot")) / "share/doc/rust"
        rust_notices = output / "licenses/rust-std"
        rust_notices.mkdir()
        shutil.copyfile(rust_docs / "COPYRIGHT-library.html", rust_notices / "COPYRIGHT-library.html")
        shutil.copytree(rust_docs / "licenses", rust_notices / "licenses")
        json_file(output / "manifest.json", {
            "source_sha": sha, "version": version, "target": TARGET,
            "rustc": rust, "cargo_lock_sha256": lock, "sbom_generator": f"cargo-cyclonedx {generator}",
            "binary_sha256": digests,
        })
        json_file(destination / "native-linkage.json", linked)
        print(f"CycloneDX covers {len(compiled)} compiled Cargo packages and the resolved ELF libraries.")
        archive = destination / "dokslifernia-linux-x86_64.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(output, arcname=output.name, filter=archive_permissions)
        (destination / "SHA256SUMS").write_text(f"{sha256(archive)}  {archive.name}\n")


if __name__ == "__main__":
    package(*map(Path, sys.argv[1:]))
