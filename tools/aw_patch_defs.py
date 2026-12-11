#!/usr/bin/env python3
"""Patch definitions for Alan Wake build v1.07.33.72514."""

import hashlib
import struct

ORIGINAL_SHA256 = "BA208225A94ECCFD7DE4452DFB4DF8CA9E60885840EDC76A22931416CDBE282E"
EXPECTED_SIZE = 3_031_040
PATCHED_SHA256_060 = "5F852132985B48FD4669D0F5BF96ED974666B6A751AD6BAEF8F205BF166EB7B7"

OPCODES = {"edx6": 0xBA, "ecx6": 0xB9, "eax5": 0xB8}
LENGTHS = {"edx6": 6, "ecx6": 6, "eax5": 5}

POS_X_SITES = [
    {"name": "Update High x", "va": 0x444CCC, "offset": 0x440CC, "kind": "edx6", "original": "8b 15 c0 15 6c 00", "key": "pos_x"},
    {"name": "Update Mid x", "va": 0x444D2D, "offset": 0x4412D, "kind": "ecx6", "original": "8b 0d 80 16 6c 00", "key": "pos_x"},
    {"name": "Update Low x", "va": 0x444D96, "offset": 0x44196, "kind": "ecx6", "original": "8b 0d 40 17 6c 00", "key": "pos_x"},
    {"name": "Init v1 High x", "va": 0x4437C8, "offset": 0x42BC8, "kind": "eax5", "original": "a1 c0 15 6c 00", "key": "pos_x"},
    {"name": "Init v1 Mid x", "va": 0x4437EB, "offset": 0x42BEB, "kind": "eax5", "original": "a1 80 16 6c 00", "key": "pos_x"},
    {"name": "Init v1 Low x", "va": 0x44380E, "offset": 0x42C0E, "kind": "eax5", "original": "a1 40 17 6c 00", "key": "pos_x"},
    {"name": "Init v2 High x", "va": 0x443CC2, "offset": 0x430C2, "kind": "edx6", "original": "8b 15 c0 15 6c 00", "key": "pos_x"},
    {"name": "Init v2 Mid x", "va": 0x443CE5, "offset": 0x430E5, "kind": "edx6", "original": "8b 15 80 16 6c 00", "key": "pos_x"},
    {"name": "Init v2 Low x", "va": 0x443D08, "offset": 0x43108, "kind": "edx6", "original": "8b 15 40 17 6c 00", "key": "pos_x"},
]

DISTANCE_SITES = [
    {"name": "Update High z", "va": 0x444CDA, "offset": 0x440DA, "kind": "edx6", "original": "8b 15 c8 15 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Update Mid z", "va": 0x444D40, "offset": 0x44140, "kind": "ecx6", "original": "8b 0d 88 16 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Update Low z", "va": 0x444DA9, "offset": 0x441A9, "kind": "ecx6", "original": "8b 0d 48 17 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Init v1 High z", "va": 0x4437DF, "offset": 0x42BDF, "kind": "edx6", "original": "8b 15 c8 15 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Init v1 Mid z", "va": 0x443802, "offset": 0x42C02, "kind": "edx6", "original": "8b 15 88 16 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Init v1 Low z", "va": 0x443825, "offset": 0x42C25, "kind": "edx6", "original": "8b 15 48 17 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Init v2 High z", "va": 0x443CD9, "offset": 0x430D9, "kind": "ecx6", "original": "8b 0d c8 15 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Init v2 Mid z", "va": 0x443CFC, "offset": 0x430FC, "kind": "ecx6", "original": "8b 0d 88 16 6c 00", "key": "distance", "scale": -1.0},
    {"name": "Init v2 Low z", "va": 0x443D1F, "offset": 0x4311F, "kind": "ecx6", "original": "8b 0d 48 17 6c 00", "key": "distance", "scale": -1.0},
]

SITES = POS_X_SITES + DISTANCE_SITES


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def site_value(site: dict, values: dict) -> float:
    return float(values[site["key"]]) * site.get("scale", 1.0)


def site_bytes(site: dict, values: dict) -> bytes:
    kind = site["kind"]
    bits = struct.pack("<f", site_value(site, values))
    opcode = bytes([OPCODES[kind]])
    if kind == "eax5":
        return opcode + bits
    return opcode + bits + b"\x90"


def decode_site(data: bytes, site: dict) -> float:
    offset = site["offset"]
    kind = site["kind"]
    length = LENGTHS[kind]
    if len(data) < offset + length:
        raise ValueError(f"file too short for {site['name']}")
    chunk = data[offset : offset + length]
    if chunk[0] != OPCODES[kind]:
        raise ValueError(f"{site['name']}: unexpected opcode")
    if kind != "eax5" and chunk[5] != 0x90:
        raise ValueError(f"{site['name']}: unexpected padding")
    return struct.unpack("<f", chunk[1:5])[0]


def patched_value(data: bytes) -> float:
    values = [decode_site(data, site) for site in POS_X_SITES]
    if max(values) - min(values) > 1e-6:
        raise ValueError("patched sites contain different pos_x values")
    return values[0]


def distance_sites_state(data: bytes) -> str:
    states = set()
    for site in DISTANCE_SITES:
        original = bytes.fromhex(site["original"])
        actual = data[site["offset"] : site["offset"] + len(original)]
        if actual == original:
            states.add("original")
            continue
        try:
            decode_site(data, site)
        except ValueError:
            states.add("invalid")
        else:
            states.add("patched")
    if "invalid" in states:
        return "invalid"
    if len(states) == 1:
        return next(iter(states))
    return "mixed"


def patched_distance(data: bytes) -> float:
    values = [decode_site(data, site) for site in DISTANCE_SITES]
    if max(values) - min(values) > 1e-6:
        raise ValueError("patched sites contain different distance values")
    return -values[0]


def apply_to_original(data: bytes, values: dict) -> bytes:
    patched = bytearray(data)
    for site in POS_X_SITES:
        original = bytes.fromhex(site["original"])
        actual = bytes(patched[site["offset"] : site["offset"] + len(original)])
        if actual != original:
            raise ValueError(f"{site['name']}: unexpected original bytes")
        new = site_bytes(site, values)
        patched[site["offset"] : site["offset"] + len(new)] = new
    if values["distance"] > 0:
        for site in DISTANCE_SITES:
            original = bytes.fromhex(site["original"])
            actual = bytes(patched[site["offset"] : site["offset"] + len(original)])
            if actual != original:
                raise ValueError(f"{site['name']}: unexpected original bytes")
            new = site_bytes(site, values)
            patched[site["offset"] : site["offset"] + len(new)] = new
    return bytes(patched)


def update_patched(data: bytes, values: dict) -> bytes:
    patched_value(data)
    state = distance_sites_state(data)
    if state in ("invalid", "mixed"):
        raise ValueError(f"cannot update distance sites ({state})")
    patched = bytearray(data)
    for site in POS_X_SITES:
        new = site_bytes(site, values)
        patched[site["offset"] : site["offset"] + len(new)] = new
    if values["distance"] > 0:
        for site in DISTANCE_SITES:
            new = site_bytes(site, values)
            patched[site["offset"] : site["offset"] + len(new)] = new
    else:
        for site in DISTANCE_SITES:
            original = bytes.fromhex(site["original"])
            patched[site["offset"] : site["offset"] + len(original)] = original
    return bytes(patched)
