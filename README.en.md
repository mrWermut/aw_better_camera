[Русский](README.md) | [English](README.en.md)

# aw_better_camera

A patch and companion tool for **Alan Wake (2010, PC, Steam appid 108710)** that
remove the lateral over-the-shoulder camera offset. The camera stays behind Alan,
but the offset becomes configurable: from strict center to a slight shoulder view.

Two independent approaches:

- **tool** — edits the running game's memory, does not touch the exe, configured by INI;
- **exe patch** — bakes the selected value into `AlanWake.exe`, works without the
  tool, but modifies the game file.

## Status

- Verified in-game: **yes**, confirmed by the copy owner.
- Aiming: with `pos_x = 0.60` Alan's back no longer blocks the target.
- Working setup: the tool with `pos_x = 0.60`; the value can optionally be baked
  into the exe by the patcher.
- Build: Steam, `Alan Wake - v1.07.33.72514`.
- Public version: the game binary is **not included**.
- Original SHA-256: `BA208225A94ECCFD7DE4452DFB4DF8CA9E60885840EDC76A22931416CDBE282E`.
- SHA-256 of the exe with baked `0.60`:
  `5F852132985B48FD4669D0F5BF96ED974666B6A751AD6BAEF8F205BF166EB7B7`.
- Exe size: `3,031,040` bytes.

## Documentation

- `docs/fix-report.en.md` — camera technical report, addresses, and patch
  ([Русский](docs/fix-report.md)).
- `docs/porting-guide.en.md` — how to reproduce the fix for another build
  ([Русский](docs/porting-guide.md)).
- `docs/graphics-settings-fix.en.md` — graphics and performance on a modern PC
  ([Русский](docs/graphics-settings-fix.md)).

## Quick start

1. Start the game and `start_aw_camera.bat`. Default: `pos_x = 0.60`.
2. Play and tune `pos_x` in `config/aw_camera.ini`. The tool hot-reloads the file
   about once per second; no restart needed.
2a. You can keep playing with the tool only — the exe is unchanged.
3. Optional: run `python tools/apply_patch.py "C:\path\to\AlanWake.exe"`.
   The patcher reads the same `config/aw_camera.ini` and bakes `pos_x` into the
   exe. After that the tool is optional: without it the game uses the baked
   value; with it you can keep tuning.

## Multi-monitor

`Shift+Win+Arrow` does not move the game because Alan Wake runs in exclusive
fullscreen; Windows shortcuts do not work for that window.

The game has no monitor selector in its settings: only resolution and
Windowed/Fullscreen. It creates the D3D9 device on the Windows primary monitor.

`start_aw_on_monitor.bat`:

- finds the non-primary monitor (or accepts `-TargetDevice "\\.\DISPLAY5"`);
- temporarily makes it primary;
- launches the game through Steam;
- restores the original primary after the game exits.

Dry run and display-switch test:

```powershell
powershell -ExecutionPolicy Bypass -File tools\launch_on_monitor.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File tools\launch_on_monitor.ps1 -Test
```

If the game still opens on the laptop: set the external monitor as primary
manually (Settings → Display), or launch with `-window`, move the window with
`Shift+Win+Arrow`, then use borderless/fullscreen.

## What it does

### Tool

`tools/aw_camera_config.py`:

- finds or launches the game;
- finds `ai_sf_Win32.dll`, `AIManager`, and the `TailCamera` object
  (vtable `0x635B44`);
- writes `pos_x` to `TailCamera+0x134/0x140/0x14C` and to the globals
  `0x6C15C0/0x6C1680/0x6C1740` every 20 ms;
- writes `aim_pos_x` instead of `pos_x` while the right mouse button is held;
- optionally controls `distance`/`height` (camera position) and `pitch`
  (view matrix);
- works in normal mode and while aiming;
- hot-reloads `config/aw_camera.ini`;
- does not modify game files.

The game resets the offset after aiming/level load, so the tool re-applies it.
The camera is rescanned only if the object is lost.

### Static patch

`tools/apply_patch.py` reads `pos_x` from `config/aw_camera.ini` and writes the
float directly into 9 `AlanWake.exe` instructions:

- 3 camera-update instructions set the `X` target every frame;
- 6 camera-init instructions set `X` on the camera object immediately.

The level's original `Pos.x` (`0.75`) is no longer used for `X`. The patch adds
no DLL and needs no running process. `--revert` restores the original from
`AlanWake.exe.bak`.

