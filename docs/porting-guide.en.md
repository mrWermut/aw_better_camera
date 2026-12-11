[Русский](porting-guide.md) | [English](porting-guide.en.md)

# Porting guide: Alan Wake camera offset

How to reproduce the fix for **your** `AlanWake.exe` build with AI and reverse
engineering tools. All addresses below are for build `v1.07.33.72514`; another
build requires finding them again.

## 0. Build and safety

- Game: Alan Wake (2010, PC), Steam appid `108710`.
- Verified build: `Alan Wake - v1.07.33.72514`.
- Original `AlanWake.exe`: PE32 (x86), ImageBase `0x400000`,
  size `3,031,040`, SHA-256
  `BA208225A94ECCFD7DE4452DFB4DF8CA9E60885840EDC76A22931416CDBE282E`.
- Exe with baked `0.60`: SHA-256
  `5F852132985B48FD4669D0F5BF96ED974666B6A751AD6BAEF8F205BF166EB7B7`.

Back up `AlanWake.exe` and `.bak` before any change. Do not publish the game
binary.

## 1. Tools

- Python 3.
- `pip install pefile capstone`.
- x32dbg (32-bit debugger) for verification/breakpoints.
- A process memory read/write tool (Python `ctypes` is enough).

## 2. Module map

| Module | Role |
|---|---|
| `AlanWake.exe` | game logic, `TailCamera`, `CameraSet` |
| `ai_sf_Win32.dll` | `AIManager`, `Character`, AI camera angle |
| `renderer_sf_Win32.dll` / `d3d_sf_Win32.dll` | rendering, View |
| `physics_sf_Win32.dll` | Havok, `CharacterController` |
| `app_sf_Win32.dll` | UI, `Gamepad`, `UserCamera` |

The exe still contains the PDB path:
`w:\aw1\branches\AW1_PC\code\main\remedy\game\exe\Game_sf_Win32.pdb`.
The engine DLLs export symbols; the exe has RTTI and property strings.

Quick PE inspection:

```python
import pefile
pe = pefile.PE("AlanWake.exe")
print(hex(pe.OPTIONAL_HEADER.ImageBase), pe.FILE_HEADER.Machine)
for s in pe.sections:
    print(s.Name, hex(s.VirtualAddress), hex(s.PointerToRawData))
```

## 3. Find the camera

1. Look for the strings `Camera:High Pos`, `Camera:Mid Pos`, `Camera:Low Pos`,
   `Camera:Angle`, `Camera:Catch`.
2. Look for RTTI names `.?AVTailCamera@@`, `.?AVBasePlayerCamera@@`,
   `.?AVPlayerCamera@@`.
3. For the class, resolve TypeDescriptor -> CompleteObjectLocator -> vtable.
4. `TailCamera` vtable in this build: `0x635B44`.
5. Search process memory for the dword `0x635B44`; the active instance is the one
   whose `+0x28` matches the camera position from `AIManager`.

Key addresses (this build):

| What | Address/offset |
|---|---|
| `TailCamera` vtable | `0x635B44` |
| Camera position | `TailCamera + 0x28` |
| Yaw/offset | `TailCamera + 0x128` |
| High/Mid/Low Pos | `TailCamera + 0x134/+0x140/+0x14C` |
| High Pos globals | `0x6C15C0/0x6C15C4/0x6C15C8` |
| Mid Pos globals | `0x6C1680/0x6C1684/0x6C1688` |
| Low Pos globals | `0x6C1740/0x6C1744/0x6C1748` |
| `AIManager` instance | `ai_sf_Win32.dll + 0x903E0` |
| AI camera pos | `AIManager + 0x28` |
| AI camera angle | `AIManager + 0x440` |
| CameraSet apply | `0x443370` |
| globals -> object | `0x443794`, `0x443C94` |
| Camera update | `0x444930` |

Live verification:

