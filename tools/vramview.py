"""Render a region of a GS VRAM dump (PSMCT32/24 swizzled or linear) to PNG."""
import struct
import sys
import zlib

BLOCK32 = [[0, 1, 4, 5, 16, 17, 20, 21], [2, 3, 6, 7, 18, 19, 22, 23],
           [8, 9, 12, 13, 24, 25, 28, 29], [10, 11, 14, 15, 26, 27, 30, 31]]
COLUMN32 = [[0, 1, 4, 5, 8, 9, 12, 13], [2, 3, 6, 7, 10, 11, 14, 15],
            [16, 17, 20, 21, 24, 25, 28, 29], [18, 19, 22, 23, 26, 27, 30, 31],
            [32, 33, 36, 37, 40, 41, 44, 45], [34, 35, 38, 39, 42, 43, 46, 47],
            [48, 49, 52, 53, 56, 57, 60, 61], [50, 51, 54, 55, 58, 59, 62, 63]]


def addr32(bp, fbw, x, y):
    page = (y // 32) * fbw + x // 64
    block = BLOCK32[(y % 32) // 8][(x % 64) // 8]
    return (bp * 64 + page * 2048 + block * 64 + COLUMN32[y % 8][x % 8]) * 4


def write_png(path, w, h, rgb):
    raw = b"".join(b"\0" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


vram = open(sys.argv[1], "rb").read()
bp, fbw, w, h, mode, out = int(sys.argv[2], 0), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6], sys.argv[7]
rgb = bytearray(w * h * 3)
nonzero = 0
for y in range(h):
    for x in range(w):
        a = addr32(bp, fbw, x, y) if mode == "swz" else (bp * 256 + (y * fbw * 64 + x) * 4)
        r, g, b = vram[a], vram[a + 1], vram[a + 2]
        nonzero += (r | g | b) != 0
        rgb[(y * w + x) * 3:(y * w + x) * 3 + 3] = bytes((r, g, b))
write_png(out, w, h, bytes(rgb))
print(out, "nonzero pixels:", nonzero, "of", w * h)
