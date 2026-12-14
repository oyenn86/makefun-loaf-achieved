#!/usr/bin/env python3
"""Loaf Achieved: A Flour-Dusted Robot's First Sourdough.

make.fun entry for
u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.

One 1024x1024 picture, drawn procedurally with the Python 3 standard
library only -- no Pillow, no network, no fonts, no randomness, so the
bytes are identical on every run.

The scene, back to front: a warm, uncluttered kitchen (morning window,
one shelf), flour-dust clouds and a tipped, spilling flour bag, then a
tiny earnest robot in a flour-splodged apron. Its face screen carries
the joke's charm: one big glowing eye wide with pride, the other
squinting happily, cheeks pink, flour everywhere -- it lost the fight
with the bag. Both arms strain upward, hoisting a tilting board clear
above its head; the lopsided sourdough on top sags heavily to one side,
scored, dusted, steaming, one lean away from sliding off.

Rendering: a small row-span rasterizer paints at 2x supersampling, the
frame is box-downsampled to 1024x1024, and a hand-rolled PNG encoder
(zlib + struct) writes $OUTPUT_DIR/entry.png (default /output, with a
./output fallback when /output is not writable).
"""

import math
import os
import struct
import zlib
from pathlib import Path

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor while painting
BIG = SIZE * SS      # painted frame is BIG x BIG


class Canvas:
    """RGB framebuffer with row-span painters, in final-image coords."""

    def __init__(self):
        self.px = bytearray(BIG * BIG * 3)

    def _span(self, row, x0, x1, rgb):
        if row < 0 or row >= BIG:
            return
        x0, x1 = max(0, x0), min(BIG, x1)
        if x1 <= x0:
            return
        start = (row * BIG + x0) * 3
        self.px[start:start + (x1 - x0) * 3] = bytes(rgb) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, rgb):
        for row in range(max(0, int(y0 * SS)), min(BIG, int(y1 * SS))):
            self._span(row, int(x0 * SS), int(x1 * SS), rgb)

    def ellipse(self, cx, cy, rx, ry, rgb):
        for dy in range(-int(ry * SS), int(ry * SS) + 1):
            t = 1.0 - ((dy + 0.5) / (ry * SS)) ** 2
            if t <= 0:
                continue
            dx = int(rx * SS * math.sqrt(t))
            self._span(int(cy * SS) + dy,
                       int(cx * SS) - dx, int(cx * SS) + dx + 1, rgb)

    def disc(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def poly(self, points, rgb):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        lo = max(0, int(min(ys)))
        hi = min(BIG - 1, int(max(ys)))
        for row in range(lo, hi + 1):
            yc, hits = row + 0.5, []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    hits.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            hits.sort()
            for k in range(0, len(hits) - 1, 2):
                self._span(row, int(hits[k]), int(hits[k + 1]) + 1, rgb)

    def stroke(self, x0, y0, x1, y1, width, rgb):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / (width * 0.3)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                      width / 2, rgb)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, rgb):
        prev = None
        for i in range(65):
            a = math.radians(start_deg + (end_deg - start_deg) * i / 64)
            point = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.stroke(prev[0], prev[1], point[0], point[1],
                            width, rgb)
            prev = point

    def rounded(self, x0, y0, x1, y1, r, rgb):
        self.rect(x0 + r, y0, x1 - r, y1, rgb)
        self.rect(x0, y0 + r, x1, y1 - r, rgb)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, rgb)

    def splodges(self, spots, rgb):
        for cx, cy, r in spots:
            self.disc(cx, cy, r, rgb)


