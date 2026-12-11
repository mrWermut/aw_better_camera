#!/usr/bin/env python3
"""Apply a configurable Alan Wake camera lateral offset from an INI file."""

import argparse
import ctypes
import ctypes.wintypes as wt
import math
import os
import re
import struct
import subprocess
import sys
import time

from aw_config import default_config_path, load_config

EXE_NAME = "AlanWake.exe"
AI_MODULE = "ai_sf_win32.dll"
CAMERA_VTABLE = 0x635B44
AI_MANAGER_PTR = 0x903E0
CAMERA_POS = 0x28
POS_X_FIELDS = (0x134, 0x140, 0x14C)
POS_X_GLOBALS = (0x6C15C0, 0x6C1680, 0x6C1740)

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, wt.LPCVOID, wt.LPVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, wt.LPVOID, wt.LPCVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
k32.GetExitCodeProcess.restype = wt.BOOL


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wt.DWORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wt.DWORD),
        ("Protect", wt.DWORD),
        ("Type", wt.DWORD),
    ]


class MODULEENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("th32ModuleID", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("GlblcntUsage", wt.DWORD),
        ("ProccntUsage", wt.DWORD),
        ("modBaseAddr", ctypes.c_void_p),
        ("modBaseSize", wt.DWORD),
        ("hModule", wt.HMODULE),
        ("szModule", ctypes.c_char * 256),
        ("szExePath", ctypes.c_char * 260),
    ]


def log(*args):
    print(*args, flush=True)


def find_pid():
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {EXE_NAME}", "/FO", "CSV"],
            capture_output=True,
        ).stdout.decode("cp866", "ignore")
    except OSError:
        return None
    m = re.search(r'"' + re.escape(EXE_NAME) + r'","(\d+)"', out, re.I)
    return int(m.group(1)) if m else None


def open_process(pid):
    access = (
        PROCESS_QUERY_INFORMATION
        | PROCESS_VM_READ
        | PROCESS_VM_WRITE
        | PROCESS_VM_OPERATION
    )
    return k32.OpenProcess(access, False, pid)


def read_mem(handle, address, size, partial=False):
    buf = ctypes.create_string_buffer(size)
    read = ctypes.c_size_t()
    if not k32.ReadProcessMemory(handle, ctypes.c_void_p(address), buf, size, ctypes.byref(read)):
        return None
    if read.value == 0:
        return None
    if not partial and read.value < size:
        return None
    return buf.raw[: read.value]


def write_float(handle, address, value):
    data = struct.pack("<f", float(value))
    buf = ctypes.create_string_buffer(data, 4)
    written = ctypes.c_size_t()
    return bool(k32.WriteProcessMemory(handle, ctypes.c_void_p(address), buf, 4, ctypes.byref(written)))


def module_bases(pid):
    snapshot = k32.CreateToolhelp32Snapshot(0x18, pid)
    entry = MODULEENTRY32()
    entry.dwSize = ctypes.sizeof(MODULEENTRY32)
    bases = {}
    if k32.Module32First(snapshot, ctypes.byref(entry)):
        while True:
            name = entry.szModule.decode("latin1", "ignore").lower()
            bases[name] = entry.modBaseAddr or 0
            if not k32.Module32Next(snapshot, ctypes.byref(entry)):
                break
    k32.CloseHandle(snapshot)
    return bases


def get_ai_manager(handle, bases):
    base = bases.get(AI_MODULE.lower())
    data = read_mem(handle, base + AI_MANAGER_PTR, 4) if base else None
    return struct.unpack("<I", data)[0] if data else 0


def get_ai_camera_pos(handle, ai_manager):
    data = read_mem(handle, ai_manager + 0x28, 12)
    return struct.unpack("<3f", data) if data else None


def camera_vtable_valid(handle, address):
    data = read_mem(handle, address, 4)
    return bool(data and struct.unpack("<I", data)[0] == CAMERA_VTABLE)


def camera_is_valid(handle, address, target_pos):
    data = read_mem(handle, address, 4)
    if not data or struct.unpack("<I", data)[0] != CAMERA_VTABLE:
        return False
    pos = read_mem(handle, address + CAMERA_POS, 12)
    if not pos:
        return False
    pos = struct.unpack("<3f", pos)
    if target_pos is None:
        return True
    return math.dist(pos, target_pos) < 1.5


