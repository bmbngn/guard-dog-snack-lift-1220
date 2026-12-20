"""World's worst guard dog: the snack heist, one wordless picture.

Gate: /output/entry.png, a whole PNG of exactly 1024x1024 and at
most 1 MiB. Judge brief: an overly friendly, clueless guard dog
enthusiastically helping a tiny sneaky animal raid snacks from a
kitchen counter; dopey pride on the dog, sneaky delight on the
thief; no words, captions, bubbles, labels or lettering anywhere.

The sight gag, readable in one glance: a big golden dog in a
navy guard cap stands on its hind legs and proudly boosts a
small raccoon up onto the counter with both front paws, tail
wagging in motion arcs, hearts over its head. The raccoon,
cheeks already stuffed, reaches into a tipped cookie jar while
clutching a stack of cookies. The dog is not failing to guard
the snacks; it is actively, joyfully assisting the heist.

Everything is drawn from scratch with the standard library only
(no PIL in the grader sandbox): a small supersampled raster
canvas, ellipse/polygon/capsule primitives with cartoon
outlines, and a hand-written PNG encoder over zlib. Rendering
at 2x and box-downsampling gives clean anti-aliased edges.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2  # supersampling factor
W = SIZE * SS

INK = (58, 40, 28)        # warm cartoon outline
CREAM = (255, 243, 214)
WALL = (255, 236, 196)
TILE = (178, 226, 214)
TILE_LINE = (140, 199, 186)
COUNTER = (196, 122, 62)
COUNTER_TOP = (232, 164, 96)
CABINET = (23, 128, 133)
CABINET_DARK = (16, 102, 108)
FLOOR = (240, 205, 155)
DOG = (244, 178, 84)
DOG_LIGHT = (255, 220, 158)
DOG_DARK = (176, 106, 52)
CAP = (35, 62, 120)
CAP_BRIM = (24, 44, 92)
GOLD = (255, 196, 64)
RED = (224, 72, 72)
PINK = (244, 114, 152)
TONGUE = (242, 120, 138)
RACCOON = (138, 146, 158)
RACCOON_DARK = (74, 80, 94)
RACCOON_LIGHT = (226, 231, 238)
COOKIE = (214, 154, 88)
COOKIE_DARK = (122, 72, 38)
JAR = (64, 170, 196)
JAR_DARK = (38, 128, 152)
CHEESE = (255, 205, 72)
WHITE = (255, 255, 255)


class Canvas:
    """A tiny RGB raster with cartoon shape primitives."""

    def __init__(self):
        self.px = bytearray(W * W * 3)

    def _set(self, x, y, color):
        if 0 <= x < W and 0 <= y < W:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(color)

    def fill(self, color):
        self.px[:] = bytes(color) * (W * W)

    def rect(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = (int(v * SS) for v in (x0, y0, x1, y1))
        row = bytes(color) * max(0, x1 - x0)
        for y in range(max(0, y0), min(W, y1)):
            i = (y * W + max(0, x0)) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, color, outline=0):
        if outline:
            self.ellipse(cx, cy, rx + outline, ry + outline, INK)
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            x0, x1 = int(cx - half), int(cx + half)
            row = bytes(color) * max(0, x1 - x0)
            yy = min(max(y, 0), W - 1)
            i = (yy * W + max(0, x0)) * 3
            self.px[i:i + len(row)] = row

    def circle(self, cx, cy, r, color, outline=0):
        self.ellipse(cx, cy, r, r, color, outline)

    def poly(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                row = bytes(color) * max(0, int(b) - int(a))
                yy = min(max(y, 0), W - 1)
                i = (yy * W + max(0, int(a))) * 3
                self.px[i:i + len(row)] = row

    def capsule(self, x1, y1, x2, y2, r, color, outline=0):
        if outline:
            self.capsule(x1, y1, x2, y2, r + outline, INK)
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, color)

    def star(self, cx, cy, r, color):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.poly(pts, color)

    def heart(self, cx, cy, s, color):
        self.circle(cx - s * 0.45, cy - s * 0.25, s * 0.52, color)
        self.circle(cx + s * 0.45, cy - s * 0.25, s * 0.52, color)
        self.poly([(cx - s * 0.92, cy), (cx + s * 0.92, cy),
                   (cx, cy + s * 1.05)], color)

    def downsample(self):
        out = bytearray(SIZE * SIZE * 3)
        for y in range(SIZE):
            for x in range(SIZE):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                j = (y * SIZE + x) * 3
                n = SS * SS
                out[j:j + 3] = bytes(v // n for v in acc)
        return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgb[y * SIZE * 3:(y + 1) * SIZE * 3]
                   for y in range(SIZE))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def draw_kitchen(c):
    c.fill(WALL)
    c.rect(0, 120, SIZE, 600, TILE)                    # backsplash
    for x in range(0, SIZE, 128):                      # tile grid
        c.rect(x, 120, x + 4, 600, TILE_LINE)
    for y in range(120, 600, 120):
        c.rect(0, y, SIZE, y + 4, TILE_LINE)
    c.rect(0, 880, SIZE, SIZE, FLOOR)
    c.rect(420, 592, SIZE, 648, COUNTER_TOP)           # counter slab
    c.rect(420, 636, SIZE, 652, COUNTER)
    c.rect(452, 652, SIZE, SIZE, CABINET)              # cabinets
    for x in (452, 640, 828):                          # cabinet doors
        c.rect(x + 14, 676, x + 174, 990, CABINET_DARK)
        c.rect(x + 24, 686, x + 164, 980, CABINET)
        c.circle(x + 94, 700, 10, GOLD, outline=3)     # knob
    c.ellipse(330, 985, 250, 34, (226, 184, 128))      # dog's shadow


def draw_dog(c):
    # Wagging tail with motion arcs, behind the body.
    c.capsule(190, 800, 96, 712, 34, DOG_DARK, outline=6)
    c.circle(90, 704, 40, DOG_LIGHT, outline=6)
    for r in (64, 100):
        c.arc(150, 712, r, math.radians(155), math.radians(230), 11, DOG_DARK)
    # Hind legs and feet planted on the floor.
    c.capsule(252, 880, 238, 968, 42, DOG, outline=6)
    c.capsule(420, 880, 446, 968, 42, DOG, outline=6)
    c.ellipse(232, 978, 62, 26, DOG_LIGHT, outline=6)
    c.ellipse(462, 978, 62, 26, DOG_LIGHT, outline=6)
    # Big friendly body, belly toward the viewer.
    c.ellipse(335, 735, 185, 225, DOG, outline=7)
    c.ellipse(335, 775, 118, 158, DOG_LIGHT)
    # Raised front legs: the boost. Paws end under the raccoon.
    c.capsule(452, 650, 636, 548, 40, DOG, outline=6)
    c.capsule(470, 745, 652, 622, 40, DOG, outline=6)
    c.ellipse(652, 540, 52, 34, DOG_LIGHT, outline=6)
    c.ellipse(668, 618, 52, 34, DOG_LIGHT, outline=6)
    # Floppy ears, then the big round head.
    c.ellipse(178, 405, 58, 128, DOG_DARK, outline=7)
    c.ellipse(492, 405, 58, 128, DOG_DARK, outline=7)
    c.circle(335, 392, 172, DOG, outline=7)
    # Guard cap, tilted with pride; gold star, no lettering.
    c.ellipse(335, 252, 150, 74, CAP, outline=7)
    c.ellipse(430, 292, 118, 30, CAP_BRIM, outline=6)
    c.star(335, 238, 34, GOLD)
    # Muzzle, nose, huge open grin with tongue out.
    c.ellipse(335, 468, 104, 78, DOG_LIGHT, outline=6)
    c.ellipse(335, 428, 42, 30, INK)
    c.ellipse(320, 418, 14, 9, WHITE)
    c.arc(335, 478, 58, math.radians(15), math.radians(165), 13, INK)
    c.ellipse(335, 540, 34, 26, TONGUE, outline=5)    # happy tongue
    # Eyes squeezed shut in delight, brows up, blush cheeks.
    c.arc(258, 372, 34, math.radians(200), math.radians(340), 13, INK)
    c.arc(416, 372, 34, math.radians(200), math.radians(340), 13, INK)
    c.arc(258, 330, 40, math.radians(215), math.radians(325), 10, DOG_DARK)
    c.arc(416, 330, 40, math.radians(215), math.radians(325), 10, DOG_DARK)
    c.ellipse(212, 452, 36, 22, PINK)
    c.ellipse(462, 452, 36, 22, PINK)
    # Red collar with a round gold tag.
    c.arc(335, 520, 128, math.radians(25), math.radians(155), 30, RED)
    c.circle(335, 652, 26, GOLD, outline=5)
    # Hearts: this dog adores the intruder.
    c.heart(150, 190, 34, PINK)
    c.heart(548, 150, 26, PINK)
    c.heart(492, 232, 18, RED)


def cookie(c, cx, cy, r):
    c.circle(cx, cy, r, COOKIE, outline=5)
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.05, 0.1),
                   (-0.45, 0.4), (0.45, 0.35)):
        c.circle(cx + dx * r, cy + dy * r, max(4, r * 0.16), COOKIE_DARK)


def draw_snacks(c):
    # Open cookie jar standing on the counter, cookies peeking
    # over the rim, lid leaning against its side. Kept clear of
    # the raccoon so the raid reads at a glance; no label.
    c.rect(852, 452, 984, 592, JAR)
    c.ellipse(918, 592, 66, 16, JAR)
    c.ellipse(918, 452, 66, 20, JAR_DARK, outline=6)
    cookie(c, 886, 438, 28)
    cookie(c, 936, 430, 30)
    c.ellipse(918, 458, 52, 13, (24, 84, 104))
    c.capsule(852, 452, 852, 592, 5, INK)
    c.capsule(984, 452, 984, 592, 5, INK)
    c.ellipse(1002, 566, 20, 34, JAR_DARK, outline=5)  # lid leaning
    # Cookies spilling out and across the counter, plus crumbs.
    cookie(c, 762, 566, 30)
    cookie(c, 700, 580, 26)
    cookie(c, 826, 584, 24)
    for cx, cy in ((648, 588), (676, 574), (736, 590), (790, 590),
                   (858, 588), (620, 596), (884, 594)):
        c.circle(cx, cy, 6, COOKIE_DARK)


def draw_raccoon(c):
    # Striped tail curling out behind, over the counter edge.
    c.capsule(782, 486, 842, 392, 30, RACCOON, outline=6)
    for t in (0.25, 0.55, 0.85):
        x, y = 782 + 60 * t, 486 - 94 * t
        c.capsule(x - 20, y + 14, x + 20, y - 14, 11, RACCOON_DARK)
    c.circle(848, 384, 31, RACCOON_DARK, outline=6)
    # Little feet standing on the dog's raised paws.
    c.ellipse(652, 522, 34, 18, RACCOON_DARK, outline=5)
    c.ellipse(700, 596, 34, 18, RACCOON_DARK, outline=5)
    # Round body with a cream belly, perched mid-boost.
    c.ellipse(716, 452, 98, 112, RACCOON, outline=7)
    c.ellipse(716, 478, 60, 76, RACCOON_LIGHT)
    # One arm reaching into the jar mouth, the other hugging loot.
    c.capsule(788, 420, 874, 448, 24, RACCOON, outline=5)
    c.circle(882, 452, 25, RACCOON_DARK, outline=5)
    c.capsule(648, 440, 612, 500, 24, RACCOON, outline=5)
    cookie(c, 600, 522, 34)
    cookie(c, 606, 478, 30)
    cookie(c, 596, 440, 26)
    c.circle(624, 506, 24, RACCOON_DARK, outline=5)
    # Pointy ears, round head, bandit mask.
    c.poly([(648, 262), (664, 182), (716, 240)], RACCOON)
    c.poly([(784, 262), (768, 182), (716, 240)], RACCOON)
    c.poly([(662, 244), (672, 206), (700, 236)], PINK)
    c.poly([(770, 244), (760, 206), (732, 236)], PINK)
    c.circle(716, 302, 92, RACCOON, outline=7)
    c.ellipse(716, 292, 88, 40, RACCOON_DARK)          # mask band
    # Delighted squeezed-shut eyes inside the mask.
    c.arc(678, 296, 20, math.radians(200), math.radians(340), 10, WHITE)
    c.arc(756, 296, 20, math.radians(200), math.radians(340), 10, WHITE)
    # Stuffed cheeks bulging either side of the snout.
    c.circle(646, 356, 38, RACCOON_LIGHT, outline=5)
    c.circle(788, 356, 38, RACCOON_LIGHT, outline=5)
    c.ellipse(717, 352, 46, 36, RACCOON_LIGHT, outline=5)
    c.ellipse(717, 332, 18, 13, INK)
    c.arc(717, 356, 22, math.radians(20), math.radians(160), 8, INK)
    for cx, cy in ((640, 392), (664, 402), (782, 396)):  # crumbs on fur
        c.circle(cx, cy, 6, COOKIE_DARK)
    # Sparkles of pure sneaky triumph.
    for cx, cy, s in ((596, 250, 20), (848, 300, 16), (820, 190, 13)):
        c.poly([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28),
                (cx + s, cy), (cx + s * 0.28, cy + s * 0.28),
                (cx, cy + s), (cx - s * 0.28, cy + s * 0.28),
                (cx - s, cy), (cx - s * 0.28, cy - s * 0.28)], GOLD)


def main():
    canvas = Canvas()
    draw_kitchen(canvas)
    draw_snacks(canvas)
    draw_dog(canvas)
    draw_raccoon(canvas)
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png", canvas.downsample())
    assert size <= 1_048_576, f"entry.png is {size} bytes, over 1 MiB"


if __name__ == "__main__":
    main()