- open the process, read the `AIManager` pointer;
- find `TailCamera` by vtable;
- compare `TailCamera+0x28` with `AIManager+0x28`;
- write a test value to `+0x134/+0x140/+0x14C` and the globals;
- confirm the camera shifts. The game resets the value after aiming/level load,
  so re-apply it during the test.

## 4. Find update and init code

Search `.text` for references to the globals `0x6C15C0`, `0x6C1680`,
`0x6C1740` (little-endian dwords). In this build:

- update (`0x444930`) reads them every frame:
  - `0x444CCC` — High x;
  - `0x444D2D` — Mid x;
  - `0x444D96` — Low x;
- init functions copy globals into the object:
  - `0x4437C8`, `0x4437EB`, `0x44380E` — variant 1;
  - `0x443CC2`, `0x443CE5`, `0x443D08` — variant 2.

In x32dbg, break on reads/writes of `TailCamera+0x134` or at `0x444CCC`; you can
see the `X` target being blended into the current value.

For `distance`, repeat with the z globals `0x6C15C8/0x6C1688/0x6C1748` and write
`-distance`. The ready-made addresses are in `tools/aw_patch_defs.py`.

## 5. Why patch update, not CameraSet

`CameraSet` sets the `Pos.x` global, but the game changes the `High/Mid/Low`
vectors while aiming. Patching only CameraSet/init would reset again. Patching the
**update reads** sets the `X` target every frame and holds the selected value in
all modes. Init sites additionally set it on the object at load time.

## 6. Static patch

`<bits> = struct.pack('<f', pos_x)`. For `0.60` this is `9A 99 19 3F`.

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

Instruction lengths match:

- `8B 15/0D <imm32>` (6 bytes) -> `BA/B9 <bits> 90` (6 bytes);
- `A1 <imm32>` (5 bytes) -> `B8 <bits>` (5 bytes).

No code cave is needed. The patcher verifies the original bytes and SHA-256,
writes `<bits>`, can update the value on an already patched exe, and can revert
from `.bak`.

## 7. Validation

1. Walk straight, doors, narrow passages.
2. Aim (RMB), flashlight, pistol.
3. Shoulder switch (Tab).
4. Camera near walls/corners.
5. Cutscenes and scripted cameras.
6. Vehicles, DLC, save loading.
7. 16:9 / 21:9, 30/60/200 FPS.
8. Without the tool (baked value) and with the tool (hot-reload).

## 8. Failed path: `Camera:Angle`

| Parameter | Address |
|---|---|
| property object | `0x6C13D8` |
| value | `0x6C1470` |
| default | `7.0°` |
| CameraSet write | `0x443426` |
| update read | `0x444C76` |

Zeroing `Camera:Angle` did not remove the lateral offset: it was already `0` in
the level. Writing `45°` rotates the camera, but it is not `Pos.x`. Do not repeat
this without a live test.

## 9. Tool vs patch

| | Tool | Exe patch |
|---|---|---|
| Game files | unchanged | modified |
| Process | required | not required |
| Value | INI + hot-reload | baked from INI |
| Rollback | close the tool | `.bak` / `--revert` |
| Steam verify | unaffected | reverts the patch |

## 10. AI checklist

Ask the AI to:

1. Verify the exe SHA-256 and size; record the build.
2. Parse the PE: ImageBase, sections, imports, PDB path.
3. Find the strings `Camera:High/Mid/Low Pos`, RTTI `TailCamera`, vtable.
4. Find the active camera object in memory; compare `+0x28` with
   `AIManager+0x28`.
5. Do a live `Pos.x` write test; confirm the effect.
6. Find xrefs to `0x6C15C0/0x6C1680/0x6C1740`; inspect update/init.
7. Replace the `X` reads with an immediate float; verify instruction lengths.
8. Build a patcher with original hash check, `.bak`, and `--revert`.
9. Run the validation from section 7.
10. Document addresses, bytes, hashes, and test results.

If the addresses do not match, do not patch blindly; re-derive them from
strings, RTTI, xrefs, and live tests.
