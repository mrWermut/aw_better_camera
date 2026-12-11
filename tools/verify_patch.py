#!/usr/bin/env python3
"""Verify the aw_better_camera patch in AlanWake.exe."""

import hashlib
import sys
from pathlib import Path

EXPECTED_SIZE = 3_031_040
EXPECTED_SHA256 = "17A7E871864F44D32C1462DD34E4BD3634D67C4C9B7EAD73A8E467E82DFDD31D"

# (file_offset, patched_bytes)
SITES = [
    (0x4282F, "31 c0 90"),
    (0x42847, "31 c0 90"),
    (0x4285F, "31 c0 90"),
    (0x42BC8, "31 c0 90 90 90"),
    (0x42BEB, "31 c0 90 90 90"),
    (0x42C0E, "31 c0 90 90 90"),
    (0x430C2, "31 d2 90 90 90 90"),
    (0x430E5, "31 d2 90 90 90 90"),
    (0x43108, "31 d2 90 90 90 90"),
]


def main() -> int:
    default = Path("AlanWake.exe")
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default

    if not path.is_file():
        print(f"FAIL: file not found: {path}")
        return 1

    data = path.read_bytes()
    ok = True

    print(f"file: {path}")
    print(f"size: {len(data)}")

    if len(data) != EXPECTED_SIZE:
        print(f"FAIL: expected size {EXPECTED_SIZE}")
        ok = False

    digest = hashlib.sha256(data).hexdigest().upper()
    print(f"sha256: {digest}")
    if digest != EXPECTED_SHA256:
        print(f"FAIL: expected sha256 {EXPECTED_SHA256}")
        ok = False

    for offset, expected_hex in SITES:
        expected = bytes.fromhex(expected_hex)
        actual = data[offset : offset + len(expected)]
        if actual == expected:
            print(f"OK   0x{offset:06X}  {actual.hex(' ')}")
        else:
            print(f"FAIL 0x{offset:06X}  got {actual.hex(' ')}, expected {expected_hex}")
            ok = False

    print("RESULT:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
