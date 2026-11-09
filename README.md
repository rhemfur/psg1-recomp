# PSG1 Recomp

Native PC port of **Phantasy Star Generation:1** (SEGA AGES 2500 Vol. 1, PS2, NTSC-J, `SLPM-62362`, v1.02)
via static recompilation with [PS2Recomp](https://github.com/ran-j/PS2Recomp), with an optional
Brazilian Portuguese translation.

Status: **in-progress**. New game starts and the opening event plays with complete dialogue boxes.

No game files are included. You must dump your own disc and place its files in `game/` (ignored by git).

## Target build

| File | Size | Notes |
|---|---|---|
| `SLPM_623.62` | 1,252,916 | MIPS R5900 ELF, stripped, entry `0x100008` |
| `EVENT.DAT` | 204,800 | Dialogue scripts, Shift-JIS text, LZ-compressed |
| `MAP.DAT`, `BTLMON.DAT`, `BTLSYS.DAT`, `D3TEX.DAT`, `D3DAT.DAT`, `EVG.DAT`, `SOUND.DAT` | | Archives listed in the ELF at `0x101a40` |
| `MODULE/*.IRX`, `IOPRP271.IMG` | | IOP modules: libsd, sdrdrv, modhsyn/modmidi/ezmidi, padman, mcman, cdvdstm |

## Findings so far

- ELF layout: `.text` `0x100000` (0x8a8a8 bytes), `.data` `0x18a900`, `.rodata` `0x200300`, `.bss` `0x230c00`.
- Sony SDK 2.7 libraries (version tags at `0xfd350`..`0xffbe4`): libgp, libdma, libgraph, libpad, libmc,
  libcdvd, libmpeg, libipu, libsdr, libmsin, libkernl. Rendering goes through libgp GS packet chains.
- An MPEG intro is read from `cdrom0:\D3P.PSS` (not present in the current dump).
- Text is plain Shift-JIS. Menu, item and name strings live in the ELF (e.g. `0x1039e0`, `0x131510`);
  dialogue lives in `EVENT.DAT`, which starts with a table of 0x36 entries and is LZ-compressed.

## Translation plan (PT-BR)

The original font only has Japanese full-width glyphs. The fan English patch (PSCave v3.03) already adds
a variable-width Latin font, so the plan is to hook text decoding and rendering in the port and load
strings from external files (`lang/pt-BR/*.json`) at runtime instead of patching the disc.

## Build tools

- PS2Recomp, cloned to `C:\DEV\PS2Recomp`
- MSYS2 clang64 (clang++, cmake, ninja)
- Ghidra 12.2 in `C:\DEV\tools`, with the
  [ghidra-emotionengine-reloaded](https://github.com/chaoticgd/ghidra-emotionengine-reloaded) extension
  (language `r5900:LE:32:default`) and a portable JDK 21. `support\launch.properties` sets
  `application.settingsdir` to `C:/DEV/tools/ghidra-settings`, because the desktop app's virtualized
  `AppData\Roaming` breaks Ghidra's OSGi cache.
- PS2Recomp branch `psg1-fixes` (local) with two runtime fixes this game needs, see below.

Regenerate the function map:

```powershell
C:\DEV\tools\ghidra_12.2_PUBLIC\support\analyzeHeadless.bat ghidra psg1 -import game\SLPM_623.62 -overwrite `
  -processor "r5900:LE:32:default" -cspec default -scriptPath C:\DEV\PS2Recomp\ps2xRecomp\tools\ghidra `
  -postScript ExportPS2Functions.java C:\DEV\psg1-recomp\config\ghidra.toml C:\DEV\psg1-recomp\config\ghidra_functions.csv
```

## Build and run

```powershell
$env:PATH = "C:\msys64\clang64\bin;$env:PATH"
C:\DEV\PS2Recomp\out\clang\ps2xRecomp\ps2_recomp.exe config\psg1.toml
cmake -S . -B out -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
ninja -C out psg1
out\psg1.exe game\SLPM_623.62
```

## Port log

- `sceCdLayerSearchFile` (`0x169B50`) has no runtime handler; bound to `sceCdSearchFile` (layer 0 only).
- `sceGsSwapDBuff` (`0x166850`) is only reached by a tail `J` from `0x101b04`; it is listed under
  `entry_points` so the guest code is recompiled instead of stubbed.
- Function boundaries come from Ghidra (`config/ghidra_functions.csv`, 1315 functions); SDK stubs still come
  from the analyzer list in `config/psg1.toml`.
- Runtime fix (PS2Recomp `psg1-fixes`): DMAC addresses with bit 31 set point into scratchpad. libgp builds its
  GIF chains at SPR offset 0 (`TADR=0x80000000`), which the runtime read from RDRAM, so no draw reached the GIF.
- Runtime fix (PS2Recomp `psg1-fixes`): the game never writes `TEST_1`, so `ZTE=0` and `ZTST=NEVER`. The CPU GS
  backend applied ZTST anyway and rejected every pixel; `ZTE=0` now disables the depth test.
- Start works when held for about a second (Enter); short synthetic taps were missed. Circle is C, Cross is X.
- Choosing start dispatched through a function pointer table at `0x18ec00` (JALR at `0x110d3c`) into
  addresses Ghidra had only as labels. `tools/find_pointer_entries.py` scans the data sections for code
  pointer tables and lists every target that is not a function start; its 91 results are in `entry_points`.
- Runtime fix (PS2Recomp `psg1-fixes`): the game draws into a single framebuffer (left 512 pixels, then the
  right 128-pixel strip and the dialogue box). The host thread latched VRAM every vsync and sometimes caught
  a half-drawn frame, so the right strip showed the previous scene. `WaitVSyncTick` (the `sceGsSyncV` stub)
  now copies VRAM on the guest thread after the frame is done; the host thread only converts it.
- Runtime fix (PS2Recomp `psg1-fixes`): the window kept the framebuffer's pixel aspect, so the 640x224 fields
  showed at half height with black bars; frames are now shown in a 4:3 box.
- Runtime fix (PS2Recomp `psg1-fixes`): sprites drawn right-to-left or bottom-to-top lost their texture
  mirroring, so the right and bottom dialogue box borders faced the wrong way.
- `tools/play.ps1` drives the game with key presses and F12 screenshots; with only Circle presses it plays
  through the opening to the first town.
- Open issues in town (found 2026-11-09): the player sprite is not drawn on the map (arrows scroll the map),
  and the field menu (Triangle) only shows the name and LV with dark horizontal stripes instead of windows.
  Next step: dump the GIF chains on the map (on-demand trigger file) and check how those sprites are drawn.
- `D3P.PSS` (intro movie) is missing from the dump; the game has not asked for it yet.

## Debugging aids

- `tools/run-capture.ps1`: runs the port and captures its window (PrintWindow returns black for the GL
  surface; posting F12 to the window makes raylib save `screenshotNNN.png` instead).
- `tools/gifdecode.py`: decodes raw GIF packet dumps.
- `tools/vramview.py`: renders a PSMCT32/24 region of a 4 MB GS VRAM dump to PNG.

