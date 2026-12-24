#!/usr/bin/env python3
"""Pure-stdlib raster illustration. Shapes are painted into a 2x
supersampled pixel buffer, box-downsampled to 1024x1024, and written
with a hand-rolled PNG encoder. No third-party code, no randomness:
the same run always produces byte-identical output."""
import math, os, struct, zlib

S = 2            # supersampling factor
OUT = 1024
N = OUT * S

def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

class Canvas:
    def __init__(self, bg):
        self.buf = bytearray(bytes(bg) * (N * N))

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= N:
            return
        x0 = max(0, x0); x1 = min(N - 1, x1)
        if x1 < x0:
            return
        i = (y * N + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, col):
        for yy in range(int(y * S), int((y + h) * S)):
            self._span(yy, int(x * S), int((x + w) * S) - 1, col)

    def rrect(self, x, y, w, h, r, col, outline=None, ow=5):
        if outline:
            self.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
        for yy in range(int(y * S), int((y + h) * S)):
            fy = yy / S
            dy = max(y + r - fy, fy - (y + h - r), 0.0)
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0.0
            self._span(yy, int((x + inset) * S), int((x + w - inset) * S) - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, outline=None, ow=5):
        if outline:
            self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = ((yy / S) - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int((cx - dx) * S), int((cx + dx) * S), col)

    def circle(self, cx, cy, r, col, outline=None, ow=5):
        self.ellipse(cx, cy, r, r, col, outline, ow)

    def poly(self, pts, col, outline=None, ow=5):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            fy = yy / S
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= fy < y2) or (y2 <= fy < y1):
                    xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i] * S), int(xs[i + 1] * S), col)
        if outline:
            for i in range(len(pts)):
                a = pts[i]; b = pts[(i + 1) % len(pts)]
                self.line(a[0], a[1], b[0], b[1], ow, outline)

    def line(self, x1, y1, x2, y2, w, col):
        """Thick round-capped segment (capsule)."""
        r = w / 2.0
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1.0
        buf = self.buf; pix = bytes(col)
        for yy in range(int((min(y1, y2) - r) * S), int((max(y1, y2) + r) * S) + 1):
            if yy < 0 or yy >= N:
                continue
            fy = yy / S
            for xx in range(int((min(x1, x2) - r) * S), int((max(x1, x2) + r) * S) + 1):
                if xx < 0 or xx >= N:
                    continue
                fx = xx / S
                t = max(0.0, min(1.0, ((fx - x1) * dx + (fy - y1) * dy) / length2))
                px, py = x1 + t * dx - fx, y1 + t * dy - fy
                if px * px + py * py <= r * r:
                    i = (yy * N + xx) * 3
                    buf[i:i + 3] = pix

    def arc(self, cx, cy, rx, ry, w, col, a0, a1):
        """Elliptical arc stroke; angles in degrees, 0=east, clockwise."""
        buf = self.buf; pix = bytes(col)
        for yy in range(int((cy - ry - w) * S), int((cy + ry + w) * S) + 1):
            if yy < 0 or yy >= N:
                continue
            fy = (yy / S - cy) / ry
            for xx in range(int((cx - rx - w) * S), int((cx + rx + w) * S) + 1):
                if xx < 0 or xx >= N:
                    continue
                fx = (xx / S - cx) / rx
                d = math.sqrt(fx * fx + fy * fy)
                if abs(d - 1.0) * min(rx, ry) <= w / 2.0:
                    ang = math.degrees(math.atan2(fy, fx)) % 360
                    lo, hi = a0 % 360, a1 % 360
                    inside = (lo <= ang <= hi) if lo <= hi else (ang >= lo or ang <= hi)
                    if inside:
                        i = (yy * N + xx) * 3
                        buf[i:i + 3] = pix

    def puff(self, cx, cy, r, col, outline):
        """Cloud of overlapping circles: stuffing, hair, soil clumps."""
        for ox, oy, rr in ((0, 0, 1.0), (-0.62, 0.18, 0.66), (0.62, 0.16, 0.7),
                           (-0.3, -0.42, 0.62), (0.34, -0.4, 0.6), (0, 0.34, 0.72)):
            self.circle(cx + ox * r, cy + oy * r, rr * r, col, outline, 4)
        for ox, oy, rr in ((0, 0, 1.0), (-0.62, 0.18, 0.66), (0.62, 0.16, 0.7),
                           (-0.3, -0.42, 0.62), (0.34, -0.4, 0.6), (0, 0.34, 0.72)):
            self.circle(cx + ox * r, cy + oy * r, rr * r, col)

    def save(self, path):
        # 2x2 box downsample, then PNG (filter 0 rows, zlib IDAT).
        buf = self.buf
        raw = bytearray()
        for y in range(OUT):
            raw.append(0)
            r0 = (2 * y) * N * 3
            r1 = (2 * y + 1) * N * 3
            for x in range(OUT):
                i = r0 + 6 * x; j = r1 + 6 * x
                raw.append((buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2)
                raw.append((buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2)
                raw.append((buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2)
        def chunk(tag, data):
            return (struct.pack('>I', len(data)) + tag + data +
                    struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))
        png = (b'\x89PNG\r\n\x1a\n' +
               chunk(b'IHDR', struct.pack('>IIBBBBB', OUT, OUT, 8, 2, 0, 0, 0)) +
               chunk(b'IDAT', zlib.compress(bytes(raw), 6)) +
               chunk(b'IEND', b''))
        folder = os.path.dirname(os.path.abspath(path))
        os.makedirs(folder, exist_ok=True)
        with open(path, 'wb') as fh:
            fh.write(png)


BG = '#f7e3c3'
INK = C('#4a2c1a'); WALL = C('#f7e3c3'); WALL2 = C('#f2d5a8')
FLOOR = C('#b5793f'); FLOOR2 = C('#a66a34'); RUG = C('#2e7d7b'); RUG2 = C('#3a9a94')
SOFA = C('#38618c'); SOFA_D = C('#2c4e73'); SOFA_L = C('#4a76a3')
GOLD = C('#e8a94e'); GOLD_D = C('#c97f2e'); CREAM = C('#fdf3dd')
FLUFF = C('#ffffff'); FLUFF_S = C('#e9e2d2'); NOSE = C('#33241c')
PINK = C('#e88ca0'); RED = C('#c94f4f')

def draw(cv):
    # --- room ---
    cv.rect(0, 0, 1024, 700, WALL)
    cv.rect(0, 640, 1024, 384, FLOOR)
    for i, y in enumerate(range(700, 1024, 62)):
        cv.rect(0, y, 1024, 7, FLOOR2)
    for x in range(60, 1024, 190):
        cv.rect(x, 640, 7, 384, FLOOR2)
    cv.rect(0, 628, 1024, 16, WALL2)                      # skirting
    # picture frame, tilted by the blast
    cv.poly([(96, 96), (286, 74), (302, 238), (112, 262)], C('#8a5a33'), INK, 6)
    cv.poly([(122, 118), (264, 100), (276, 216), (136, 236)], C('#bfe0e8'))
    cv.circle(228, 140, 24, C('#f6c453'))
    cv.poly([(136, 236), (196, 168), (244, 214), (268, 186), (276, 216)], C('#5d9c6e'))
    # rug
    cv.ellipse(512, 892, 452, 118, RUG, INK, 6)
    cv.ellipse(512, 892, 372, 88, RUG2)
    cv.ellipse(512, 892, 286, 60, RUG)

    # --- sofa, exploded ---
    cv.rrect(118, 300, 788, 330, 56, SOFA, INK, 7)        # back
    cv.rrect(150, 332, 330, 250, 40, SOFA_L, INK, 6)      # intact cushion
    cv.poly([(196, 470), (262, 512), (204, 556), (238, 512)], SOFA_D, INK, 5)  # torn flap
    cv.puff(252, 516, 34, FLUFF, FLUFF_S)
    cv.rrect(512, 332, 362, 250, 40, SOFA_D, INK, 6)      # burst cushion base
    # torn hole with stuffing erupting
    cv.ellipse(694, 452, 138, 104, C('#1f3852'), INK, 6)
    cv.poly([(588, 392), (652, 452), (596, 512), (640, 452)], SOFA_L, INK, 5)
    cv.poly([(800, 396), (738, 458), (796, 514), (748, 454)], SOFA_L, INK, 5)
    cv.puff(694, 430, 96, FLUFF, FLUFF_S)
    cv.puff(612, 500, 58, FLUFF, FLUFF_S)
    cv.puff(782, 498, 62, FLUFF, FLUFF_S)
    cv.puff(700, 340, 52, FLUFF, FLUFF_S)
    # seat + arms
    cv.rrect(150, 560, 724, 108, 34, SOFA, INK, 7)
    cv.rrect(84, 420, 128, 268, 48, SOFA_D, INK, 7)
    cv.rrect(812, 420, 128, 268, 48, SOFA_D, INK, 7)
    cv.rrect(84, 420, 128, 66, 32, SOFA_L, INK, 6)
    cv.rrect(812, 420, 128, 66, 32, SOFA_L, INK, 6)
    cv.rect(150, 668, 40, 44, C('#6b4423')); cv.rect(834, 668, 40, 44, C('#6b4423'))
    # chewed cushion chunk on the floor, bite taken out
    cv.rrect(118, 764, 196, 104, 30, RED, INK, 6)
    cv.circle(314, 792, 34, RUG); cv.circle(300, 838, 28, RUG)
    cv.puff(226, 762, 44, FLUFF, FLUFF_S)

    # fluff everywhere: floor drifts + airborne bits
    for cx, cy, r in ((168, 918, 62), (330, 956, 54), (852, 924, 68),
                      (716, 966, 50), (920, 830, 46), (96, 824, 40)):
        cv.puff(cx, cy, r, FLUFF, FLUFF_S)
    for cx, cy, r in ((430, 250, 30), (880, 262, 36), (952, 392, 28),
                      (356, 368, 24), (560, 196, 26), (792, 176, 30), (120, 470, 26)):
        cv.puff(cx, cy, r, FLUFF, FLUFF_S)

    # --- the dog: sitting proudly, evidence everywhere ---
    # tail curled out to the right, fluff stuck to it
    cv.arc(668, 846, 118, 62, 52, GOLD_D, 300, 130)
    cv.arc(668, 846, 118, 62, 34, GOLD, 300, 130)
    # hind legs splayed
    cv.ellipse(356, 842, 96, 66, GOLD, INK, 6)
    cv.ellipse(668, 842, 96, 66, GOLD, INK, 6)
    cv.ellipse(330, 902, 74, 36, GOLD, INK, 6)
    cv.ellipse(694, 902, 74, 36, GOLD, INK, 6)
    for x in (300, 336, 664, 700):
        cv.line(x, 884, x, 912, 7, GOLD_D)
    # body, chest out
    cv.ellipse(512, 716, 168, 196, GOLD, INK, 7)
    cv.ellipse(512, 742, 104, 150, CREAM)
    # front legs planted straight, paws together
    cv.rrect(424, 742, 62, 168, 28, GOLD, INK, 6)
    cv.rrect(538, 742, 62, 168, 28, GOLD, INK, 6)
    cv.ellipse(455, 918, 52, 30, GOLD, INK, 6)
    cv.ellipse(569, 918, 52, 30, GOLD, INK, 6)
    for x in (438, 468, 552, 582):
        cv.line(x, 902, x, 930, 7, GOLD_D)
    cv.puff(596, 884, 34, FLUFF, FLUFF_S)                 # fluff on paw
    cv.puff(768, 640, 52, FLUFF, FLUFF_S)                 # stuffing spilling off seat
    cv.puff(676, 668, 40, FLUFF, FLUFF_S)

    # head held high
    cv.ellipse(392, 452, 62, 118, GOLD_D, INK, 6)         # ears
    cv.ellipse(632, 452, 62, 118, GOLD_D, INK, 6)
    cv.ellipse(512, 448, 148, 134, GOLD, INK, 7)
    cv.ellipse(512, 520, 92, 66, CREAM)                   # muzzle
    cv.ellipse(512, 492, 40, 28, NOSE, INK, 4)
    cv.ellipse(498, 482, 13, 8, C('#7a6a5f'))
    cv.line(512, 518, 512, 540, 7, INK)
    cv.arc(486, 528, 27, 18, 7, INK, 20, 160)             # flat innocent mouth
    cv.arc(538, 528, 27, 18, 7, INK, 20, 160)
    cv.ellipse(512, 566, 26, 14, PINK, INK, 4)            # tongue tip, casual
    # eyes averted hard to his left, brows raised
    for cx in (448, 576):
        cv.ellipse(cx, 428, 30, 34, C('#ffffff'), INK, 5)
        cv.circle(cx - 15, 418, 14, NOSE)
        cv.circle(cx - 20, 412, 5, C('#ffffff'))
    cv.arc(448, 388, 38, 20, 10, GOLD_D, 200, 335)
    cv.arc(576, 388, 38, 20, 10, GOLD_D, 205, 340)
    cv.ellipse(404, 500, 26, 16, PINK)                    # guilty blush
    cv.ellipse(620, 500, 26, 16, PINK)
    cv.puff(566, 330, 42, FLUFF, FLUFF_S)                 # fluff crown
    cv.puff(404, 556, 28, FLUFF, FLUFF_S)                 # fluff on cheek
    # collar, tag swinging
    cv.arc(512, 556, 118, 66, 26, RED, 25, 155)
    cv.circle(512, 630, 20, C('#f6c453'), INK, 5)
    cv.circle(512, 630, 8, C('#d99a26'))


def main():
    cv = Canvas(C(BG))
    draw(cv)
    out = os.environ.get('OUTPUT_PATH') or '/output/entry.png'
    cv.save(out)
    print('wrote', out)

if __name__ == '__main__':
    main()
