[Русский](fix-report.md) | [English](fix-report.en.md)

# Alan Wake: camera technical report

Build: Steam, `Alan Wake - v1.07.33.72514`.

- Original `AlanWake.exe` SHA-256:
  `BA208225A94ECCFD7DE4452DFB4DF8CA9E60885840EDC76A22931416CDBE282E`
- Exe with baked `pos_x = 0.60`:
  `5F852132985B48FD4669D0F5BF96ED974666B6A751AD6BAEF8F205BF166EB7B7`
- Size: `3,031,040` bytes.

## 1. Symptom

With keyboard and mouse, Alan appears left of center, his back blocks the target,
especially while aiming. The camera feels shifted sideways.

## 2. Cause

`TailCamera` receives its target points from `Camera:High Pos`, `Camera:Mid Pos`,
and `Camera:Low Pos`. The `X` component sets the lateral offset (`0.75 m` in the
tested level). While aiming, the game changes these vectors: the camera moves from
~2.7 m to ~1.3 m and lowers the target, so Alan's back blocks the flashlight/aim
point.

Verified in a live game:

- `X = 0` — camera strictly behind Alan, target blocked;
- `X = 0.60` — camera shifts by ~0.55 m, target visible; confirmed by the owner;
- after releasing RMB the game resets `X`, so a persistent effect is needed
  (the tool) or a static patch.

## 3. Failed approach: `Camera:Angle`

The first attempt was zeroing `Camera:Angle`:

| Parameter | Address |
|---|---|
| property object | `0x6C13D8` |
| current value | `0x6C1470` |
| default | `7.0°` |
| CameraSet write | `0x443426` |
| update read | `0x444C76` |

The patch applied (live value `0.0`), but the view did not change: in this level
CameraSet already set `0`. A separate write of `45°` proved that the parameter
rotates the camera, but it has nothing to do with the lateral offset. The patch
was reverted.

## 4. Two layers

### 4.1 Tool

`tools/aw_camera_config.py`:

- finds/launches the game, `ai_sf_Win32.dll`, `AIManager`, and `TailCamera`;
- writes `pos_x` to `TailCamera+0x134/0x140/0x14C` and the globals
  `0x6C15C0/0x6C1680/0x6C1740` every 20 ms;
- moves the camera further out on the current shoulder side while RMB is held;
- hot-reloads `config/aw_camera.ini` (about once per second);
- does not modify game files;
- rescans the camera only if the object is lost.

### 4.2 Static patch

`tools/apply_patch.py` reads `pos_x` and `distance` from `config/aw_camera.ini`
and writes floats into `X` instructions (always) and `Z` instructions (when
`distance > 0`). The patch needs no process, but modifies `AlanWake.exe`.

| Purpose | VA | File offset | Original | Patched |
|---|---|---|---|---|
| Update High x | `0x444CCC` | `0x440CC` | `8B 15 C0 15 6C 00` | `BA <bits> 90` |
| Update Mid x | `0x444D2D` | `0x4412D` | `8B 0D 80 16 6C 00` | `B9 <bits> 90` |
| Update Low x | `0x444D96` | `0x44196` | `8B 0D 40 17 6C 00` | `B9 <bits> 90` |
| Init v1 High x | `0x4437C8` | `0x42BC8` | `A1 C0 15 6C 00` | `B8 <bits>` |
| Init v1 Mid x | `0x4437EB` | `0x42BEB` | `A1 80 16 6C 00` | `B8 <bits>` |
| Init v1 Low x | `0x44380E` | `0x42C0E` | `A1 40 17 6C 00` | `B8 <bits>` |
| Init v2 High x | `0x443CC2` | `0x430C2` | `8B 15 C0 15 6C 00` | `BA <bits> 90` |
| Init v2 Mid x | `0x443CE5` | `0x430E5` | `8B 15 80 16 6C 00` | `BA <bits> 90` |
| Init v2 Low x | `0x443D08` | `0x43108` | `8B 15 40 17 6C 00` | `BA <bits> 90` |

`<bits> = struct.pack('<f', pos_x)`; for `0.60` this is `9A 99 19 3F`.

The update sites change the `X` target every frame, so the value is held while
aiming. The init sites set it on the camera object at load time. The level's
original `Pos.x` (`0.75`) is no longer read for `X`.

`distance` uses 9 `Z` sites; `<zbits> = struct.pack('<f', -distance)`:

