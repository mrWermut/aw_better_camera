[Русский](graphics-settings-fix.md) | [English](graphics-settings-fix.en.md)

# Alan Wake — low-quality fix and performance warning plan

## Summary

Hardware: a laptop with discrete NVIDIA graphics and integrated Intel Iris Xe,
16 GB RAM. The game is from 2010 (32-bit, Steam, appid 108710). The problem is not
raw performance but GPU auto-detection and engine behavior on hybrid graphics.

## Diagnosis

- Two GPUs are active: discrete NVIDIA and integrated Intel Iris Xe.
- There is no per-application GPU binding in the registry:
  `HKCU\Software\Microsoft\DirectX\UserGpuPreferences` does not exist. On Optimus
  laptops, the old D3D9 engine often starts on the integrated Intel Iris Xe.
- The game picks its initial quality from a performance benchmark. `AlanWake.exe`
  contains the strings `Intro video performance: %i`,
  `Initial settings: LOW/MEDIUM/HIGH %d`, and `LOW_PERFORMANCE_WARNING`. On a weak
  GPU the benchmark returns a low result, so the warning appears and the low preset
  is selected.
- The engine checks video memory (`Video memory for x86`, `insufficient memory`).
  Intel Iris Xe exposes about 1 GB; the RTX has more, so quality is capped.
- Crash dumps exist: `<Documents>\Remedy\AlanWake\<crash>.dmp` — access violation
  `0xC0000005` in `rl_sf_Win32.dll+0x19AE0` (read at `0x78762D0`). Two other dumps
  are empty stubs.
- Resolution is correct: `<Documents>\Remedy\AlanWake\resolution.xml` —
  1920x1080, fullscreen.
- The maximum in-game preset is **High** (no Ultra), plus the **Advanced** menu:
  shadow quality, SSAO, volumetric light, god rays, backdrop, SSAA, FXAA.

## Plan

1. Bind `AlanWake.exe` to the discrete NVIDIA GPU at the OS level: set
   `GpuPreference=2;` (High performance) for the full path
   `<game folder>\AlanWake.exe` under
   `HKCU\Software\Microsoft\DirectX\UserGpuPreferences`.
2. Additionally (manually, if step 1 is not enough): NVIDIA Control Panel →
   Manage 3D settings → Program Settings → Alan Wake → High-performance NVIDIA
   processor.
3. Start the game, dismiss the warning. Settings → Graphics:
   **Overall Quality = High**, then **Advanced**: all sliders to maximum.
4. If the warning or cap remains — Steam launch options: `-novsync`
   (optionally also `-gpucount=1`). These are real engine options.
5. If crashes repeat — Steam → Verify integrity of game files.
   For low FPS — DXVK (removes the frame cap, a known fix for this game).
6. In NVIDIA Control Panel, set anisotropic filtering to Application-controlled
   (otherwise the darkness effect breaks and textures flicker).

## Risks and rollback

- Changes are only under `HKCU` and are reversible: deleting the value or the
  whole `UserGpuPreferences` branch restores the default behavior.
- Game config files (`config`, `resolution.xml`) are not modified.

## Work report

Date: 2026-12-11.

### What changed

- Created the registry key `HKCU\Software\Microsoft\DirectX\UserGpuPreferences`.
- Added a string value:
  - Name: `<game folder>\AlanWake.exe`
  - Type: `REG_SZ`
  - Data: `GpuPreference=2;` (High performance → discrete NVIDIA)
- Purpose: bind the game to the discrete NVIDIA GPU instead of auto-selection,
  which could send rendering to the integrated Intel Iris Xe.

Check (`reg query`):

```
HKEY_CURRENT_USER\Software\Microsoft\DirectX\UserGpuPreferences
    <game folder>\AlanWake.exe    REG_SZ    GpuPreference=2;
```

### What was not changed

- Game files were not touched: `AlanWake.exe` and all `*_sf_Win32.dll` remained as
  they were.
- `config` and `resolution.xml` were not changed (`resolution.xml` was already
  1920x1080 fullscreen).
- Steam was running, so Steam launch options were not edited — add them manually
  if needed.

### Manual steps (GUI / in-game)

1. Fully close Steam (not just the window) and start the game again so the GPU
   binding applies.
2. Verify the game is really on NVIDIA: with the game running, open Task Manager,
   find `AlanWake.exe` under Details / Performance, and check which GPU (NVIDIA or
   Intel) carries the load. Alternative: NVIDIA Control Panel.
3. Settings → Graphics: Overall Quality = High; then Advanced: shadow quality,
   SSAO, volumetric light, god rays, backdrop, SSAA, FXAA — maximum. Apply.
4. If the warning or cap remains: Steam → Library → Alan Wake → Properties →
   General → Launch Options: add `-novsync` (optionally also `-gpucount=1`).
5. Optional in NVIDIA Control Panel: Manage 3D settings → Program Settings →
   Alan Wake → High-performance NVIDIA processor; anisotropic filtering →
   Application-controlled.
6. If the game keeps crashing (`0xC0000005` in `rl_sf_Win32.dll`):
   Steam → Properties → Installed Files → Verify integrity of game files.
   Old dumps can be deleted from `<Documents>\Remedy\AlanWake\`.

### Rollback

Delete only the value:

```powershell
Remove-ItemProperty -Path "HKCU:\Software\Microsoft\DirectX\UserGpuPreferences" -Name "<game folder>\AlanWake.exe"
```

Replace `<game folder>` with your game path.

Or delete the whole `HKCU\Software\Microsoft\DirectX\UserGpuPreferences` branch
(if no other per-application GPU bindings exist).

### Status

- Plan step 1 (bind to the discrete GPU) — done.
- Steps 2–6 require launching the game or GUI work — left as instructions.
- The result is checked after restarting the game: if the warning is gone and the
  High preset is available, the task is complete.