The patcher bakes **only `pos_x`**. `aim_pos_x`, `distance`, `height`, and
`pitch` are runtime-only (tool); they are not baked into the exe.

## Tool vs patch

| | Tool | Exe patch |
|---|---|---|
| Modifies game files | no | yes, `AlanWake.exe` |
| Needs a running process | yes | no |
| Configuration | `config/aw_camera.ini`, hot-reload | `pos_x` baked from INI |
| Value | `pos_x`, `aim_pos_x`, `distance`, `height`, `pitch` | `pos_x` only |
| Rollback | close the tool | `--revert` / Steam verify / `.bak` |
| Steam verify | unaffected | reverts the patch |
| Game update | addresses may change | addresses may change |

## Static patch table

Build `v1.07.33.72514`, `AlanWake.exe`, PE32, ImageBase `0x400000`.
`<bits> = struct.pack('<f', pos_x)`; for `0.60` this is `9A 99 19 3F`.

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

## Config

`config/aw_camera.ini`:

```ini
pos_x = 0.60
aim_pos_x = 0.60
distance = 0
height = 0
pitch = 0
interval_ms = 20
auto_launch = 1
```

- `0.00` — strict center;
- `0.60` — slight shoulder offset, tested with aiming;
- `0.75` — close to the original shoulder position.
- `aim_pos_x` — offset while the right mouse button is held; `0.00` = center,
  `0.60` = same as `pos_x`.
- `distance` — 0 = engine value; otherwise absolute meters from the player.
- `height` — 0 = engine value; otherwise absolute camera height above the player.
- `pitch` — 0 = engine value; otherwise an extra view pitch in degrees
  (positive looks up). Experimental.
- `interval_ms` — how often the tool re-applies the value (20 ms by default).
- `auto_launch` — open the game through Steam if it is not running.

| Option | 0 | Range | Layer |
|---|---|---|---|
| `pos_x` | center | `-1.0..1.0` | tool + patch |
| `aim_pos_x` | center | `-1.0..1.0` | tool only |
| `distance` | engine value | `0..20` m | tool only |
| `height` | engine value | `-5..10` m | tool only |
| `pitch` | engine value | `-45..45°` | tool only |

`distance`/`height` override the camera position every frame, so the engine's
aim-zoom while aiming is overridden too. Keep them `0` to preserve the original
aim zoom.

## Installation

### Option A: tool only

1. Edit `config/aw_camera.ini`.
2. Run `start_aw_camera.bat` (opens in a separate window).
3. Play. Keep the tool window open; close it / Ctrl+C to stop — the camera then
   returns to the original behavior.

### Option B: exe patch (optional)

1. Close Alan Wake completely.
2. Apply the patcher to your own copy:
   ```powershell
   python tools/apply_patch.py "C:\path\to\AlanWake.exe"
   ```
   The patcher verifies the original SHA-256, creates `AlanWake.exe.bak`, and
   bakes `pos_x` from `config/aw_camera.ini`.
3. If the exe is already patched by this tool, running it again updates the baked
   value.
4. Launch the game and load a save.

## Verification

```powershell
python tools/verify_patch.py "C:\path\to\AlanWake.exe"
```

The script reads `config/aw_camera.ini` and checks all 9 sites and the baked
value. For `0.60` the reference SHA-256 is:
`5F852132985B48FD4669D0F5BF96ED974666B6A751AD6BAEF8F205BF166EB7B7`.

## Porting to another build

The full methodology and all tables are in
[`docs/porting-guide.en.md`](docs/porting-guide.en.md). It explains how to use AI plus
pefile, capstone, and x32dbg to locate the camera, globals, update/init
functions, and build the same patch for another build.

## Limitations

- Addresses are tied to `v1.07.33.72514`; another build needs a port using
  `docs/porting-guide.en.md`.
- Steam "Verify integrity" and game updates revert the exe patch.
- The tool is required for live tuning; without it, the patch uses the baked value.
- `distance`, `height`, `pitch` work only through the tool; the patcher bakes
  only `pos_x`.
- `pitch` is experimental: it rotates the view matrix and may affect aiming/cutscenes.
- The full test matrix is not complete: vehicles, DLC, all cutscenes, walls,
  long sessions.
- The patch changes composition: the camera is no longer strictly over-the-shoulder.

## Legal

This repository **does not contain game files**. `tools/apply_patch.py` and the
tool work only with your local Alan Wake copy. Use them with a legally purchased
game. Do not redistribute game assets. Steam and Remedy are not affiliated with
this project.
