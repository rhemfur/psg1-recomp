# PSG1 Recomp

Native PC port of **Phantasy Star Generation:1** (SEGA AGES 2500 Vol. 1, PS2, NTSC-J, `SLPM-62362`, v1.02)
through static recompilation with [PS2Recomp](https://github.com/ran-j/PS2Recomp), with an optional
Brazilian Portuguese translation planned.

**Status: in progress.** The recompiled game boots, shows the SEGA AGES logo, the title screen and the
start/continue menu, plays the whole opening event with its dialogue boxes, and reaches the first town,
where walking, the field menu and saving and loading work. The overworld around it and random battles work
too: attack, guard, magic, running away, winning and game over. Nothing further has been tested yet (see
[Help wanted](#help-wanted)).

| Start menu | Opening event | Battle |
|---|---|---|
| ![Start menu](docs/menu.png) | ![Opening event](docs/opening.png) | ![Battle](docs/battle.png) |

No game files are included or will ever be accepted. You need your own copy of the game.

## Help wanted

These are the open problems, roughly in the order they block play. Issues and pull requests are welcome.

1. **Play further and report.** Levelling up, shops, dungeons, vehicles, other monsters and bosses are untested.
2. **Intro movie.** The game reads `cdrom0:\D3P.PSS` (IPU MPEG); untested.
3. **Translation hooks.** Dialogue is Shift-JIS text in `EVENT.DAT` (LZ-compressed, decompressed by the
   game itself); menus and item names are in the ELF. The plan is to hook text decoding in the port and load
   strings from `lang/<locale>/*.json`, starting from the PSCave English script, then PT-BR.

If you know the PS2 GS, libgp or this game's data formats, the [port log](#port-log) and the debugging
tools below should get you up to speed quickly.

## Requirements

- Your own dump of `SLPM-62362`. Copy the disc's root files into `game/`:
  `SLPM_623.62`, `SYSTEM.CNF`, `*.DAT` and the `MODULE/` folder.
- Windows with [MSYS2](https://www.msys2.org/) `clang64` (clang++, cmake, ninja). MSVC should also work,
  since that is what PS2Recomp mainly targets, but it has not been tried here.
- A PS2Recomp checkout at commit `a25c97a` with the patches in `patches/ps2recomp/` applied.
- Optional, to regenerate the function map: Ghidra 12.2 with the
  [ghidra-emotionengine-reloaded](https://github.com/chaoticgd/ghidra-emotionengine-reloaded) extension.

## Build

```powershell
git clone https://github.com/ran-j/PS2Recomp
cd PS2Recomp
git checkout a25c97a
git submodule update --init --recursive
git am (Get-ChildItem ..\psg1-recomp\patches\ps2recomp\*.patch | Sort-Object Name).FullName
$env:PATH = "C:\msys64\clang64\bin;$env:PATH"
cmake -S . -B out/clang -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
ninja -C out/clang ps2_recomp
cd ..\psg1-recomp
..\PS2Recomp\out\clang\ps2xRecomp\ps2_recomp.exe config\psg1.toml
cmake -S . -B out -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DPS2RECOMP_DIR=../PS2Recomp
ninja -C out psg1
out\psg1.exe game\SLPM_623.62
```

`ps2_recomp` writes about 1,500 C++ files to `generated/` (ignored by git); the game build takes a few
minutes.

### Controls

Keyboard, from the PS2Recomp runtime: arrows = D-pad, Enter = Start, C = Circle (confirm), X = Cross,
Z = Square, V = Triangle, Q/E = L1/R1, Right Shift = Select. Hold Start for about a second on the title
screen.

## Repository layout

| Path | What it is |
|---|---|
| `config/psg1.toml` | Recompiler config: SDK stubs bound by address, extra entry points, jump tables |
| `config/ghidra_functions.csv` | Function boundaries exported from Ghidra (R5900 language) |
| `patches/ps2recomp/` | Runtime fixes this game needs, as `git am` patches against PS2Recomp `a25c97a` |
| `src/` | Small additions linked into the game executable |
| `tools/find_pointer_entries.py` | Finds code pointers in data tables that the function map misses |
| `run.cmd` | Starts the built game |
| `tools/play.ps1` | Drives the game with key presses and saves F12 screenshots |
| `tools/run-capture.ps1` | Runs the game for a while and captures its window |
| `tools/gifdecode.py` | Decodes raw GIF packet dumps |
| `tools/gifdraws.py` | Lists the draws and uploads in a recorded GIF stream |
| `tools/vramview.py` | Renders a PSMCT32/24 region of a 4 MB GS VRAM dump to PNG |

Regenerate the function map:

```powershell
<ghidra>\support\analyzeHeadless.bat ghidra psg1 -import game\SLPM_623.62 -overwrite `
  -processor "r5900:LE:32:default" -cspec default -scriptPath <PS2Recomp>\ps2xRecomp\tools\ghidra `
  -postScript ExportPS2Functions.java <abs path>\config\ghidra.toml <abs path>\config\ghidra_functions.csv
```

If Ghidra fails with "The data file must be inside the data dir", set
`VMARGS=-Dapplication.settingsdir=<a plain folder>` in `support\launch.properties`; a virtualized
`AppData\Roaming` breaks its OSGi cache.

## Target build

| File | Size | Notes |
|---|---|---|
| `SLPM_623.62` | 1,252,916 | MIPS R5900 ELF, stripped, entry `0x100008` |
| `EVENT.DAT` | 204,800 | Dialogue scripts, Shift-JIS text, LZ-compressed |
| `MAP.DAT`, `BTLMON.DAT`, `BTLSYS.DAT`, `D3TEX.DAT`, `D3DAT.DAT`, `EVG.DAT`, `SOUND.DAT` | | Archives listed in the ELF at `0x101a40` |
| `MODULE/*.IRX`, `IOPRP271.IMG` | | IOP modules: libsd, sdrdrv, modhsyn/modmidi/ezmidi, padman, mcman, cdvdstm |

- ELF layout: `.text` `0x100000` (0x8a8a8 bytes), `.data` `0x18a900`, `.rodata` `0x200300`, `.bss` `0x230c00`.
- Sony SDK 2.7 libraries (version tags at `0xfd350`..`0xffbe4`): libgp, libdma, libgraph, libpad, libmc,
  libcdvd, libmpeg, libipu, libsdr, libmsin, libkernl. Rendering goes through libgp GS packet chains.
- Text is plain Shift-JIS. Menu, item and name strings live in the ELF (e.g. `0x1039e0`, `0x131510`);
  dialogue lives in `EVENT.DAT`, which starts with a table of 0x36 entries and is LZ-compressed.

## Port log

Game config:

- `sceCdLayerSearchFile` (`0x169B50`) has no runtime handler; bound to `sceCdSearchFile` (layer 0 only).
- `sceGsSwapDBuff` (`0x166850`) is only reached by a tail `J` from `0x101b04`; it is listed under
  `entry_points` so the guest code is recompiled instead of stubbed.
- Function boundaries come from Ghidra (1315 functions); SDK stubs come from the PS2Recomp analyzer list.
- Choosing start dispatched through a function pointer table at `0x18ec00` (JALR at `0x110d3c`) into
  addresses Ghidra had only as labels. `tools/find_pointer_entries.py` scans the data sections for code
  pointer tables and lists every target that is not a function start; its 91 results are in `entry_points`.

Runtime fixes (`patches/ps2recomp/`, against PS2Recomp `a25c97a`):

1. **`TEST.ZTE=0`.** The game never writes `TEST_1`, so `ZTE=0` and `ZTST=NEVER`. The CPU GS backend applied
   ZTST anyway and rejected every pixel; `ZTE=0` now disables the depth test. Same fix as upstream PR #280.
2. **Sprite mirroring.** Sprites drawn right-to-left or bottom-to-top lost their texture mirroring, so the
   right and bottom dialogue box borders faced the wrong way. Same idea as upstream PRs #281 and #377.
3. **4:3 output.** The window kept the framebuffer's pixel aspect, so 640x224 fields showed at half height
   with black bars; frames are now shown in a 4:3 box. Related to upstream PRs #177, #344 and #375.
4. **Kernel-area invocation stacks** (patches 0003-0006, upstream PR #413 by Ethan Hurst, unchanged). The
   game's crt0 puts the main stack at `0x1F00000` with size `0x100000`, exactly the top-of-RAM area the
   runtime carved its callback stacks from, so startup failed with "EE invocation stack space exhausted".
5. **Keyboard with a gamepad connected.** The runtime read either the gamepad or the keyboard; an idle
   Bluetooth controller made every key press disappear.
6. **Memory card descriptors.** The game writes the first block of a new save with a descriptor it has not
   stored yet, which is 0. That works on a PS2 because mcman counts from 0; the runtime counted from 1, so
   the game reported that no card was inserted. Saves live in `game/mc0/`.
7. **Full-height rendering.** The game squeezes 448-line art into 640x224 fields and shifts them by half a
   line for the TV to interlace. `src/game_override.cpp` turns on an opt-in mode that draws all 448 lines in
   every frame, without the shift. The taller buffers live in extra GS memory the game cannot see
   (`PS2X_GS_EXTENDED_VRAM`), because battles use the VRAM right below the 224-line field.

Fixed upstream since the first version of this port:

- **Scratchpad DMA addressing** (PR #313): libgp builds its GIF chains at SPR offset 0
  (`TADR=0x80000000`), which the runtime used to read from RDRAM.
- **Half-drawn frames**: the game draws into a single framebuffer, and the host used to latch VRAM in the
  middle of a frame. The rewritten GS backend now captures the frame at each vblank in stream order. This was
  also why the player sprite and the field menu windows were missing.

Patches 1 to 3 are dropped as soon as their upstream PRs are merged.

## Legal

This project contains no code or data from the game. It only holds addresses, configuration and tools
that work on a copy you provide. Phantasy Star and SEGA AGES are trademarks of SEGA; this project is not
affiliated with or endorsed by SEGA or Sony.

## Credits

- [PS2Recomp](https://github.com/ran-j/PS2Recomp) by ran-j and contributors, which does the heavy lifting.
- [ghidra-emotionengine-reloaded](https://github.com/chaoticgd/ghidra-emotionengine-reloaded) by chaoticgd.
- The PSCave English translation team (FlamePurge, mziab, tryphon and others), whose findings inform the
  translation plan.

## License

GPL-3.0, the same as PS2Recomp. See `LICENSE`.
