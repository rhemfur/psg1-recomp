"""Decode a raw GIF packet dump (PACKED/REGLIST/IMAGE) into readable register writes."""
import struct
import sys

REGS = {0x00: "PRIM", 0x01: "RGBAQ", 0x02: "ST", 0x03: "UV", 0x04: "XYZF2", 0x05: "XYZ2",
        0x06: "TEX0_1", 0x08: "CLAMP_1", 0x0e: "A+D", 0x0f: "NOP"}
AD = {0x00: "PRIM", 0x01: "RGBAQ", 0x05: "XYZ2", 0x06: "TEX0_1", 0x18: "XYOFFSET_1", 0x1a: "PRMODECONT",
      0x3f: "TEXFLUSH", 0x40: "SCISSOR_1", 0x42: "ALPHA_1", 0x45: "DTHE", 0x46: "COLCLAMP", 0x47: "TEST_1",
      0x4c: "FRAME_1", 0x4e: "ZBUF_1", 0x50: "BITBLTBUF", 0x51: "TRXPOS", 0x52: "TRXREG", 0x53: "TRXDIR"}


def decode(data):
    off = 0
    while off + 16 <= len(data):
        lo, hi = struct.unpack_from("<QQ", data, off)
        off += 16
        nloop = lo & 0x7FFF
        eop = (lo >> 15) & 1
        flg = (lo >> 58) & 3
        nreg = (lo >> 60) & 0xF or 16
        prim = (lo >> 47) & 0x7FF if (lo >> 46) & 1 else None
        regs = [(hi >> (4 * i)) & 0xF for i in range(nreg)]
        print(f"GIFtag nloop={nloop} eop={eop} flg={flg} nreg={nreg} prim={prim} regs={[REGS.get(r, hex(r)) for r in regs]}")
        if flg == 0:
            for _ in range(nloop):
                for r in regs:
                    v_lo, v_hi = struct.unpack_from("<QQ", data, off)
                    off += 16
                    if r == 0x0E:
                        print(f"   A+D {AD.get(v_hi & 0xFF, hex(v_hi & 0xFF))} = {v_lo:#018x}")
                    else:
                        print(f"   {REGS.get(r, hex(r))} = {v_hi:#018x}{v_lo:016x}")
        elif flg == 1:
            off += nloop * nreg * 8
            off = (off + 15) & ~15
        else:
            print(f"   IMAGE {nloop} qwords")
            off += nloop * 16


for path in sys.argv[1:]:
    print(f"== {path}")
    decode(open(path, "rb").read())
