# SPDX-License-Identifier: MIT
"""The Snack Elevator - a wordless 1024x1024 picture, stdlib only.

A huge, proud guard dog works a rope-and-pulley "elevator" that lowers a
basket of snacks from the kitchen counter to a tiny raccoon waiting in a
shopping cart.  No lettering anywhere: pride, rope, basket and cart carry
the joke.  Drawn with a tiny scanline rasteriser + a hand-rolled PNG
encoder, so it runs in a bare Python sandbox with no third-party deps.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
INK = (74, 42, 28)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0)); x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, col)

    def ellipse(self, cx, cy, rx, ry, col, outline=0, rot=0.0):
        if outline:
            self.ellipse(cx, cy, rx + outline, ry + outline, INK, 0, rot)
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.hypot(rx, ry) + 2
        for y in range(int(cy - ext), int(cy + ext) + 1):
            dy = y - cy
            # x-extent of the (possibly rotated) ellipse on this scanline
            # solve quadratic in dx
            a = (ca / rx) ** 2 + (sa / ry) ** 2
            b = 2 * dy * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
            c = (sa * dy / rx) ** 2 + (ca * dy / ry) ** 2 - 1
            disc = b * b - 4 * a * c
            if disc < 0:
                continue
            root = math.sqrt(disc)
            self.span(y, cx + (-b - root) / (2 * a), cx + (-b + root) / (2 * a), col)

    def circle(self, cx, cy, r, col, outline=0):
        self.ellipse(cx, cy, r, r, col, outline)

    def poly(self, pts, col, outline=0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], col)
        if outline:
            n = len(pts)
            for i in range(n):
                self.line(pts[i], pts[(i + 1) % n], outline, INK)

    def line(self, p, q, w, col):
        dist = math.hypot(q[0] - p[0], q[1] - p[1])
        steps = max(1, int(dist / max(1.0, w * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, w / 2, col)

    def arc(self, cx, cy, r, a0, a1, w, col):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pt = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev, pt, w, col)
            prev = pt

    def curve(self, p0, p1, p2, w, col):
        prev = p0
        for i in range(1, 33):
            t = i / 32
            pt = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                  (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            self.line(prev, pt, w, col)
            prev = pt

    def save_png(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
                       for y in range(self.h))

        def chunk(tag, data):
            body = tag + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


def snack_bag(c, x, y, w, h, col, stripe):
    """A crinkly snack packet (no lettering) centred at x, top at y."""
    c.poly([(x - w / 2, y + 14), (x - w / 2 + 8, y), (x + w / 2 - 8, y),
            (x + w / 2, y + 14), (x + w / 2 - 6, y + h), (x - w / 2 + 6, y + h)], col, 6)
    c.rect(x - w / 2 + 8, y + h * 0.42, x + w / 2 - 8, y + h * 0.42 + 16, stripe)
    c.circle(x, y + h * 0.68, w * 0.20, stripe, 4)


def cookie(c, x, y, r):
    c.circle(x, y, r, (196, 128, 62), 5)
    for dx, dy in [(-0.4, -0.3), (0.35, -0.45), (0.05, 0.1), (-0.45, 0.4), (0.45, 0.35)]:
        c.circle(x + dx * r, y + dy * r, r * 0.16, (92, 52, 30))


def draw():
    c = Canvas(W, H, (247, 214, 160))                      # warm kitchen wall
    # wall tiles (subtle grid) + floor
    for x in range(0, W, 128):
        c.rect(x, 0, x + 4, 838, (238, 198, 140))
    for y in range(0, 840, 128):
        c.rect(0, y, W, y + 4, (238, 198, 140))
    c.rect(0, 840, W, H, (176, 112, 70))
    for x in range(-200, W, 170):
        c.line((x, H), (x + 260, 840), 5, (150, 92, 54))
    c.rect(0, 832, W, 846, INK)

    # ---- kitchen counter on the right, raided snack jars on top ----
    c.rect(470, 404, W, 452, (250, 240, 220))              # counter slab
    c.rect(470, 404, W, 416, (255, 252, 244))
    c.rect(470, 444, W, 452, INK)
    c.rect(496, 452, W, 840, (38, 128, 130))               # teal cabinets
    for x in (496, 680, 864):
        c.rect(x, 452, x + 8, 840, (26, 96, 100))
    for x in (588, 772, 946):                              # knobs
        c.circle(x, 520, 13, (244, 190, 72), 4)
        c.rect(x - 58, 560, x + 58, 566, (26, 96, 100))
    # open cabinet door the dog has helpfully swung wide
    c.poly([(496, 452), (404, 512), (404, 806), (496, 840)], (52, 152, 154), 7)
    c.circle(440, 650, 12, (244, 190, 72), 4)
    # jars / packets left on the counter
    c.rect(884, 300, 968, 404, (255, 224, 150), )          # cookie jar glass
    c.poly([(884, 300), (968, 300), (968, 404), (884, 404)], (255, 224, 150), 6)
    cookie(c, 912, 356, 30); cookie(c, 944, 330, 26); cookie(c, 930, 384, 24)
    c.rect(876, 272, 976, 302, (214, 48, 49))              # jar lid ajar
    c.line((876, 302), (976, 302), 6, INK)

    # ---- the dog: huge, golden, sitting proud on the left ----
    GOLD = (238, 168, 74); CREAM = (255, 232, 190); BROWN = (150, 88, 44)
    # wagging tail with motion arcs
    c.curve((150, 780), (36, 700), (66, 540), 52, GOLD)
    c.arc(150, 640, 96, math.radians(150), math.radians(212), 9, INK)
    c.arc(150, 640, 126, math.radians(156), math.radians(206), 9, INK)
    # haunches + body
    c.ellipse(300, 700, 215, 225, GOLD, 8)
    c.ellipse(318, 730, 128, 168, CREAM)                   # chest/belly
    c.ellipse(150, 880, 105, 52, GOLD, 7)                  # back paws
    c.ellipse(462, 880, 105, 52, GOLD, 7)
    for x in (118, 152, 186, 430, 464, 498):
        c.line((x, 852), (x, 884), 6, INK)
    # raised front leg pulling the rope (drawn before head so paw reads)
    c.line((430, 640), (560, 430), 74, GOLD)
    c.line((430, 640), (560, 430), 74, GOLD)
    c.circle(566, 420, 52, GOLD, 7)                        # pulling paw
    # other front leg planted, chest out
    c.line((212, 660), (200, 850), 78, GOLD)
    c.line((176, 668), (166, 846), 7, INK)
    c.line((248, 668), (238, 846), 7, INK)
    c.ellipse(202, 868, 60, 34, GOLD, 7)
    for x in (182, 206, 230):
        c.line((x, 846), (x, 874), 6, INK)
    # floppy ears behind head
    c.ellipse(168, 330, 62, 150, BROWN, 7, rot=0.28)
    c.ellipse(452, 330, 62, 150, BROWN, 7, rot=-0.28)
    # head
    c.ellipse(310, 330, 168, 158, GOLD, 8)
    c.ellipse(310, 402, 104, 78, CREAM)                    # muzzle
    c.ellipse(310, 362, 42, 30, (58, 36, 30))              # nose
    c.ellipse(296, 352, 13, 8, (255, 255, 255))
    # enormous proud grin + tongue
    c.arc(310, 392, 74, math.radians(18), math.radians(162), 11, INK)
    c.ellipse(352, 470, 34, 52, (244, 120, 140), 6, rot=-0.25)
    c.line((352, 436), (358, 500), 5, (205, 82, 104))
    # happy closed-ish eyes glancing up at the basket, raised brows
    c.arc(238, 300, 30, math.radians(200), math.radians(340), 11, INK)
    c.arc(384, 300, 30, math.radians(200), math.radians(340), 11, INK)
    c.arc(238, 262, 34, math.radians(205), math.radians(320), 9, BROWN)
    c.arc(384, 262, 34, math.radians(220), math.radians(335), 9, BROWN)
    c.circle(196, 392, 30, (244, 150, 120))                # blush
    c.circle(426, 392, 30, (244, 150, 120))
    # guard cap, worn at a jaunty angle, gold badge (no lettering)
    c.poly([(196, 232), (220, 140), (400, 140), (424, 232)], (30, 52, 110), 7)
    c.ellipse(310, 238, 150, 30, (22, 38, 84), 6)          # brim
    c.circle(310, 182, 30, (250, 196, 64), 5)
    c.circle(310, 182, 13, (214, 140, 40))
    # collar + badge tag
    c.arc(310, 470, 128, math.radians(25), math.radians(155), 30, (214, 48, 49))
    c.circle(310, 596, 27, (250, 196, 64), 5)
    c.circle(310, 596, 11, (214, 140, 40))

    # ---- pulley screwed under a wall cabinet, rope to the dog's paw ----
    c.rect(612, 0, 1024, 118, (38, 128, 130))              # wall cabinet
    c.rect(612, 108, 1024, 122, INK)
    for x in (748, 884):
        c.rect(x, 0, x + 7, 108, (26, 96, 100))
    c.circle(680, 62, 11, (244, 190, 72), 4)
    c.circle(816, 62, 11, (244, 190, 72), 4)
    c.rect(742, 118, 778, 168, (110, 70, 44))              # pulley bracket
    c.line((742, 118), (778, 118), 7, INK)
    ROPE = (120, 82, 48)
    c.line((566, 420), (760, 196), 10, ROPE)               # rope: paw -> pulley
    c.line((760, 196), (760, 392), 10, ROPE)               # rope: pulley -> basket
    c.circle(760, 196, 40, (196, 140, 84), 7)              # pulley wheel
    c.circle(760, 196, 14, (110, 70, 44), 4)
    for a in (0.4, 2.5, 4.6):
        c.line((760, 196), (760 + 30 * math.cos(a), 196 + 30 * math.sin(a)), 7, (110, 70, 44))
    # rope wrapped round the pulling paw, toes gripping
    c.arc(566, 420, 44, math.radians(-70), math.radians(160), 10, ROPE)
    for dx in (-30, -4, 24):
        c.line((566 + dx, 386), (566 + dx, 416), 6, INK)

    # ---- the snack basket, mid-descent, overflowing ----
    snack_bag(c, 700, 356, 88, 110, (64, 170, 90), (255, 240, 170))
    snack_bag(c, 818, 348, 88, 118, (150, 84, 200), (255, 214, 90))
    cookie(c, 760, 398, 42)
    c.circle(664, 428, 30, (240, 130, 170), 5)             # donut escaping
    c.circle(664, 428, 11, (247, 214, 160), 3)
    c.poly([(648, 452), (872, 452), (838, 580), (682, 580)], (176, 112, 58), 7)
    for y in (488, 524, 558):                              # basket weave
        c.line((660, y), (860, y), 6, (140, 84, 40))
    for x in (700, 748, 796, 832):
        c.line((x, 456), (x - 8, 576), 6, (140, 84, 40))
    c.rect(640, 438, 880, 464, (150, 92, 46))
    c.line((640, 438), (880, 438), 7, INK)
    c.line((640, 464), (880, 464), 7, INK)
    c.line((760, 392), (656, 448), 8, ROPE)
    c.line((760, 392), (864, 448), 8, ROPE)
    c.circle(760, 392, 12, (110, 70, 44), 4)
    # motion ticks: the elevator is moving
    for x, y in ((616, 392), (604, 470), (904, 392), (916, 470)):
        c.line((x, y), (x, y + 44), 9, INK)

    # ---- tiny raccoon in a shopping cart, arms up, tail striped ----
    GREY = (128, 134, 148); DARK = (62, 64, 78); PALE = (232, 234, 240)
    # striped tail curling out of the cart
    c.curve((846, 806), (958, 800), (962, 660), 52, GREY)
    for t, (x, y) in enumerate([(918, 792), (952, 744), (958, 692)]):
        c.circle(x, y, 27, DARK if t % 2 == 0 else GREY)
    # body + raised arms
    c.ellipse(762, 788, 74, 84, GREY, 7)
    c.ellipse(762, 812, 42, 52, PALE)
    c.line((706, 752), (664, 664), 34, GREY)
    c.line((818, 752), (862, 664), 34, GREY)
    c.circle(660, 656, 24, DARK, 5)
    c.circle(866, 656, 24, DARK, 5)
    # head: mask, ears, delighted open grin
    c.poly([(706, 640), (690, 576), (744, 606)], GREY, 6)
    c.poly([(818, 640), (834, 576), (780, 606)], GREY, 6)
    c.poly([(710, 622), (702, 592), (730, 608)], (244, 170, 180))
    c.poly([(814, 622), (822, 592), (794, 608)], (244, 170, 180))
    c.ellipse(762, 668, 76, 68, GREY, 7)
    c.ellipse(762, 700, 46, 36, PALE)                      # muzzle
    c.ellipse(762, 652, 72, 30, DARK)                      # bandit mask
    c.circle(730, 650, 13, (255, 255, 255))
    c.circle(794, 650, 13, (255, 255, 255))
    c.circle(730, 644, 6, INK)
    c.circle(794, 644, 6, INK)
    c.ellipse(762, 686, 15, 11, INK)                       # nose
    c.arc(762, 700, 30, math.radians(25), math.radians(155), 8, INK)  # grin
    c.ellipse(762, 728, 16, 10, (244, 120, 140), 4)        # tongue tip
    c.circle(700, 700, 15, (244, 150, 120))
    c.circle(824, 700, 15, (244, 150, 120))
    # shopping cart: wire basket, handle, wheels
    c.poly([(640, 800), (884, 800), (852, 934), (672, 934)], (206, 216, 226), 0)
    c.poly([(640, 800), (884, 800), (852, 934), (672, 934)], (206, 216, 226), 7)
    for i in range(6):
        x = 664 + i * 40
        c.line((x, 804), (x - 6, 930), 5, (130, 142, 158))
    for y in (840, 880, 916):
        c.line((652, y), (872, y), 5, (130, 142, 158))
    c.line((884, 800), (946, 762), 13, (214, 48, 49))      # handle
    c.line((700, 934), (692, 968), 10, (90, 98, 112))
    c.line((824, 934), (832, 968), 10, (90, 98, 112))
    c.circle(690, 978, 24, (52, 54, 66), 5)
    c.circle(834, 978, 24, (52, 54, 66), 5)
    c.circle(690, 978, 8, (206, 216, 226))
    c.circle(834, 978, 8, (206, 216, 226))
    # one cookie already in the cart, crumbs on the floor
    cookie(c, 716, 884, 30)
    for x, y in ((560, 962), (606, 986), (520, 990), (900, 968)):
        c.circle(x, y, 8, (196, 128, 62))
    return c


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    folder = os.path.dirname(os.path.abspath(out))
    os.makedirs(folder, exist_ok=True)
    size = draw().save_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
