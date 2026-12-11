#!/usr/bin/env python3
"""Bake the configured camera offset into AlanWake.exe."""

import argparse
import shutil
import sys
from pathlib import Path

import aw_config
import aw_patch_defs as patch


def fail(message: str) -> int:
    print(f"ERROR: {message}")
    return 1


def backup_path(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".bak")


def create_original_backup(path: Path) -> bool:
    backup = backup_path(path)
    if backup.exists():
        if patch.sha256(backup.read_bytes()) != patch.ORIGINAL_SHA256:
            return False
        return True
    shutil.copy2(path, backup)
    print(f"Backup created: {backup}")
    return True


def check_backup(path: Path) -> None:
    backup = backup_path(path)
    if not backup.exists():
        print(f"WARNING: no original backup ({backup}); --revert will not work")
        return
    if patch.sha256(backup.read_bytes()) != patch.ORIGINAL_SHA256:
        print(f"WARNING: {backup} is not the original binary")


def revert(path: Path) -> int:
    backup = backup_path(path)
    if not backup.is_file():
        return fail(f"backup not found: {backup}")
    shutil.copy2(backup, path)
    current = patch.sha256(path.read_bytes())
    if current != patch.ORIGINAL_SHA256:
        return fail(f"restored file hash mismatch: {current}")
    print(f"Restored original: {path}")
    print(f"SHA-256: {current}")
    return 0


def apply(path: Path, pos_x: float) -> int:
    data = path.read_bytes()
    if len(data) != patch.EXPECTED_SIZE:
        return fail(f"unexpected file size {len(data)}; expected {patch.EXPECTED_SIZE}")

    current_hash = patch.sha256(data)
    if current_hash == patch.ORIGINAL_SHA256:
        if not create_original_backup(path):
            return fail("existing AlanWake.exe.bak is not the original; move it first")
        try:
            patched = patch.apply_to_original(data, pos_x)
        except ValueError as exc:
            return fail(str(exc))
        path.write_bytes(patched)
        result = patch.sha256(patched)
        print(f"Patched: {path}")
        print(f"Baked pos_x: {pos_x:.3f}")
        print(f"SHA-256: {result}")
        if abs(pos_x - 0.60) < 1e-6 and result != patch.PATCHED_SHA256_060:
            print(f"WARNING: expected {patch.PATCHED_SHA256_060} for 0.60")
        return 0

    try:
        current_value = patch.patched_value(data)
    except ValueError:
        return fail("file is neither the known original nor patched by this tool; restore AlanWake.exe.bak")

    if abs(current_value - pos_x) < 1e-6:
        print(f"Already patched with pos_x={current_value:.3f}")
        return 0

    check_backup(path)
    try:
        patched = patch.update_patched(data, pos_x)
    except ValueError as exc:
        return fail(str(exc))
    path.write_bytes(patched)
    result = patch.sha256(patched)
    print(f"Updated baked pos_x: {current_value:.3f} -> {pos_x:.3f}")
    print(f"SHA-256: {result}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Bake the camera offset into AlanWake.exe")
    parser.add_argument("file", nargs="?", default="AlanWake.exe", help="path to AlanWake.exe")
    parser.add_argument("--config", default=str(aw_config.default_config_path()))
    parser.add_argument("--pos-x", type=float)
    parser.add_argument("--revert", action="store_true")
    args = parser.parse_args()

    path = Path(args.file).resolve()
    if not path.is_file():
        return fail(f"file not found: {path}")
    if args.revert:
        return revert(path)

    try:
        pos_x = args.pos_x if args.pos_x is not None else aw_config.load_config(args.config)["pos_x"]
        if not (aw_config.POS_X_MIN <= pos_x <= aw_config.POS_X_MAX):
            raise ValueError(f"pos_x must be in [{aw_config.POS_X_MIN}, {aw_config.POS_X_MAX}]")
    except Exception as exc:
        return fail(str(exc))

    return apply(path, pos_x)


if __name__ == "__main__":
    raise SystemExit(main())
