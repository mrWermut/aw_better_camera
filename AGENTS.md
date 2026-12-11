# AGENTS.md

## Project

Windows-only tools for the Steam build of Alan Wake `v1.07.33.72514`.
The repository contains no game binaries; users point the tools at their own copy.

Two layers share one config:

- runtime utility: `tools/aw_camera_config.py` writes camera values in process memory;
- static patch: `tools/apply_patch.py` bakes `pos_x` into `AlanWake.exe`.

## Commands

Run from the repository root with Python 3 (tested on 3.13). Standard library only.

```powershell
# Runtime camera utility (game may already be running)
start_aw_camera.bat
python tools\aw_camera_config.py --once   # single application, then exit

# Static patch (game must be closed)
python tools\apply_patch.py "D:\path\to\AlanWake.exe"
python tools\apply_patch.py "D:\path\to\AlanWake.exe" --revert
python tools\verify_patch.py "D:\path\to\AlanWake.exe"

# Multi-monitor launch helper
start_aw_on_monitor.bat
powershell -ExecutionPolicy Bypass -File tools\launch_on_monitor.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File tools\launch_on_monitor.ps1 -Test
```

No automated test suite or linter is configured. Smallest sufficient proof is
`--once` against a running game plus the relevant item from the manual test
matrix in `README.md` / `docs/fix-report.md`.

## Invariants

- `config/aw_camera.ini` is the single source of truth; validation lives in
  `tools/aw_config.py`. Keep ranges and defaults consistent across code and docs.
- The patcher bakes `pos_x` and, when nonzero, `distance`. `aim_shift`,
  `height`, and `pitch` are runtime-only.
- Keep Russian and English docs in sync (`README.md` / `README.en.md`, `docs/*.md`).
- Addresses and byte patterns are build-specific. Do not change them without the
  porting procedure in `docs/porting-guide.md` and the SHA-256 checks.
- Never commit game executables, DLLs, backups, or extracted assets.
- The utility hot-reloads the INI about once per second; edits must stay safe
  while the utility is running.

## Agent rules

- **Launch utilities in a separate terminal window.** If a task needs a
  long-running tool (`start_aw_camera.bat`, `start_aw_on_monitor.bat`, the camera
  utility, or the monitor launcher), start it in its own terminal window and
  return control to the agent session. Do not run it hidden or inline, and do not
  block the tool call waiting for it to exit. Report the window/PID and how to
  stop it.
- Do not start the game or apply/revert the exe patch unless the user asks.
- Apply or revert the exe patch only after confirming the game is closed.
- Preserve uncommitted user changes; inspect `git status` and `git diff` before
  edits.
