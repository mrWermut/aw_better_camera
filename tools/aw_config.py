#!/usr/bin/env python3
"""Shared INI parser for the camera tools."""

from pathlib import Path

DEFAULTS = {
    "pos_x": 0.60,
    "aim_shift": 0.5,
    "distance": 0.0,
    "height": 0.0,
    "pitch": 0.0,
    "interval_ms": 20,
    "auto_launch": 1,
}

POS_X_MIN = -1.0
POS_X_MAX = 1.0
AIM_SHIFT_MAX = 2.0
DISTANCE_MAX = 20.0
HEIGHT_MIN = -5.0
HEIGHT_MAX = 10.0
PITCH_MIN = -45.0
PITCH_MAX = 45.0
INTERVAL_MIN = 10
INTERVAL_MAX = 1000


def default_config_path() -> Path:
    return Path(__file__).resolve().parent.parent / "config" / "aw_camera.ini"


def load_config(path=None) -> dict:
    config_path = Path(path) if path else default_config_path()
    values = dict(DEFAULTS)

    if config_path.is_file():
        with open(config_path, "r", encoding="utf-8-sig") as handle:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip().lower()
                value = value.strip()
                if key in values:
                    values[key] = value

    try:
        pos_x = float(values["pos_x"])
        aim_shift = float(values["aim_shift"])
        distance = float(values["distance"])
        height = float(values["height"])
        pitch = float(values["pitch"])
        interval_ms = int(values["interval_ms"])
        auto_launch = int(values["auto_launch"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid config value in {config_path}: {exc}") from exc

    if not (POS_X_MIN <= pos_x <= POS_X_MAX):
        raise ValueError(f"pos_x must be in [{POS_X_MIN}, {POS_X_MAX}], got {pos_x}")
    if not (0.0 <= aim_shift <= AIM_SHIFT_MAX):
        raise ValueError(f"aim_shift must be in [0, {AIM_SHIFT_MAX}], got {aim_shift}")
    if not (0.0 <= distance <= DISTANCE_MAX):
        raise ValueError(f"distance must be in [0, {DISTANCE_MAX}], got {distance}")
    if not (HEIGHT_MIN <= height <= HEIGHT_MAX):
        raise ValueError(f"height must be in [{HEIGHT_MIN}, {HEIGHT_MAX}], got {height}")
    if not (PITCH_MIN <= pitch <= PITCH_MAX):
        raise ValueError(f"pitch must be in [{PITCH_MIN}, {PITCH_MAX}], got {pitch}")
    if not (INTERVAL_MIN <= interval_ms <= INTERVAL_MAX):
        raise ValueError(f"interval_ms must be in [{INTERVAL_MIN}, {INTERVAL_MAX}], got {interval_ms}")
    if auto_launch not in (0, 1):
        raise ValueError(f"auto_launch must be 0 or 1, got {auto_launch}")

    return {
        "pos_x": pos_x,
        "aim_shift": aim_shift,
        "distance": distance,
        "height": height,
        "pitch": pitch,
        "interval_ms": interval_ms,
        "auto_launch": auto_launch,
        "path": str(config_path),
    }
