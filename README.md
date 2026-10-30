# PSG1 Recomp

Native PC port of **Phantasy Star Generation:1** (SEGA AGES 2500 Vol. 1, PS2, NTSC-J, `SLPM-62362`, v1.02)
via static recompilation with [PS2Recomp](https://github.com/ran-j/PS2Recomp), with an optional
Brazilian Portuguese translation.

Status: **exploring**. Nothing runs yet.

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
- Ghidra (for the function map of the stripped ELF; not installed yet)
