#!/usr/bin/env python3
"""Verify the baked camera offset in AlanWake.exe."""

import argparse
import sys
from pathlib import Path

import aw_config
import aw_patch_defs as patch


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the baked camera offset")
    parser.add_argument("file", nargs="?", default="AlanWake.exe", help="path to AlanWake.exe")
    parser.add_argument("--config", default=str(aw_config.default_config_path()))
    parser.add_argument("--pos-x", type=float)
    parser.add_argument("--distance", type=float)
    args = parser.parse_args()

    path = Path(args.file).resolve()
    if not path.is_file():
        print(f"FAIL: file not found: {path}")
        return 1

    try:
        config = aw_config.load_config(args.config)
        expected = args.pos_x if args.pos_x is not None else config["pos_x"]
        expected_distance = args.distance if args.distance is not None else config["distance"]
        if not (aw_config.POS_X_MIN <= expected <= aw_config.POS_X_MAX):
            raise ValueError(f"pos_x must be in [{aw_config.POS_X_MIN}, {aw_config.POS_X_MAX}]")
        if not (0.0 <= expected_distance <= aw_config.DISTANCE_MAX):
            raise ValueError(f"distance must be in [0, {aw_config.DISTANCE_MAX}]")
    except Exception as exc:
        print(f"FAIL: {exc}")
        return 1

    data = path.read_bytes()
    print(f"file: {path}")
    print(f"size: {len(data)}")
    print(f"sha256: {patch.sha256(data)}")

    if len(data) != patch.EXPECTED_SIZE:
        print(f"FAIL: expected size {patch.EXPECTED_SIZE}")
        return 1
    if patch.sha256(data) == patch.ORIGINAL_SHA256:
        print("FAIL: file is the original, not patched")
        return 1

    ok = True
    values = []
    for site in patch.POS_X_SITES:
        try:
            value = patch.decode_site(data, site)
        except ValueError as exc:
            print(f"FAIL 0x{site['offset']:06X} {site['name']}: {exc}")
            ok = False
            continue
        values.append(value)
        state = "OK" if abs(value - expected) < 1e-6 else "FAIL"
        if state == "FAIL":
            ok = False
        print(f"{state} 0x{site['offset']:06X} {site['name']:<16} {value:.3f}")

    if values and max(values) - min(values) > 1e-6:
        print("FAIL: sites contain different values")
        ok = False

    distance_state = patch.distance_sites_state(data)
    if expected_distance > 0:
        if distance_state == "patched":
            try:
                actual_distance = patch.patched_distance(data)
            except ValueError as exc:
                print(f"FAIL distance sites: {exc}")
                ok = False
            else:
                state = "OK" if abs(actual_distance - expected_distance) < 1e-6 else "FAIL"
                if state == "FAIL":
                    ok = False
                print(f"{state} distance sites {actual_distance:.3f}; expected {expected_distance:.3f}")
        else:
            print(f"FAIL distance sites are {distance_state}; expected patched")
            ok = False
    elif distance_state == "original":
        print("OK distance sites are engine default (not baked)")
    else:
        print(f"FAIL distance sites are {distance_state}; expected original")
        ok = False

    if values:
        print(f"baked pos_x: {values[0]:.3f}; expected {expected:.3f}")
    if expected_distance == 0 and abs(expected - 0.60) < 1e-6 and patch.sha256(data) != patch.PATCHED_SHA256_060:
        print(f"WARNING: expected SHA-256 {patch.PATCHED_SHA256_060} for 0.60")

    print("RESULT:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
