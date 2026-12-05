#!/usr/bin/env python3
"""Draw the Cutest Puppy - a cartoon puppy drawn entirely with code.

Pure standard library: a tiny software rasterizer (2x supersampled for
smooth edges) draws the scene into an RGB buffer, which is then encoded
as a PNG by hand (zlib + struct). No Pillow, no network, no input files.

Run:  python3 main.py
Writes: /output/entry.png (or $OUTPUT_DIR/entry.png for local testing)
"""

import math
import os
import struct
import zlib

W, H = 900, 900          # final image size
SS = 2                   # supersampling factor
SW, SH = W * SS, H * SS  # working buffer size

# ---------------------------------------------------------------- palette
SKY_TOP = (168, 220, 245)
SKY_BOT = (255, 243, 214)
SUN = (255, 217, 77)
SUN_HALO = (255, 236, 160)
CLOUD = (255, 255, 255)
GRASS = (142, 208, 129)
GRASS_DARK = (111, 191, 99)
GRASS_LIGHT = (168, 224, 148)
FUR = (255, 241, 214)        # cream body fur
FUR_SHADE = (243, 222, 182)  # soft shadow on fur
TAN = (232, 176, 110)        # tan patch
EAR = (138, 90, 51)          # floppy ears, dark brown
EAR_IN = (176, 123, 74)
EYE = (43, 33, 24)
NOSE = (74, 50, 38)
MOUTH = (120, 84, 58)
TONGUE = (255, 159, 178)
BLUSH = (255, 179, 193)
BOW = (232, 93, 93)
BELL = (255, 217, 77)
WHITE = (255, 255, 255)
STEM = (96, 168, 88)
FLOWER_WHITE = (255, 255, 255)
FLOWER_YELLOW = (255, 214, 90)
FLOWER_PINK = (255, 170, 205)
BUTTERFLY = (255, 170, 80)
HEART = (255, 120, 140)

buf = bytearray(SW * SH * 3)


def set_px(x, y, c):
    """Set one working-buffer pixel (supersampled coords)."""
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend_px(x, y, c, a):
    """Alpha-blend colour c (alpha 0..1) over the pixel at x, y."""
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def _sx(v):
    return v * SS


def fill_ellipse(cx, cy, rx, ry, c, rot=0.0):
    """Filled ellipse, centre/radii in final-image coords, optional rotation."""
    cx, cy, rx, ry = _sx(cx), _sx(cy), _sx(rx), _sx(ry)
    cosr, sinr = math.cos(rot), math.sin(rot)
    x0, x1 = int(cx - rx - 2), int(cx + rx + 2)
    y0, y1 = int(cy - ry - 2), int(cy + ry + 2)
    for y in range(max(0, y0), min(SH, y1 + 1)):
        dy = y - cy
        for x in range(max(0, x0), min(SW, x1 + 1)):
            dx = x - cx
            # rotate point back by -rot, then ellipse test
            pxr = dx * cosr + dy * sinr
            pyr = -dx * sinr + dy * cosr
            if (pxr / rx) ** 2 + (pyr / ry) ** 2 <= 1.0:
                set_px(x, y, c)


def fill_circle(cx, cy, r, c):
    fill_ellipse(cx, cy, r, r, c)


def blend_ellipse(cx, cy, rx, ry, c, a, rot=0.0):
    cx, cy, rx, ry = _sx(cx), _sx(cy), _sx(rx), _sx(ry)
    cosr, sinr = math.cos(rot), math.sin(rot)
    x0, x1 = int(cx - rx - 2), int(cx + rx + 2)
    y0, y1 = int(cy - ry - 2), int(cy + ry + 2)
    for y in range(max(0, y0), min(SH, y1 + 1)):
        dy = y - cy
        for x in range(max(0, x0), min(SW, x1 + 1)):
            dx = x - cx
            pxr = dx * cosr + dy * sinr
            pyr = -dx * sinr + dy * cosr
            if (pxr / rx) ** 2 + (pyr / ry) ** 2 <= 1.0:
                blend_px(x, y, c, a)


def fill_poly(points, c):
    """Scanline fill of a polygon, points in final-image coords."""
    pts = [(_sx(x), _sx(y)) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(max(0, y0), min(SH, y1 + 1)):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[i])), min(SW, int(xs[i + 1]) + 1)):
                set_px(x, y, c)


