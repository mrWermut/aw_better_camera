#!/usr/bin/env python3
"""Apply the aw_better_camera patch to a local Alan Wake installation."""

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ORIGINAL_SHA256 = "BA208225A94ECCFD7DE4452DFB4DF8CA9E60885840EDC76A22931416CDBE282E"
PATCHED_SHA256 = "17A7E871864F44D32C1462DD34E4BD3634D67C4C9B7EAD73A8E467E82DFDD31D"
EXPECTED_SIZE = 3_031_040

# (file_offset, original_bytes, patched_bytes)
SITES = [
    (0x4282F, "8b 42 30", "31 c0 90"),
    (0x42847, "8b 42 3c", "31 c0 90"),
    (0x4285F, "8b 42 48", "31 c0 90"),
    (0x42BC8, "a1 c0 15 6c 00", "31 c0 90 90 90"),
    (0x42BEB, "a1 80 16 6c 00", "31 c0 90 90 90"),
    (0x42C0E, "a1 40 17 6c 00", "31 c0 90 90 90"),
    (0x430C2, "8b 15 c0 15 6c 00", "31 d2 90 90 90 90"),
    (0x430E5, "8b 15 80 16 6c 00", "31 d2 90 90 90 90"),
    (0x43108, "8b 15 40 17 6c 00", "31 d2 90 90 90 90"),
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def fail(message: str) -> int:
    print(f"ERROR: {message}")
    return 1


def apply_patch(path: Path) -> int:
    data = path.read_bytes()
    if len(data) != EXPECTED_SIZE:
        return fail(f"unexpected file size {len(data)}; expected {EXPECTED_SIZE}")

    current = sha256(data)
    if current == PATCHED_SHA256:
        print("Already patched.")
        return 0
    if current != ORIGINAL_SHA256:
        return fail("unknown AlanWake.exe build; patch was made for a different binary")

    backup = path.with_suffix(path.suffix + ".bak")
    if not backup.exists():
        shutil.copy2(path, backup)
        print(f"Backup created: {backup}")
    else:
        print(f"Backup already exists: {backup}")

    patched = bytearray(data)
    for offset, original_hex, patched_hex in SITES:
        original = bytes.fromhex(original_hex)
        new = bytes.fromhex(patched_hex)
        actual = bytes(patched[offset : offset + len(original)])
        if actual != original:
            return fail(f"unexpected bytes at 0x{offset:X}: {actual.hex(' ')}")
        patched[offset : offset + len(new)] = new

    path.write_bytes(patched)
    result = sha256(bytes(patched))
    if result != PATCHED_SHA256:
        return fail(f"patched file hash mismatch: {result}")
    print(f"Patched: {path}")
    print(f"SHA-256: {result}")
    return 0


def revert(path: Path) -> int:
    backup = path.with_suffix(path.suffix + ".bak")
    if not backup.exists():
        return fail(f"backup not found: {backup}")
    shutil.copy2(backup, path)
    current = sha256(path.read_bytes())
    if current != ORIGINAL_SHA256:
        return fail(f"restored file hash mismatch: {current}")
    print(f"Restored original: {path}")
    print(f"SHA-256: {current}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply the aw_better_camera patch")
    parser.add_argument("file", nargs="?", default="AlanWake.exe", help="path to AlanWake.exe")
    parser.add_argument("--revert", action="store_true", help="restore AlanWake.exe.bak")
    args = parser.parse_args()

    path = Path(args.file).resolve()
    if not path.is_file():
        return fail(f"file not found: {path}")
    return revert(path) if args.revert else apply_patch(path)


if __name__ == "__main__":
    raise SystemExit(main())