| Purpose | VA | File offset | Original | Patched |
|---|---|---|---|---|
| Update High z | `0x444CDA` | `0x440DA` | `8B 15 C8 15 6C 00` | `BA <zbits> 90` |
| Update Mid z | `0x444D40` | `0x44140` | `8B 0D 88 16 6C 00` | `B9 <zbits> 90` |
| Update Low z | `0x444DA9` | `0x441A9` | `8B 0D 48 17 6C 00` | `B9 <zbits> 90` |
| Init v1 High z | `0x4437DF` | `0x42BDF` | `8B 15 C8 15 6C 00` | `BA <zbits> 90` |
| Init v1 Mid z | `0x443802` | `0x42C02` | `8B 15 88 16 6C 00` | `BA <zbits> 90` |
| Init v1 Low z | `0x443825` | `0x42C25` | `8B 15 48 17 6C 00` | `BA <zbits> 90` |
| Init v2 High z | `0x443CD9` | `0x430D9` | `8B 0D C8 15 6C 00` | `B9 <zbits> 90` |
| Init v2 Mid z | `0x443CFC` | `0x430FC` | `8B 0D 88 16 6C 00` | `B9 <zbits> 90` |
| Init v2 Low z | `0x443D1F` | `0x4311F` | `8B 0D 48 17 6C 00` | `B9 <zbits> 90` |

## 5. Key addresses (for porting)

| What | Address/offset |
|---|---|
| `TailCamera` vtable | `0x635B44` |
| Camera position in object | `+0x28` |
| Yaw/offset | `+0x128` |
| High/Mid/Low Pos in object | `+0x134/+0x140/+0x14C` |
| High Pos globals | `0x6C15C0/0x6C15C4/0x6C15C8` |
| Mid Pos globals | `0x6C1680/0x6C1684/0x6C1688` |
| Low Pos globals | `0x6C1740/0x6C1744/0x6C1748` |
| CameraSet apply | `0x443370` |
| globals → object | `0x443794`, `0x443C94` |
| Camera update | `0x444930` |
| `AIManager` instance | `ai_sf_Win32.dll + 0x903E0` |
| AI camera pos / angle | `AIManager + 0x28` / `+0x440` |

## 6. Config and flow

`config/aw_camera.ini`:

- `pos_x = 0.60` — default;
- `aim_shift = 0.5` — extra lateral shift while RMB is held, meters;
- `distance = 0` — 0 = engine value; otherwise baked by the patcher;
- `interval_ms = 20`;
- `auto_launch = 1`.

Flow:

1. Start the game and `start_aw_camera.bat`; the tool applies `0.60`.
2. Change `pos_x` in the INI; hot-reload without restarting.
2a. You can play with the tool only; game files are unchanged.
3. Optional: `tools/apply_patch.py` bakes the current `pos_x` and `distance` into
   the exe. The tool is then optional; with it you can keep tuning.

## 7. Verification

```powershell
python tools/verify_patch.py "C:\path\to\AlanWake.exe"
```

Checks the 9 `X` sites, plus the 9 `Z` sites when `distance > 0`, and the baked
values from the INI. For `pos_x = 0.60` and `distance = 0` the reference SHA-256
is:
`5F852132985B48FD4669D0F5BF96ED974666B6A751AD6BAEF8F205BF166EB7B7`.

Patcher:

```powershell
python tools/apply_patch.py "C:\path\to\AlanWake.exe"
python tools/apply_patch.py "C:\path\to\AlanWake.exe" --revert
```

## 8. Test status

Verified:

- save loading;
- the tool with `0.60` shifts/centers the camera and holds the value while aiming;
- hot-reload `0.60 -> 0.55 -> 0.60` without restart;
- patcher `0.60 -> 0.50` updates the value; `--revert` restores the original;
- patcher `distance = 2.0 -> 3.5 -> 0` verified on an exe copy;
- confirmed by the copy owner.

Not yet verified:

- all episodes and DLC;
- vehicles (car/boat);
- cutscenes and scripted cameras;
- camera near walls/narrow passages;
- long sessions;
- different resolutions and FPS.

## 9. Porting to another build

See [`docs/porting-guide.en.md`](porting-guide.en.md) for the methodology and
tools. In short: locate `TailCamera` via RTTI/vtable, find the `Pos.x` globals,
run live measurements, find the global reads in update/init, replace them with an
immediate float, verify hashes, and run the test matrix.

## 10. Risks

- Addresses are tied to this build.
- Steam verify/updates revert the patch.
- The tool requires a running process; the patch does not.
- The patch changes composition; verify aiming/cutscenes/walls.
- The patch and the tool share one INI; `pos_x` outside `-1..1` or `distance`
  outside `0..20` is rejected.

## 11. History

1. `Camera:Angle` -> `0` — did not help, reverted.
2. Live `Pos.x` test: centering and the desired `0.60` confirmed.
3. Static patch `0` (center) — first working variant.
4. Tool + hot-reload + patcher using the INI value — current variant.
