"""List the draws and uploads in a GIF dump (records: u32 size, u32 path, packet bytes).

usage: gifdraws.py dump.bin [first_record last_record]
Each draw line shows the screen box, UV box, first/last colour, texture, blend and test state.
"""
import struct
import sys

PRIMS = ["point", "line", "lstrip", "tri", "tstrip", "tfan", "sprite", "?"]


class State:
    def __init__(self):
        self.reg = {}
        self.prim = 0
        self.verts = []
        self.rgba = 0
        self.uv = (0.0, 0.0)
        self.st = None
        self.out = []

    def flush(self, rec):
        if not self.verts:
            return
        v = self.verts
        self.verts = []
        ctx = (self.prim >> 9) & 1
        get = lambda a: self.reg.get(a + ctx, 0)
        ofs = get(0x18)
        ox, oy = (ofs & 0xFFFF) / 16, ((ofs >> 32) & 0xFFFF) / 16
        xs = [p[0] - ox for p in v]
        ys = [p[1] - oy for p in v]
        line = "%5d %-6s n=%-3d x=%.1f..%.1f y=%.1f..%.1f z=%x rgba=%08x..%08x" % (
            rec, PRIMS[self.prim & 7], len(v), min(xs), max(xs), min(ys), max(ys), v[-1][2], v[0][3], v[-1][3])
        if self.prim & 0x10:
            t = get(0x06)
            us, vs = [p[4][0] for p in v], [p[4][1] for p in v]
            line += " %s=%.1f..%.1f,%.1f..%.1f tbp=%04x tbw=%d psm=%02x %dx%d cbp=%04x cpsm=%x csa=%d tcc=%d tfx=%d" % (
                "uv" if self.prim & 0x100 else "st", min(us), max(us), min(vs), max(vs), t & 0x3FFF, (t >> 14) & 63,
                (t >> 20) & 63, 1 << ((t >> 26) & 15), 1 << ((t >> 30) & 15), (t >> 37) & 0x3FFF, (t >> 51) & 15,
                (t >> 56) & 31, (t >> 34) & 1, (t >> 35) & 3)
        if self.prim & 0x40:
            line += " abe alpha=%x" % get(0x42)
        line += " test=%x frame=%x sci=%x" % (get(0x47), get(0x4C), get(0x40))
        self.out.append((rec, line))

    def write(self, a, v, rec):
        if a == 0x00:
            self.flush(rec)
            self.prim = v & 0x7FF
        elif a == 0x01:
            self.rgba = v & 0xFFFFFFFF
        elif a == 0x02:
            s, t = struct.unpack("<ff", struct.pack("<Q", v))
            if not self.prim & 0x100:
                self.uv = (s, t)
        elif a == 0x03:
            if self.prim & 0x100:
                self.uv = ((v & 0x3FFF) / 16, ((v >> 16) & 0x3FFF) / 16)
        elif a in (0x04, 0x05, 0x0C, 0x0D):
            z = (v >> 32) & (0xFFFFFF if a in (0x04, 0x0C) else 0xFFFFFFFF)
            self.verts.append(((v & 0xFFFF) / 16, ((v >> 16) & 0xFFFF) / 16, z, self.rgba, self.uv))
        else:
            if self.reg.get(a) != v:
                self.flush(rec)
            self.reg[a] = v


def packed(st, r, lo, hi, rec):
    if r == 0x0E:
        st.write(hi & 0xFF, lo, rec)
    elif r == 0x01:
        st.write(1, (lo & 0xFF) | ((lo >> 32) & 0xFF) << 8 | (hi & 0xFF) << 16 | ((hi >> 32) & 0xFF) << 24, rec)
    elif r == 0x02:
        st.write(2, lo, rec)
    elif r == 0x03:
        st.write(3, (lo & 0x3FFF) | ((lo >> 32) & 0x3FFF) << 16, rec)
    elif r in (0x04, 0x05):
        z = ((hi >> 4) & 0xFFFFFF) if r == 4 else hi & 0xFFFFFFFF
        st.write(r, (lo & 0xFFFF) | ((lo >> 32) & 0xFFFF) << 16 | z << 32, rec)
    elif r != 0x0F:
        st.write(r, lo, rec)


def main():
    data = open(sys.argv[1], "rb").read()
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    last = int(sys.argv[3]) if len(sys.argv) > 3 else 1 << 30
    st, off, rec, image_left = State(), 0, 0, 0
    while off + 8 <= len(data):
        size, path = struct.unpack_from("<II", data, off)
        c = data[off + 8:off + 8 + size]
        off += 8 + size
        p = 0
        if image_left:
            skip = min(image_left, len(c))
            image_left -= skip
            p = skip
        while p + 16 <= len(c):
            lo, hi = struct.unpack_from("<QQ", c, p)
            p += 16
            nloop, flg, nreg = lo & 0x7FFF, (lo >> 58) & 3, (lo >> 60) & 15 or 16
            regs = [(hi >> (4 * i)) & 15 for i in range(nreg)]
            if nloop and flg == 0 and (lo >> 46) & 1:
                st.write(0, (lo >> 47) & 0x7FF, rec)
            if flg == 0:
                for i in range(nloop * nreg):
                    if p + 16 > len(c):
                        break
                    a, b = struct.unpack_from("<QQ", c, p)
                    p += 16
                    packed(st, regs[i % nreg], a, b, rec)
            elif flg == 1:
                n = nloop * nreg
                for i in range(n):
                    if p + 8 * i + 8 > len(c):
                        break
                    if regs[i % nreg] not in (0x0E, 0x0F):
                        st.write(regs[i % nreg], struct.unpack_from("<Q", c, p + 8 * i)[0], rec)
                p += (n * 8 + 15) & ~15
            else:
                st.flush(rec)
                bb, tp, tr = st.reg.get(0x50, 0), st.reg.get(0x51, 0), st.reg.get(0x52, 0)
                st.out.append((rec, "%5d UPLOAD dbp=%04x dbw=%d psm=%02x at=%d,%d size=%dx%d qw=%d dir=%x" % (
                    rec, (bb >> 32) & 0x3FFF, (bb >> 48) & 63, (bb >> 56) & 63, (tp >> 32) & 0x7FF, (tp >> 48) & 0x7FF,
                    tr & 0xFFF, (tr >> 32) & 0xFFF, nloop, st.reg.get(0x53, 0))))
                image_left = max(0, nloop * 16 - (len(c) - p))
                p += nloop * 16
        rec += 1
    st.flush(rec)
    print("records", rec)
    for r, line in st.out:
        if first <= r <= last:
            print(line)


main()
