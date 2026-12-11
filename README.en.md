[Русский](README.md) | [English](README.en.md)

# aw_better_camera

A patch for **Alan Wake (2010, PC, Steam appid 108710)** that removes the lateral
over-the-shoulder camera offset. After the patch, Alan stands in the center of the
frame instead of to the left of the crosshair.

## Status

- Verified in-game: **yes**, the copy owner confirmed the camera is centered.
- Aiming: verified, with `pos_x = 0.60` Alan's back no longer blocks the target
  (while the tool from `tools/` is running).
- Final working setup: patched exe + `start_aw_camera.bat` with `pos_x = 0.60`;
  confirmed by the copy owner.
- Game build: Steam, `Alan Wake - v1.07.33.72514`.
- Public version: the game binary is **not included**; `tools/apply_patch.py`
  applies the changes to your own copy.
- Patched exe SHA-256 (verification): `17A7E871864F44D32C1462DD34E4BD3634D67C4C9B7EAD73A8E467E82DFDD31D`.
- Original exe SHA-256 (reference): `BA208225A94ECCFD7DE4452DFB4DF8CA9E60885840EDC76A22931416CDBE282E`.
- File size: `3,031,040` bytes.

## Documentation

- `docs/fix-report.md` — technical camera-fix report: root cause, addresses, patch.
- `docs/graphics-settings-fix.md` — graphics and performance report for modern
  PCs (GPU binding, quality presets, performance warning, crashes, DXVK).

## What the patch does

The `TailCamera` gets its target offset from the `Camera:High Pos`,
`Camera:Mid Pos`, and `Camera:Low Pos` parameters. The `X` component of these
vectors sets the lateral camera offset (`0.75 m` in the tested level), which places
Alan left of center.

The patch forces `X` to zero:

1. when a `CameraSet` is applied (the level no longer sets a lateral offset);
2. when the camera is initialized (`X = 0` is copied into the camera object).

The camera stays behind Alan, but without the lateral offset. Height, distance,
and other parameters are unchanged.

## Configurable offset (INI)

The game's own settings do not store the camera: `remote/config` and
`savegame.aws` contain no `Pos.x`; the values come from level CameraSets. The repo
therefore includes a companion tool that reads `config/aw_camera.ini` and applies
the offset at startup and during play.

- `config/aw_camera.ini`:
  - `pos_x = 0.00` — strict center;
  - `pos_x = 0.60` — slight shoulder offset, tested with aiming;
  - `pos_x = 0.75` — close to the original shoulder position.
- `start_aw_camera.bat` (or `python tools/aw_camera_config.py`) — finds or
  launches the game, locates the `TailCamera` object and keeps `pos_x` applied
  every 20 ms.
- Works in normal mode and while aiming. The game resets the offset after
  aiming/level load, so the tool re-applies it.
- The camera is rescanned only if the object is lost; short position mismatches
  while aiming no longer pause the offset.

Usage:

1. Edit `config/aw_camera.ini`.
2. Run `start_aw_camera.bat` (opens in a separate window).
3. Play. Keep the tool window open; close it / Ctrl+C to stop — the camera then
   returns to center (binary patch).

Without the tool, only the binary patch applies: the camera is strictly centered.
This is not a native game config, but an external companion.

## Installation

1. Close Alan Wake completely.
2. Locate the game folder: Steam → Alan Wake → Properties → Installed Files → Browse.
3. Apply the patcher to your own copy:
   ```powershell
   python tools/apply_patch.py "C:\path\to\AlanWake.exe"
   ```
   The patcher verifies the original SHA-256, creates `AlanWake.exe.bak`, and
   applies the 9-byte patch.
4. Launch the game and **load a save** — the camera is initialized on level load.

## Rollback

Any of the following:

- restore `AlanWake.exe.bak`;
- Steam → Properties → Installed Files → Verify integrity of game files;
- reinstall the game.

## Verification

```powershell
python tools/verify_patch.py "C:\path\to\AlanWake.exe"
```

The script checks the SHA-256 and all 9 patch signatures.

## Limitations

- This is a binary patch of `AlanWake.exe`, not a DLL/ASI plugin.
- Steam "Verify integrity" and game updates revert the patch.
- The patched exe is tied to this specific build; another build needs new addresses.
- The full test matrix has not been completed: vehicles, DLC, all cutscenes,
  long sessions, camera near walls.
- The patch changes the composition: the camera is no longer over-the-shoulder.
  Aiming and the overall camera feel may differ from the original.
- The configurable offset requires running `tools/aw_camera_config.py`; the game
  has no native camera config.

## Next steps

- ASI plugin instead of an exe patch (does not touch game files, survives updates).
- The configurable offset already exists via `config/aw_camera.ini`; next, move it
  into the ASI/INI path without an external Python process.
- On/off toggle.
- Signature scanning instead of hardcoded addresses.
- Full test matrix: episodes, vehicles, DLC, cutscenes, camera near walls.

## Legal

This repository **does not contain game files**. `tools/apply_patch.py` modifies
only your local copy of Alan Wake; use it with a legally purchased game. Do not
redistribute game assets. Steam and Remedy are not affiliated with this project.