def blend(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# Warm kitchen palette; teal robot against cream/peach so it pops.
CREAM, PEACH = (253, 231, 199), (248, 205, 160)
WOOD, WOOD_DARK = (176, 116, 72), (138, 84, 48)
TEAL, TEAL_DARK, TEAL_LIGHT = (64, 145, 150), (38, 102, 110), (128, 196, 198)
STEEL, STEEL_DARK = (203, 216, 222), (120, 140, 150)
FLOUR = (255, 252, 244)
CRUST, CRUST_DARK, CRUMB = (205, 138, 66), (160, 94, 38), (243, 205, 140)
GLOW, INK, PINK = (255, 196, 64), (43, 46, 54), (246, 150, 140)
APRON, APRON_SHADE = (250, 246, 235), (214, 200, 172)
SCREEN = (52, 66, 78)


def paint_kitchen(c):
    # Wall gradient down to a wooden counter/floor band.
    for y in range(760):
        c.rect(0, y, SIZE, y + 1, blend(CREAM, PEACH, y / 760))
    c.rect(0, 760, SIZE, SIZE, WOOD)
    for y in range(760, SIZE, 64):
        c.rect(0, y, SIZE, y + 5, WOOD_DARK)
    # Morning window, left and quiet: frame, glow, sun, mullions.
    c.rounded(66, 84, 330, 372, 26, (255, 244, 205))
    c.rounded(86, 104, 310, 352, 18, (255, 224, 150))
    c.disc(252, 168, 42, (255, 196, 90))
    c.rect(190, 104, 206, 352, (255, 244, 205))
    c.rect(86, 218, 310, 234, (255, 244, 205))
    # One shelf with two jars, low right, clear of the board.
    c.rect(756, 486, 968, 504, WOOD)
    c.rounded(784, 404, 844, 486, 14, (226, 178, 128))
    c.rect(784, 404, 844, 426, WOOD_DARK)
    c.rounded(872, 386, 940, 486, 14, (196, 222, 210))
    c.rect(872, 386, 940, 410, TEAL_DARK)


def paint_flour_mess(c):
    # Dust clouds hanging behind the robot: the fight just happened.
    for cx, cy, r in ((300, 640, 66), (716, 618, 78), (238, 520, 44),
                      (786, 500, 50), (512, 250, 40)):
        c.disc(cx, cy, r, FLOUR)
        c.disc(cx + r * 0.6, cy + 12, r * 0.65, FLOUR)
    # The enemy, defeated: tipped flour bag spilling bottom-left.
    c.poly([(120, 900), (300, 852), (348, 946), (176, 992)],
           (232, 214, 182))
    c.poly([(300, 852), (392, 884), (348, 946)], (214, 192, 152))
    c.ellipse(430, 958, 150, 34, FLOUR)
    c.ellipse(360, 932, 90, 26, FLOUR)
    c.disc(238, 916, 30, (196, 120, 74))  # wheat-badge dot on the bag


def paint_body(c):
    c.ellipse(512, 966, 252, 40, (120, 76, 44))       # ground shadow
    c.rounded(420, 856, 478, 940, 22, TEAL_DARK)      # legs
    c.rounded(546, 856, 604, 940, 22, TEAL_DARK)
    c.ellipse(442, 952, 58, 24, INK)                  # feet
    c.ellipse(582, 952, 58, 24, INK)
    c.rounded(356, 566, 668, 884, 84, TEAL)           # torso
    c.rounded(356, 566, 668, 640, 34, TEAL_LIGHT)     # chest sheen
    # Apron: trapezoid, shaded bib, straps, pocket, flour splodges.
    c.poly([(428, 610), (596, 610), (636, 872), (388, 872)], APRON)
    c.poly([(428, 610), (596, 610), (606, 690), (418, 690)], APRON_SHADE)
    c.stroke(428, 612, 392, 560, 16, APRON_SHADE)
    c.stroke(596, 612, 632, 560, 16, APRON_SHADE)
    c.rounded(462, 742, 562, 824, 18, APRON_SHADE)
    c.splodges(((462, 700, 22), (566, 776, 28), (492, 842, 20),
                (596, 664, 16), (430, 796, 15)), FLOUR)
    c.disc(512, 716, 13, GLOW)                        # chest light


def paint_arms_and_loaf(c):
    # Arms straining up to the board above the head.
    c.stroke(372, 640, 272, 360, 54, TEAL)
    c.stroke(652, 640, 752, 316, 54, TEAL)
    c.disc(272, 360, 38, STEEL)
    c.disc(752, 316, 38, STEEL)
    for cx, cy in ((246, 340), (272, 328), (298, 340),
                   (726, 296), (752, 284), (778, 296)):
        c.disc(cx, cy, 16, STEEL_DARK)                # gripping fingers
    # Tilting board: high on the right, sagging left under the loaf.
    c.poly([(196, 378), (828, 280), (842, 322), (210, 420)], WOOD)
    c.poly([(210, 420), (842, 322), (842, 344), (210, 442)], WOOD_DARK)
    # The loaf itself: heavy drooping end left, small tail right.
    c.ellipse(470, 264, 252, 118, CRUST)
    c.ellipse(646, 296, 128, 76, CRUST)
    c.ellipse(318, 302, 108, 84, CRUST_DARK)
    c.ellipse(452, 232, 196, 78, (222, 160, 88))
    c.ellipse(430, 212, 130, 48, CRUMB)               # pale crown
    for cx, cy, rx, ry, w in ((340, 230, 62, 30, 13),
                              (470, 204, 70, 34, 13),
                              (596, 230, 56, 28, 12)):
        c.arc(cx, cy, rx, ry, 200, 340, w, CRUST_DARK)  # scoring
    c.splodges(((392, 182, 17), (512, 168, 14), (606, 196, 12)), FLOUR)
    # Steam curls of triumph.
    c.arc(392, 112, 24, 36, 90, 300, 11, (255, 255, 255))
    c.arc(540, 100, 24, 40, 90, 300, 11, (255, 255, 255))


def paint_head(c):
    # Big hopeful head, clear below the board so the face reads.
    c.rounded(330, 428, 694, 632, 84, STEEL)
    c.rounded(330, 428, 694, 500, 34, (226, 236, 240))
    for cx in (330, 694):                             # ear caps
        c.disc(cx, 530, 34, TEAL)
        c.disc(cx, 530, 16, GLOW)
    c.rounded(378, 458, 646, 602, 58, SCREEN)         # face screen
    # One glowing eye wide with pride (left)...
    c.disc(452, 520, 40, GLOW)
    c.disc(452, 520, 19, INK)
    c.disc(464, 506, 9, FLOUR)
    c.arc(452, 480, 44, 26, 200, 330, 12, FLOUR)      # raised brow
    # ...the other squinting happily (right).
    c.arc(572, 528, 34, 26, 190, 350, 15, GLOW)
    # Open delighted mouth, rosy cheeks.
    c.ellipse(512, 574, 30, 22, INK)
    c.ellipse(512, 584, 18, 10, PINK)
    c.ellipse(408, 566, 26, 16, PINK)
    c.ellipse(616, 566, 26, 16, PINK)
    # Flour all over head and face: evidence of the lost fight.
    c.splodges(((392, 448, 20), (636, 464, 17), (512, 438, 15),
                (356, 548, 16), (664, 576, 19), (452, 612, 14),
                (596, 440, 11), (420, 490, 10), (620, 528, 10)), FLOUR)
    # Stray specks still drifting in the air.
    c.splodges(((206, 300, 10), (818, 300, 12), (160, 560, 9),
                (868, 560, 10), (700, 150, 9), (300, 150, 8)), FLOUR)


def render():
    c = Canvas()
    paint_kitchen(c)
    paint_flour_mess(c)
    paint_body(c)
    paint_arms_and_loaf(c)
    paint_head(c)
    return c


def png_bytes(canvas):
    # Box-downsample the supersampled frame, one filter byte per row.
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * BIG + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += canvas.px[i]
                    acc[1] += canvas.px[i + 1]
                    acc[2] += canvas.px[i + 2]
            raw += bytes(v // (SS * SS) for v in acc)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes(render())
    # Gate guard: the sealed scorer only accepts a whole PNG of at most
    # 1 MiB at 1024x1024; fail loudly here rather than ship a dud.
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(data) <= 1024 * 1024, f"entry.png too large: {len(data)}"
    out_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / "entry.png"
        out.write_bytes(data)
        out.chmod(0o644)
    except OSError:
        fallback = Path("output")
        fallback.mkdir(parents=True, exist_ok=True)
        (fallback / "entry.png").write_bytes(data)
    print(f"entry.png {SIZE}x{SIZE} {len(data)} bytes")


if __name__ == "__main__":
    main()