def thick_line(x1, y1, x2, y2, w, c):
    """A line with round caps, drawn as a chain of circles."""
    steps = int(max(abs(x2 - x1), abs(y2 - y1)) * SS) + 1
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def arc(cx, cy, r, a0, a1, w, c, steps=40):
    """Polyline arc (angles in radians), round-capped, width w."""
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev is not None:
            thick_line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def flower(cx, cy, petal, centre, scale=1.0):
    """A tiny 5-petal daisy."""
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        fill_ellipse(cx + 9 * scale * math.cos(a), cy + 9 * scale * math.sin(a),
                     7 * scale, 7 * scale, petal)
    fill_circle(cx, cy, 6 * scale, centre)


def heart(cx, cy, s, c):
    """A small heart from two circles and a triangle."""
    fill_circle(cx - 0.45 * s, cy - 0.25 * s, 0.55 * s, c)
    fill_circle(cx + 0.45 * s, cy - 0.25 * s, 0.55 * s, c)
    fill_poly([(cx - 0.95 * s, cy - 0.05 * s), (cx + 0.95 * s, cy - 0.05 * s),
               (cx, cy + 0.95 * s)], c)


# ------------------------------------------------------------------- scene
def draw():
    # Sky: vertical gradient, soft blue melting into warm cream.
    for y in range(SH):
        t = y / (SH - 1)
        r = int(SKY_TOP[0] * (1 - t) + SKY_BOT[0] * t)
        g = int(SKY_TOP[1] * (1 - t) + SKY_BOT[1] * t)
        b = int(SKY_TOP[2] * (1 - t) + SKY_BOT[2] * t)
        row = y * SW * 3
        for x in range(SW):
            i = row + x * 3
            buf[i], buf[i + 1], buf[i + 2] = r, g, b

    # Sun with a soft halo, top-left.
    fill_circle(140, 128, 92, SUN_HALO)
    fill_circle(140, 128, 58, SUN)
    for k in range(8):  # short rays
        a = k * math.pi / 4
        thick_line(140 + 72 * math.cos(a), 128 + 72 * math.sin(a),
                   140 + 88 * math.cos(a), 128 + 88 * math.sin(a), 7, SUN)

    # Fluffy clouds.
    for cx, cy, s in [(315, 118, 1.0), (655, 92, 0.85), (775, 205, 0.7)]:
        fill_circle(cx - 34 * s, cy + 6 * s, 26 * s, CLOUD)
        fill_circle(cx, cy - 8 * s, 32 * s, CLOUD)
        fill_circle(cx + 36 * s, cy + 6 * s, 26 * s, CLOUD)
        fill_ellipse(cx, cy + 12 * s, 62 * s, 20 * s, CLOUD)

    # Rolling grass hill.
    fill_ellipse(450, 1060, 720, 300, GRASS)
    fill_ellipse(450, 1085, 720, 300, GRASS_DARK)
    fill_ellipse(450, 1040, 720, 300, GRASS)  # top band back to light green

    # Grass blades and meadow flowers.
    for gx, gh in [(90, 26), (180, 20), (250, 30), (700, 24), (790, 30),
                   (840, 20), (60, 18), (620, 18)]:
        gy = 800 + (gx % 37)
        thick_line(gx, gy, gx + 4, gy - gh, 4, GRASS_LIGHT)
        thick_line(gx + 8, gy, gx + 12, gy - gh + 6, 4, GRASS_DARK)
    flower(120, 838, FLOWER_WHITE, FLOWER_YELLOW, 1.0)
    flower(795, 852, FLOWER_PINK, FLOWER_YELLOW, 0.9)
    flower(700, 828, FLOWER_WHITE, FLOWER_YELLOW, 0.8)
    flower(215, 862, FLOWER_PINK, WHITE, 0.85)

    # Butterfly, top-right, chasing the sun.
    bx, by = 730, 285
    fill_ellipse(bx - 16, by - 10, 18, 13, BUTTERFLY, rot=-0.5)
    fill_ellipse(bx + 16, by - 10, 18, 13, BUTTERFLY, rot=0.5)
    fill_ellipse(bx - 13, by + 11, 13, 9, FLOWER_PINK, rot=0.4)
    fill_ellipse(bx + 13, by + 11, 13, 9, FLOWER_PINK, rot=-0.4)
    thick_line(bx, by - 16, bx, by + 18, 5, (90, 60, 40))
    arc(bx - 4, by - 20, 8, math.pi, math.pi * 1.5, 3, (90, 60, 40))
    arc(bx + 4, by - 20, 8, math.pi * 1.5, math.pi * 2, 3, (90, 60, 40))

    # A little floating heart above the puppy.
    heart(318, 300, 26, HEART)

    # ---- puppy ------------------------------------------------------
    # Tail: a happy open curl wagging up on the right, tuft at the tip.
    arc(620, 655, 48, -math.pi * 0.6, math.pi * 0.8, 24, TAN)
    fill_circle(620 + 48 * math.cos(-math.pi * 0.6),
                655 + 48 * math.sin(-math.pi * 0.6), 16, FUR)

    # Body: small and round, mostly tucked under the big head.
    fill_ellipse(450, 712, 132, 96, FUR)
    fill_ellipse(450, 742, 118, 66, FUR_SHADE)

    # Back paws peeking out at the sides.
    fill_ellipse(338, 782, 34, 20, FUR)
    fill_ellipse(562, 782, 34, 20, FUR)
    thick_line(338, 772, 338, 786, 3, MOUTH)
    thick_line(562, 772, 562, 786, 3, MOUTH)

    # Front paws, tiny, side by side in the middle.
    fill_ellipse(402, 788, 36, 26, FUR)
    fill_ellipse(498, 788, 36, 26, FUR)
    for px in (392, 402, 412):
        thick_line(px, 776, px, 792, 3, MOUTH)
    for px in (488, 498, 508):
        thick_line(px, 776, px, 792, 3, MOUTH)

    # Floppy ears first (behind the head).
    fill_ellipse(282, 528, 58, 112, EAR, rot=0.35)
    fill_ellipse(618, 528, 58, 112, EAR, rot=-0.35)
    fill_ellipse(288, 540, 34, 78, EAR_IN, rot=0.35)
    fill_ellipse(612, 540, 34, 78, EAR_IN, rot=-0.35)

    # Head: one big soft round shape.
    fill_ellipse(450, 520, 186, 166, FUR)
    # Tan patch over the left eye, like a sleepy eyebrow spot.
    fill_ellipse(382, 470, 78, 62, TAN, rot=-0.25)
    fill_ellipse(382, 470, 78, 62, TAN, rot=-0.25)
    # A smaller tan patch on the top-right of the head, inside the outline.
    fill_ellipse(570, 445, 42, 36, TAN, rot=0.4)

    # Collar with a golden bell, hugging the chin like a shallow U.
    arc(450, 520, 160, math.pi * 0.30, math.pi * 0.70, 22, BOW)
    fill_circle(450, 694, 20, BELL)
    fill_circle(450, 694, 12, SUN)
    thick_line(450, 710, 450, 716, 4, (120, 90, 40))

    # ---- face -------------------------------------------------------
    # Huge glossy eyes: the whole point of the picture.
    for ex in (384, 516):
        fill_circle(ex, 505, 44, EYE)
        fill_circle(ex - 14, 490, 15, WHITE)   # big sparkle
        fill_circle(ex + 13, 520, 7, WHITE)    # small sparkle
        fill_circle(ex - 4, 498, 5, (255, 255, 255))
    # Sleepy happy eyebrows.
    arc(384, 448, 30, math.pi * 1.15, math.pi * 1.85, 6, MOUTH)
    arc(516, 448, 30, math.pi * 1.15, math.pi * 1.85, 6, MOUTH)

    # Rosy cheeks.
    blend_ellipse(322, 582, 34, 22, BLUSH, 0.55)
    blend_ellipse(578, 582, 34, 22, BLUSH, 0.55)

    # Tiny nose + little "w" mouth + peeking tongue.
    fill_circle(450, 580, 17, NOSE)
    fill_poly([(433, 574), (467, 574), (450, 596)], NOSE)
    arc(450, 598, 24, math.pi * 0.15, math.pi * 0.85, 6, MOUTH)
    fill_ellipse(450, 622, 15, 12, TONGUE)

    # Red bow on the left ear.
    fill_poly([(296, 420), (252, 396), (252, 444)], BOW)
    fill_poly([(296, 420), (340, 396), (340, 444)], BOW)
    fill_circle(296, 420, 12, (200, 60, 60))

    # Daisy tucked by the left paw.
    thick_line(296, 806, 296, 838, 5, STEM)
    flower(296, 800, FLOWER_WHITE, FLOWER_YELLOW, 0.9)


def downsample():
    """Box-average the 2x buffer down to W x H RGB rows."""
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                for dx in range(SS):
                    i = ((y * SS + dy) * SW + x * SS + dx) * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            row += bytes((r // n, g // n, b // n))
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    """Encode RGB rows as a PNG (filter 0, zlib level 9)."""
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    data = png_bytes(downsample())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print(f"Wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
