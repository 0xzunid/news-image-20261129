#!/usr/bin/env python3
"""news-image-20261129 entrypoint.

Writes the bundled front-page image for Sunday 29 November 2026 to
$MAKEFUN_OUTPUT_DIR/entry.png. The image is shipped in this repository
as entry.png; this program copies its exact bytes after checking the
file is a whole, well-formed 1024x1024 PNG. No network, stdlib only.
"""
import hashlib
import os
import struct
import sys
import zlib

EXPECTED_SHA256 = "f402c51614f6818d3b779e6bde10c7159e0b46198571fa14728b73a6840b90bf"
EXPECTED_SIZE = 144368
MAX_BYTES = 1048576
SIDE = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def check_png(data):
    """Check the bytes are one whole 1024x1024 PNG, chunk by chunk."""
    if len(data) > MAX_BYTES:
        fail(f"image is {len(data)} bytes, over the 1 MiB cap")
    if len(data) < 8 or data[:8] != PNG_MAGIC:
        fail("not a PNG (bad magic bytes)")
    pos = 8
    saw_ihdr = False
    saw_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(data):
            fail(f"chunk {kind!r} runs past the end of the file")
        payload = data[pos + 8:pos + 8 + length]
        stored_crc = struct.unpack(">I", data[pos + 8 + length:end])[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != stored_crc:
            fail(f"chunk {kind!r} has a bad CRC")
        if kind == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
            if (width, height) != (SIDE, SIDE):
                fail(f"IHDR is {width}x{height}, expected {SIDE}x{SIDE}")
            saw_ihdr = True
        if kind == b"IEND":
            saw_iend = True
            if end != len(data):
                fail("bytes follow the IEND chunk")
            break
        pos = end
    if not saw_ihdr:
        fail("no IHDR chunk")
    if not saw_iend:
        fail("no IEND chunk")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    try:
        with open(source, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        fail(f"cannot read bundled entry.png: {exc}")

    if len(data) != EXPECTED_SIZE:
        fail(f"bundled entry.png is {len(data)} bytes, expected {EXPECTED_SIZE}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        fail(f"bundled entry.png sha256 {digest} does not match the pinned value")
    check_png(data)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    try:
        with open(target, "wb") as handle:
            handle.write(data)
    except OSError as exc:
        fail(f"cannot write {target}: {exc}")

    try:
        with open(target, "rb") as handle:
            placed = handle.read()
    except OSError as exc:
        fail(f"cannot re-read {target}: {exc}")
    if placed != data:
        fail("placed copy differs from the bundled image")
    if len(placed) > MAX_BYTES:
        fail(f"placed copy is {len(placed)} bytes, over the 1 MiB cap")
    check_png(placed)
    print(f"wrote {target} ({len(placed)} bytes, sha256 {digest})")


if __name__ == "__main__":
    main()
