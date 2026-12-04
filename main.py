"""Write the entry image for make.fun news-image-20261203.

Deterministic, stdlib only. Validates the bundled entry.png (PNG magic,
IHDR dimensions, size limit) and copies it byte-identical to
$MAKEFUN_OUTPUT_DIR/entry.png, then reads it back and verifies the copy
matches the source byte for byte.
"""

import hashlib
import os
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        print("MAKEFUN_OUTPUT_DIR is not set", file=sys.stderr)
        return 1

    with open(SOURCE, "rb") as f:
        data = f.read()

    if len(data) > MAX_BYTES:
        print(f"entry.png is {len(data)} bytes, over the 1 MiB limit", file=sys.stderr)
        return 1
    if data[:8] != PNG_MAGIC:
        print("entry.png is not a PNG file", file=sys.stderr)
        return 1
    # Parse IHDR (first chunk after the 8-byte magic).
    length, chunk_type = struct.unpack(">I4s", data[8:16])
    if chunk_type != b"IHDR" or length != 13:
        print("entry.png has no valid IHDR chunk", file=sys.stderr)
        return 1
    width, height = struct.unpack(">II", data[16:24])
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        print(f"entry.png is {width}x{height}, over the 1024x1024 limit", file=sys.stderr)
        return 1
    # A truncated PNG still passes the checks above, so require the file to
    # end with a well-formed IEND chunk (0-length chunk, "IEND", 4-byte CRC).
    if len(data) < 12 or data[-12:-8] != b"\x00\x00\x00\x00" or data[-8:-4] != b"IEND":
        print("entry.png is truncated: no IEND chunk at the end", file=sys.stderr)
        return 1

    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as f:
        f.write(data)

    with open(out_path, "rb") as f:
        written = f.read()
    if sha256(written) != sha256(data):
        print("verification failed: output differs from source", file=sys.stderr)
        return 1

    print(f"wrote {out_path} ({width}x{height}, {len(data)} bytes, sha256 {sha256(data)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