def find_camera(handle, target_pos, cached=None):
    if cached and camera_is_valid(handle, cached, target_pos):
        return cached

    pattern = struct.pack("<I", CAMERA_VTABLE)
    found = []
    address = 0
    scanned = 0
    limit = 1200 * 1024 * 1024
    while address < 0x7FFF0000 and scanned < limit:
        mbi = MEMORY_BASIC_INFORMATION()
        if not k32.VirtualQueryEx(handle, ctypes.c_void_p(address), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or 0
        size = mbi.RegionSize or 0
        if mbi.State == 0x1000 and (mbi.Protect & 0xEE) and 0 < size < 0x4000000:
            data = read_mem(handle, base, size, partial=True)
            if data:
                scanned += len(data)
                offset = 0
                while True:
                    i = data.find(pattern, offset)
                    if i < 0:
                        break
                    if i % 4 == 0:
                        found.append(base + i)
                    offset = i + 1
        address = base + size

    best = None
    for candidate in found:
        if not camera_is_valid(handle, candidate, target_pos):
            continue
        pos = struct.unpack("<3f", read_mem(handle, candidate + CAMERA_POS, 12))
        dist = math.dist(pos, target_pos) if target_pos else 0.0
        if best is None or dist < best[0]:
            best = (dist, candidate)
    return best[1] if best else None


def apply_offset(handle, camera, pos_x):
    for offset in POS_X_FIELDS:
        write_float(handle, camera + offset, pos_x)
    for address in POS_X_GLOBALS:
        write_float(handle, address, pos_x)


def wait_for_process(auto_launch):
    pid = find_pid()
    if pid:
        return pid
    if auto_launch:
        log("game not running, opening steam://rungameid/108710")
        os.startfile("steam://rungameid/108710")
    else:
        log(f"waiting for {EXE_NAME}...")
    while True:
        time.sleep(1.0)
        pid = find_pid()
        if pid:
            return pid


def run(config_path, once=False):
    try:
        config = load_config(config_path)
    except Exception as exc:
        log("config error:", exc)
        return 1
    pos_x = config["pos_x"]
    interval = config["interval_ms"] / 1000.0
    log(f"config: pos_x={pos_x:.2f} interval_ms={config['interval_ms']}")
    last_config_check = 0.0
    try:
        last_config_mtime = os.path.getmtime(config_path)
    except OSError:
        last_config_mtime = None

    pid = wait_for_process(config["auto_launch"])
    log(f"process: {pid}")
    handle = open_process(pid)
    if not handle:
        log("OpenProcess failed")
        return 1

    camera = None
    last_rescan = 0.0
    bases = module_bases(pid)
    last_bases = time.time()
    while True:
        exit_code = wt.DWORD()
        if k32.GetExitCodeProcess(handle, ctypes.byref(exit_code)) and exit_code.value != 259:
            log("game exited")
            return 0

        now = time.time()
        if now - last_config_check >= 1.0:
            last_config_check = now
            try:
                config_mtime = os.path.getmtime(config_path)
            except OSError:
                config_mtime = None
            if config_mtime != last_config_mtime:
                last_config_mtime = config_mtime
                try:
                    new_config = load_config(config_path)
                    new_pos_x = new_config["pos_x"]
                    new_interval = new_config["interval_ms"] / 1000.0
                    if abs(new_pos_x - pos_x) > 1e-6:
                        log(f"config reload: pos_x {pos_x:.3f} -> {new_pos_x:.3f}")
                    pos_x = new_pos_x
                    interval = new_interval
                except Exception as exc:
                    log("config reload failed:", exc)
        if now - last_bases > 5.0:
            bases = module_bases(pid)
            last_bases = now
        ai_manager = get_ai_manager(handle, bases)
        target_pos = get_ai_camera_pos(handle, ai_manager) if ai_manager else None

        if camera is not None and not camera_vtable_valid(handle, camera):
            log("camera object lost, rescanning")
            camera = None

        if camera is None and now - last_rescan > 2.0:
            new_camera = find_camera(handle, target_pos, None)
            last_rescan = now
            if new_camera:
                camera = new_camera
                log(f"camera: 0x{camera:X}")

        if camera:
            apply_offset(handle, camera, pos_x)
            if once:
                log(f"applied pos_x={pos_x:.2f} to camera 0x{camera:X}")
                return 0

        if once and camera is None:
            log("camera not found")
            return 2

        time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(description="Alan Wake configurable camera offset")
    parser.add_argument("--config", default=str(default_config_path()))
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        return run(os.path.abspath(args.config), args.once)
    except KeyboardInterrupt:
        log("stopped")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
