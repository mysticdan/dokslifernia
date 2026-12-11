#!/usr/bin/env python3
"""Bounded parser and worker checks using only generated fixtures and loopback TLS."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import random
import resource
import secrets
import socket
import ssl
import subprocess
import tempfile
import time


def process_status(pid):
    return dict(line.split(":", 1) for line in Path(f"/proc/{pid}/status").read_text().splitlines())


def check_parser_controls(parser, image):
    subprocess.run([parser, "--self-check"], env={}, check=True, timeout=3)
    inherited_filters = int(process_status(os.getpid())["Seccomp_filters"])
    with open(os.devnull, "rb") as extra, subprocess.Popen(
        [parser], env={}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, pass_fds=(extra.fileno(),)
    ) as child:
        try:
            # Input remains blocked until the parser has installed its own filter.
            deadline = time.monotonic() + 3
            while int(process_status(child.pid)["Seccomp_filters"]) <= inherited_filters:
                assert child.poll() is None, "parser exited before installing its filter"
                assert time.monotonic() < deadline, "parser did not install its filter"
                time.sleep(0.01)
            status = process_status(child.pid)
            assert int(status["Seccomp"]) == 2 and int(status["NoNewPrivs"]) == 1
            descriptors = {entry.name for entry in Path(f"/proc/{child.pid}/fd").iterdir()}
            assert descriptors == {"0", "1", "2"}, descriptors
            limits = {
                resource.RLIMIT_AS: 512 * 1024 * 1024,
                resource.RLIMIT_CPU: 2,
                resource.RLIMIT_CORE: 0,
                resource.RLIMIT_FSIZE: 0,
                resource.RLIMIT_NOFILE: 16,
            }
            for kind, limit in limits.items():
                assert resource.prlimit(child.pid, kind) == (limit, limit), kind
            output, _ = child.communicate(input=image, timeout=3)
            assert child.returncode == 0, child.returncode
            assert json.loads(output)["sha256"] == hashlib.sha256(image).hexdigest()
        finally:
            if child.poll() is None:
                child.kill()
    print("Parser controls passed: syscall denials, added seccomp filter, no-new-privs, stdio and five limits")


def mutations(image, rng):
    yield from (image[:length] for length in (0, 1, 2, 4, 8, 16))
    for _ in range(16):
        position = rng.randrange(16, len(image))
        yield image[:position]
        flipped = image[position] ^ (1 << rng.randrange(8))
        yield image[:position] + bytes([flipped]) + image[position + 1:]
        yield image[:position] + rng.randbytes(4) + image[position:]


def check_parser_mutations(parser, fixtures):
    rng = random.Random(6306344)
    rejected = decoded = 0
    start = time.monotonic()
    for path in fixtures:
        image = path.read_bytes()
        for case, candidate in enumerate([image, *mutations(image, rng)]):
            child = subprocess.run([parser], input=candidate, env={}, capture_output=True, timeout=3)
            if child.returncode == 2:
                assert case != 0, f"original fixture rejected: {path.name}"
                assert not child.stdout and not child.stderr, (path.name, case)
                rejected += 1
            else:
                assert child.returncode == 0 and not child.stderr, (path.name, case, child.returncode)
                assert json.loads(child.stdout)["sha256"] == hashlib.sha256(candidate).hexdigest()
                decoded += 1
    assert decoded >= len(fixtures) and rejected > 0
    print(f"Parser cases passed: {decoded} decoded, {rejected} rejected, seed 6306344, "
          f"{time.monotonic() - start:.3f} s")


def tls_contexts(root):
    # Generate a fresh test CA and two leaves that differ in their IP identities.
    openssl = ["openssl", "req", "-new", "-newkey", "rsa:2048", "-nodes"]

    def generate(*args):
        subprocess.run(args, cwd=root, check=True, timeout=10, capture_output=True)

    generate(*openssl, "-x509", "-days", "1", "-subj", "/CN=Dokslifernia Fixture CA",
             "-addext", "basicConstraints=critical,CA:TRUE",
             "-addext", "keyUsage=critical,keyCertSign", "-keyout", "ca.key", "-out", "ca.pem")
    generate(*openssl, "-subj", "/CN=Dokslifernia Loopback Fixture",
             "-keyout", "leaf.key", "-out", "leaf.csr")
    contexts = []
    for serial, identity in enumerate(("127.0.0.1", "127.0.0.2"), start=1):
        (root / "leaf.ext").write_text(f"subjectAltName=IP:{identity}\nextendedKeyUsage=serverAuth\n")
        generate("openssl", "x509", "-req", "-in", "leaf.csr", "-CA", "ca.pem", "-CAkey", "ca.key",
                 "-set_serial", str(serial), "-days", "1", "-extfile", "leaf.ext", "-out", "leaf.pem")
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(root / "leaf.pem", root / "leaf.key")
        contexts.append(context)
    return contexts


def accept_claim(listener, context, token, response):
    with listener.accept()[0] as connection:
        connection.settimeout(5)
        with context.wrap_socket(connection, server_side=True) as tls, tls.makefile("rb") as request:
            assert request.readline(4096).split() == [b"POST", b"/internal/v1/claim", b"HTTP/1.1"]
            headers = http.client.parse_headers(request)
            assert headers.get_all("Authorization") == [f"Bearer {token}"], "worker bearer mismatch"
            tls.sendall(response)


def check_worker_tls(worker, parser, root):
    matching, mismatched = tls_contexts(root)
    token = secrets.token_hex(32)
    for context, use_ca, expected_alert in (
        (matching, True, None),
        (matching, False, "TLSV1_ALERT_UNKNOWN_CA"),
        (mismatched, True, "SSLV3_ALERT_BAD_CERTIFICATE"),
    ):
        with socket.create_server(("127.0.0.1", 0)) as listener:
            listener.settimeout(5)
            origin = f"https://127.0.0.1:{listener.getsockname()[1]}"
            env = {
                "DOKSLIFERNIA_INTERNAL_URL": origin,
                "DOKSLIFERNIA_PARSER": str(parser),
                "DOKSLIFERNIA_WORKER_TOKEN": token,
            }
            if use_ca:
                env["DOKSLIFERNIA_WORKER_CA"] = str(root / "ca.pem")
            with subprocess.Popen([worker], env=env, stdout=subprocess.DEVNULL) as child:
                try:
                    if expected_alert:
                        try:
                            accept_claim(listener, context, token, b"")
                        except ssl.SSLError as error:
                            assert error.reason == expected_alert, error
                        else:
                            raise AssertionError("invalid certificate reached the HTTP endpoint")
                    else:
                        accept_claim(listener, context, token,
                                     b"HTTP/1.1 307 Temporary Redirect\r\nLocation: /unexpected\r\n"
                                     b"Content-Length: 0\r\nConnection: close\r\n\r\n")
                        # The next request must be a normal poll, even on the same origin.
                        accept_claim(listener, context, token,
                                     b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n")
                    child.terminate()
                    assert child.wait(timeout=5) == 0, "worker did not shut down cleanly"
                finally:
                    if child.poll() is None:
                        child.kill()
    print("Worker TLS passed: trusted loopback, no redirect, unknown CA and hostname mismatch denied")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bin", type=Path, help="directory with built parser, worker and benchmark example")
    args = cli.parse_args()
    if not __debug__:
        cli.error("assertions must be enabled")
    binaries = args.bin.resolve(strict=True)
    parser = binaries / "dokslifernia-parser"
    with tempfile.TemporaryDirectory(prefix="dokslifernia-security-") as directory:
        root = Path(directory)
        fixtures = root / "fixtures"
        subprocess.run([binaries / "examples/benchmark", "prepare", fixtures, "100"],
                       env={}, check=True, timeout=30)
        png = fixtures / "images/0.png"
        check_parser_controls(parser, png.read_bytes())
        check_parser_mutations(parser, [png, fixtures / "queries/0.jpg"])
        check_worker_tls(binaries / "dokslifernia-worker", parser, root)


if __name__ == "__main__":
    main()
