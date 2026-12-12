#!/usr/bin/env python3
"""Measure one parser process on a generated RGB PNG without retaining the file."""
import binascii
import json
import os
import signal
import struct
import subprocess
import sys
import time
import zlib


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", binascii.crc32(kind + data)))


def fixture(width, height):
    header = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    encoder = zlib.compressobj()
    row = b"\x00" + b"\x3a\x68\x78" * width
    data = [encoder.compress(row) for _ in range(height)]
    data.append(encoder.flush())
    return b"\x89PNG\r\n\x1a\n" + header + chunk(b"IDAT", b"".join(data)) + chunk(b"IEND", b"")


def timed_out(_signum, _frame):
    raise TimeoutError("parser exceeded the 3-second wall deadline")


def main():
    parser = sys.argv[1]
    width, height = map(int, sys.argv[2:])
    assert 0 < width <= 8192 and 0 < height <= 8192 and width * height <= 20_000_000
    image = fixture(width, height)
    start = time.perf_counter()
    with subprocess.Popen(
        [parser], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    ) as process:
        signal.signal(signal.SIGALRM, timed_out)
        signal.alarm(3)
        try:
            try:
                process.stdin.write(image)
                process.stdin.close()
            except BrokenPipeError:
                pass
            _, status, usage = os.wait4(process.pid, 0)
        except TimeoutError:
            process.kill()
            _, status, usage = os.wait4(process.pid, 0)
        finally:
            signal.alarm(0)
        process.returncode = os.waitstatus_to_exitcode(status)
    elapsed = time.perf_counter() - start
    print(json.dumps({
        "width": width, "height": height, "compressed_bytes": len(image),
        "exit_code": process.returncode, "wall_ms": elapsed * 1000,
        "cpu_ms": (usage.ru_utime + usage.ru_stime) * 1000,
        "max_rss_kib_linux": usage.ru_maxrss,
    }, indent=2))
    if process.returncode:
        sys.exit(1)


if __name__ == "__main__":
    main()
