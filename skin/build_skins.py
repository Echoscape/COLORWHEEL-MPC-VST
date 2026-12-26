#!/usr/bin/env python3
"""build_skins.py - Colorwheel (MPC) touch UI -> ../skins/

  1.1: synthwave CRT look (from the user's CRT/sunset-grid art) with the user's psychedelic eye logo;
       two new scenes (SYNTHWAVE CRT, the default, and PSYCHEDELIC EYE), neon note discs, switches and panels.

  F1 PERFORM  hand-made:
              * THE WHEEL: 12 note discs round a colour wheel (tap to light the notes of your key); each disc
                glows with its resonance and a dot shows the notes ringing now (MIDI mode included)
              * COLOR knob in the hub, preset under it
              * POWER / HQ / SPECTRAL / MIDI / LIMIT switches, OCTAVE and OUTPUT knobs
              * output spectrum + IN / OUT meters
              * SCENE: 8 original backdrops, from intergalactic anime to street pop art - tap a thumbnail
  F2 MAIN   F3 NOTES

All artwork is drawn here from code (palettes and moods taken from the user's reference images).

Usage (after a native build so build/params.json exists):
    python3 skin/build_skins.py --sdk /path/to/mpc-plugin-builder-sdk [--preview perform.png]
"""
import argparse
import colorsys
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import neonkit as nk  # noqa: E402

W, H = nk.W, nk.H
FONTS = "/usr/share/fonts/truetype/google-fonts/ofl"
INK = (12, 8, 18)
CREAM = (250, 240, 220)
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCENES = ["COSMIC ORB", "DUSK HIGHWAY", "GOLD SHORE", "BLUE RIDGE", "WHEAT FIELD", "PENCIL POP", "CRIMSON TREE", "WISTERIA RIOT",
          "SYNTHWAVE CRT", "PSYCHEDELIC EYE"]
NSCENES = len(SCENES)
ART = os.path.join(HERE, "art")
NEON_C, NEON_M, NEON_V = (0, 230, 255), (255, 60, 200), (170, 90, 255)

PAGES = [
    ("MAIN", ["Preset", "Key", "Scale", "Power", "Color", "Quality", "Spectral", "MIDI", "Octave", "Output", "Limiter", "Scene"]),
    ("NOTES", NOTES + ["Key", "Scale", "Octave", "MIDI"]),
]
FN = {"MAIN": (1, 0), "NOTES": (2, 0)}
DYNAMIC = set()
BIPOLAR = ("Octave",)
QLINKS = ["Color", "Octave", "Output", "Preset", "Scene", "Key", "Scale", "MIDI",
          "C", "D", "E", "F", "G", "A", "B", "Power"]
THEME = {"kit": "mpc-red", "accent": "ffff4fa0", "background": "ff140c1c", "text": "fffff4e8", "muted": "ffc8b0d0"}

# layout
WC_X, WC_Y, WC_R = 322, 340, 205          # wheel centre / node radius
NODE = 78
HALO = 128
KNOB = 176
RX = 652                                   # right column
TX0, TSTEP, TW, TH = RX + 6, 61, 54, 36    # scene thumbnails
LOGO, LOGO_X, LOGO_Y = 92, 1182, -2         # the psychedelic eye medallion, top right
# key / scale selector chips in the preset panel: (param, x, y, w, h); double-tap opens the list
PICKS = [("Preset", RX + 2, 98, 302, 36), ("Key", RX + 312, 98, 70, 36), ("Scale", RX + 392, 98, 216, 36)]


def hue(i, s=0.85, v=1.0):
    r, g, b = colorsys.hsv_to_rgb((i % 12) / 12.0, s, v)
    return int(r * 255), int(g * 255), int(b * 255)


def node_xy(i):
    a = math.radians(-90 + 30 * i)
    return WC_X + WC_R * math.cos(a), WC_Y + WC_R * math.sin(a)


def font(name, size):
    from PIL import ImageFont
    files = {"anton": "anton/Anton-Regular.ttf", "black": "archivoblack/ArchivoBlack-Regular.ttf",
             "marker": "comicrelief/ComicRelief-Bold.ttf", "mono": "anonymouspro/AnonymousPro-Bold.ttf"}
    path = os.path.join(FONTS, files[name])
    if not os.path.exists(path):
        alt = [os.path.join(FONTS, files[name].split("/")[0], f) for f in os.listdir(os.path.join(FONTS, files[name].split("/")[0]))
               if f.endswith(".ttf")] if os.path.isdir(os.path.join(FONTS, files[name].split("/")[0])) else []
        if alt:
            path = alt[0]
        else:
            return nk.font(size, "display")
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------- painting helpers

def vgrad(stops, w=W, h=H):
    """Vertical gradient; stops = [(t, (r,g,b)), ...]."""
    from PIL import Image
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        for k in range(len(stops) - 1):
            if stops[k][0] <= t <= stops[k + 1][0]:
                u = (t - stops[k][0]) / max(1e-6, stops[k + 1][0] - stops[k][0])
                c = tuple(int(stops[k][1][j] + (stops[k + 1][1][j] - stops[k][1][j]) * u) for j in range(3))
                break
        for x in range(w):
            px[x, y] = c + (255,)
    return im


def blobs(im, n, cols, box, rx, ry, alpha, blur, seed):
    from PIL import Image, ImageDraw, ImageFilter
    rnd = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rnd.uniform(box[0], box[2]), rnd.uniform(box[1], box[3])
        a, b = rnd.uniform(*rx), rnd.uniform(*ry)
        d.ellipse((x - a, y - b, x + a, y + b), fill=rnd.choice(cols) + (rnd.randint(*alpha),))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))


def streak_clouds(im, n, cols, ybox, seed, blur=10, thick=(6, 22)):
    """Long wind-swept cloud streaks (anime sunset sky)."""
    from PIL import Image, ImageDraw, ImageFilter
    rnd = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x0, y0 = rnd.uniform(-200, W), rnd.uniform(*ybox)
        ln, th, tilt = rnd.uniform(180, 620), rnd.uniform(*thick), rnd.uniform(-0.12, 0.04)
        pts = [(x0 + t * ln, y0 + t * ln * tilt + math.sin(t * 6 + x0) * 6) for t in [i / 20 for i in range(21)]]
        d.line(pts, fill=rnd.choice(cols) + (rnd.randint(120, 230),), width=int(th), joint="curve")
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)), (0, 0))


def sparkles(im, n, col, seed, box=(0, 0, W, H), size=(3, 12)):
    """Anime four-point star glints."""
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y, s = rnd.uniform(box[0], box[2]), rnd.uniform(box[1], box[3]), rnd.uniform(*size)
        a = rnd.randint(140, 255)
        d.polygon([(x, y - s), (x + s * 0.18, y - s * 0.18), (x + s, y), (x + s * 0.18, y + s * 0.18), (x, y + s),
                   (x - s * 0.18, y + s * 0.18), (x - s, y), (x - s * 0.18, y - s * 0.18)], fill=col + (a,))
    im.alpha_composite(nk.glow(lay, 3, 1.0))


def stars(im, n, seed, col=(255, 250, 240)):
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rnd.random() * W, rnd.random() * H
        b = rnd.random() ** 3
        r = 0.6 + 1.6 * b
        d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(80 + 175 * b),))
    im.alpha_composite(nk.glow(lay, 2, 0.6))


def speed_lines(im, cx, cy, n, col, seed, r0=260, alpha=60):
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        r1 = rnd.uniform(r0, r0 + 120)
        w = rnd.uniform(0.004, 0.018)
        d.polygon([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)), (cx + 1600 * math.cos(a - w), cy + 1600 * math.sin(a - w)),
                   (cx + 1600 * math.cos(a + w), cy + 1600 * math.sin(a + w))], fill=col + (alpha,))
    im.alpha_composite(lay)


def halftone(im, col, box, step, rmax, falloff="right", alpha=200):
    """Pop-art Ben-Day dots, bigger towards one side."""
    from PIL import Image, ImageDraw
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = box
    y = y0
    row = 0
    while y < y1:
        x = x0 + (step / 2 if row % 2 else 0)
        while x < x1:
            t = {"right": (x - x0) / (x1 - x0), "left": (x1 - x) / (x1 - x0), "down": (y - y0) / (y1 - y0),
                 "up": (y1 - y) / (y1 - y0)}[falloff]
            r = rmax * max(0.0, min(1.0, t))
            if r > 0.6:
                d.ellipse((x - r, y - r, x + r, y + r), fill=col + (alpha,))
            x += step
        y += step * 0.87
        row += 1
    im.alpha_composite(lay)


def jitter_line(d, pts, col, width, rnd, amp=2.5):
    out = []
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        steps = max(2, int(math.hypot(xb - xa, yb - ya) / 8))
        for k in range(steps):
            t = k / steps
            out.append((xa + (xb - xa) * t + rnd.uniform(-amp, amp), ya + (yb - ya) * t + rnd.uniform(-amp, amp)))
    out.append(pts[-1])
    d.line(out, fill=col, width=width, joint="curve")


def scribble(im, box, col, seed, loops=6, width=3, alpha=230):
    """Raw marker scribble - a tight scrawl of loops."""
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = box
    pts = []
    for k in range(loops * 14):
        t = k / 14 * 2 * math.pi
        cx = x0 + (x1 - x0) * (k / (loops * 14))
        pts.append((cx + math.cos(t) * (x1 - x0) / (loops * 1.4), (y0 + y1) / 2 + math.sin(t) * (y1 - y0) / 2 * rnd.uniform(0.7, 1.1)))
    jitter_line(d, pts, col + (alpha,), width, rnd, 1.5)
    im.alpha_composite(lay)


def marker_text(im, xy, s, size, col, seed, rot=6, cross=False, outline=None):
    """Hand-lettered marker words: each letter tilted a little; optional scrawled cross-out."""
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    f = font("marker", size)
    x, y = xy
    for ch in s:
        if ch == " ":
            x += size * 0.4
            continue
        lay = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        if outline:
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                d.text((size // 2 + dx, size // 3 + dy), ch, font=f, fill=outline + (255,))
        d.text((size // 2, size // 3), ch, font=f, fill=col + (255,))
        lay = lay.rotate(rnd.uniform(-rot, rot), resample=Image.BICUBIC)
        im.alpha_composite(lay, (int(x - size // 2), int(y - size // 3 + rnd.uniform(-3, 3))))
        x += f.getlength(ch) * rnd.uniform(0.95, 1.1)
    if cross:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        jitter_line(d, [(xy[0] - 6, xy[1] + size * 0.55), (x + 6, xy[1] + size * 0.45)], col + (240,), max(3, size // 9), rnd, 2)
        im.alpha_composite(lay)
    return x


def doodles(im, seed, cols, n=14, box=(0, 0, W, H)):
    """Street-pop marks: stars, zigzags, arrows, rings, ticks, haloes."""
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rnd.uniform(box[0], box[2]), rnd.uniform(box[1], box[3])
        c = rnd.choice(cols) + (235,)
        s = rnd.uniform(14, 40)
        kind = rnd.randint(0, 5)
        if kind == 0:     # five-point star outline
            pts = [(x + s * math.cos(math.radians(-90 + 144 * k)), y + s * math.sin(math.radians(-90 + 144 * k))) for k in range(6)]
            jitter_line(d, pts, c, 3, rnd, 1.2)
        elif kind == 1:   # zigzag
            pts = [(x + k * s * 0.5, y + (s * 0.4 if k % 2 else -s * 0.4)) for k in range(7)]
            jitter_line(d, pts, c, 4, rnd, 1.0)
        elif kind == 2:   # arrow
            jitter_line(d, [(x, y), (x + s * 2, y - s * 0.3)], c, 4, rnd, 1)
            jitter_line(d, [(x + s * 1.5, y - s * 0.75), (x + s * 2, y - s * 0.3), (x + s * 1.55, y + s * 0.2)], c, 4, rnd, 1)
        elif kind == 3:   # wobbly ring
            pts = [(x + s * math.cos(t / 10), y + s * 0.8 * math.sin(t / 10)) for t in range(0, 70)]
            jitter_line(d, pts, c, 3, rnd, 1.3)
        elif kind == 4:   # tally / ticks
            for k in range(4):
                jitter_line(d, [(x + k * 9, y - s * 0.5), (x + k * 9 + 2, y + s * 0.5)], c, 3, rnd, 0.8)
            jitter_line(d, [(x - 6, y + s * 0.3), (x + 36, y - s * 0.3)], c, 3, rnd, 0.8)
        else:             # halo over a dot
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=c)
            pts = [(x + s * 0.8 * math.cos(t / 8), y - s * 0.9 + s * 0.25 * math.sin(t / 8)) for t in range(0, 52)]
            jitter_line(d, pts, c, 3, rnd, 1)
    im.alpha_composite(lay)


def branch(d, x, y, ang, length, width, depth, rnd, col):
    if depth == 0 or length < 4:
        for _ in range(3):
            r = rnd.uniform(2, 5)
            lx, ly = x + rnd.uniform(-10, 10), y + rnd.uniform(-10, 10)
            d.ellipse((lx - r, ly - r * 0.6, lx + r, ly + r * 0.6), fill=col)
        return
    x2, y2 = x + length * math.cos(ang), y + length * math.sin(ang)
    d.line((x, y, x2, y2), fill=col, width=max(1, int(width)))
    for _ in range(2 if depth > 6 else rnd.choice([2, 2, 3])):
        branch(d, x2, y2, ang + rnd.uniform(-0.75, 0.75), length * rnd.uniform(0.62, 0.8), width * 0.68, depth - 1, rnd, col)


def ridge(im, y0, amp, col, seed, rough=1.0):
    from PIL import ImageDraw
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    pts = [(0, H)]
    for x in range(0, W + 8, 8):
        y = y0 + amp * (0.5 * math.sin(x / 210 + ph[0]) + 0.3 * math.sin(x / 97 + ph[1]) + 0.15 * rough * math.sin(x / 31 + ph[2])
                        + 0.06 * rough * math.sin(x / 11 + ph[3]))
        pts.append((x, y))
    pts.append((W, H))
    nk.Blend(im).polygon(pts, fill=col)


# ---------------------------------------------------------------- the eight scenes

def scene_cosmic_orb():
    import numpy as np
    from PIL import Image, ImageFilter
    im = vgrad([(0, (40, 6, 50)), (0.5, (70, 10, 70)), (1, (18, 4, 40))])
    blobs(im, 22, [(230, 30, 120), (120, 30, 200), (255, 60, 160)], (0, 0, W, H), (80, 260), (60, 200), (30, 80), 50, 3)
    speed_lines(im, 640, 314, 90, (255, 120, 200), 4, 230, 40)
    # the orb: angular rainbow sweep with a dark swirl, rim light
    cx, cy, r = 640, 314, 220
    yy, xx = np.mgrid[0:H, 0:W]
    a = (np.arctan2(yy - cy, xx - cx) / (2 * np.pi) + 1.0) % 1.0
    dist = np.hypot(xx - cx, yy - cy) / r
    hsv_h = (a * 0.8 + 0.9) % 1.0
    swirl = 0.5 + 0.5 * np.sin(a * 6.283 * 2 + dist * 5)
    v = np.clip(1.0 - 0.55 * swirl * np.clip(1 - dist, 0, 1) ** 0.6, 0, 1)
    import colorsys as cs
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    hh = (hsv_h * 6).astype(int) % 6
    f = hsv_h * 6 - np.floor(hsv_h * 6)
    s = 0.85
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    for k, (rr, gg, bb) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = hh == k
        rgb[..., 0][m], rgb[..., 1][m], rgb[..., 2][m] = rr[m], gg[m], bb[m]
    alpha = np.clip((1.0 - dist) * 60, 0, 1) * 255
    orb = Image.fromarray(np.dstack([rgb * 255, alpha]).astype(np.uint8), "RGBA")
    im.alpha_composite(orb.filter(ImageFilter.GaussianBlur(1.5)))
    rim = Image.new("RGBA", im.size, (0, 0, 0, 0))
    nk.Blend(rim).arc((cx - r, cy - r, cx + r, cy + r), 200, 40, fill=(255, 250, 170, 255), width=10)
    im.alpha_composite(nk.glow(rim, 14, 1.3))
    blobs(im, 30, [(255, 80, 170), (255, 140, 220)], (cx - 420, cy - 300, cx + 420, cy + 300), (10, 30), (16, 40), (40, 90), 3, 9)
    sparkles(im, 40, (255, 240, 255), 5)
    stars(im, 250, 6)
    return im


def scene_dusk_highway():
    from PIL import Image, ImageDraw
    im = vgrad([(0, (12, 34, 44)), (0.45, (40, 30, 40)), (0.62, (200, 40, 20)), (0.66, (60, 18, 14)), (1, (18, 10, 10))])
    streak_clouds(im, 46, [(255, 120, 30), (255, 170, 60), (240, 70, 20), (40, 26, 30)], (20, 380), 7, blur=8)
    sun = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sun).ellipse((870, 360, 940, 430), fill=(255, 240, 160, 255))
    im.alpha_composite(nk.glow(sun, 40, 2.0))
    ridge(im, 410, 6, (20, 10, 10, 255), 8, 0.4)
    d = ImageDraw.Draw(im)
    vx, vy = 900, 410
    d.polygon([(vx - 8, vy), (vx + 8, vy), (W * 0.7, H), (W * 0.05, H)], fill=(26, 24, 30, 255))
    for k in range(2):
        d.line((vx - 2 + k * 3, vy, W * 0.36 + k * 18, H), fill=(255, 160, 40, 255), width=3)
    d.line((vx + 6, vy, W * 0.66, H), fill=(240, 236, 230, 255), width=4)
    for k in range(6):                                   # power poles + sagging wires
        x = 120 + k * 150
        d.line((x, 330 + k * 12, x, 430), fill=(10, 8, 10, 255), width=3)
        if k:
            px = x - 150
            d.line([(px, 336 + (k - 1) * 12)] + [(px + t * 15, 336 + (k - 1) * 12 + 12 * t / 10 + 10 * math.sin(math.pi * t / 10)) for t in range(11)],
                   fill=(10, 8, 10, 200), width=1)
    speed_lines(im, vx, vy, 40, (255, 200, 120), 9, 60, 25)
    sparkles(im, 18, (255, 220, 160), 10, (0, 0, W, 360))
    return im


def scene_gold_shore():
    from PIL import Image, ImageDraw
    im = vgrad([(0, (60, 70, 170)), (0.35, (150, 130, 210)), (0.55, (255, 190, 100)), (0.6, (90, 90, 160)), (1, (30, 40, 120))])
    blobs(im, 30, [(255, 150, 60), (240, 110, 50), (110, 80, 140), (255, 190, 110)], (0, 0, W, 330), (80, 220), (40, 110), (90, 180), 18, 11)
    sun = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sun).ellipse((960, 318, 1000, 358), fill=(255, 250, 200, 255))
    im.alpha_composite(nk.glow(sun, 40, 2.2))
    rnd = random.Random(12)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(14):                                  # wave bands, foam crests
        y = 360 + k * k * 1.6 + k * 8
        pts = [(x, y + 6 * math.sin(x / (40 + k * 6) + k)) for x in range(0, W + 10, 10)]
        d.line(pts, fill=(255, 255, 255, 120 + k * 8), width=2 + k // 3)
        for _ in range(40 + k * 10):
            x = rnd.uniform(0, W)
            r = rnd.uniform(1, 2 + k * 0.4)
            yy = y + rnd.uniform(-4, 8)
            d.ellipse((x - r, yy - r, x + r, yy + r), fill=(235, 240, 255, rnd.randint(120, 230)))
    im.alpha_composite(lay)
    sand = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sand).polygon([(0, 420), (300, 470), (520, H), (0, H)], fill=(220, 130, 90, 210))
    im.alpha_composite(sand)
    sparkles(im, 30, (255, 240, 200), 13, (500, 330, W, 520), (2, 8))
    return im


def scene_blue_ridge():
    from PIL import Image, ImageDraw
    im = vgrad([(0, (250, 214, 150)), (0.22, (220, 190, 190)), (0.4, (120, 150, 210)), (1, (40, 70, 140))])
    moon = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(moon).ellipse((1040, 40, 1130, 130), fill=(255, 250, 235, 255))
    ImageDraw.Draw(moon).ellipse((1068, 30, 1150, 112), fill=(0, 0, 0, 0))
    im.alpha_composite(nk.glow(moon, 16, 1.2))
    stars(im, 60, 14, (255, 255, 255))
    ridge(im, 130, 30, (225, 232, 250, 255), 15, 1.3)            # snowy far peak
    for k, (y, col) in enumerate([(170, (130, 160, 220)), (215, (110, 140, 210)), (255, (95, 125, 200)), (300, (80, 112, 190))]):
        ridge(im, y, 26 - k * 3, col + (235,), 16 + k, 0.8)
    blobs(im, 26, [(220, 230, 250), (190, 205, 240)], (0, 330, W, 400), (120, 260), (14, 30), (120, 200), 12, 20)
    ridge(im, 470, 50, (30, 44, 90, 255), 21, 1.0)
    ridge(im, 540, 40, (16, 24, 52, 255), 22, 1.2)
    sparkles(im, 14, (255, 255, 255), 23, (0, 0, W, 200), (3, 9))
    return im


def scene_wheat_field():
    from PIL import Image, ImageDraw, ImageFilter
    im = vgrad([(0, (210, 150, 70)), (0.5, (230, 170, 80)), (1, (130, 70, 30))])
    halftone(im, (255, 230, 150), (760, 20, 1280, 300), 18, 8, "right", 140)
    rnd = random.Random(31)
    for layer, (blur, n, a) in enumerate([(6, 120, 140), (2, 90, 200), (0, 40, 255)]):
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(n):
            x0 = rnd.uniform(-50, W + 50)
            lean = rnd.uniform(-0.35, 0.15)
            top = rnd.uniform(60, 380)
            col = rnd.choice([(250, 210, 130), (230, 180, 100), (200, 140, 70), (255, 230, 170)])
            d.line([(x0, H), (x0 + (H - top) * lean, top)], fill=col + (a,), width=2 + layer)
            hx, hy = x0 + (H - top) * lean, top
            for k in range(9):                                   # the ear: stacked grains + awns
                gy = hy + k * 9
                gx = hx - lean * k * 9
                d.ellipse((gx - 6, gy - 4, gx + 6, gy + 5), fill=col + (a,))
                d.line((gx, gy, gx + rnd.uniform(-30, 30), gy - rnd.uniform(40, 90)), fill=col + (a // 2,), width=1)
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)) if blur else lay)
    doodles(im, 32, [(120, 50, 20), (255, 250, 230)], 5, (40, 40, W - 40, 300))
    return im


def scene_pencil_pop():
    from PIL import Image, ImageDraw
    im = vgrad([(0, (6, 6, 8)), (0.5, (14, 12, 16)), (1, (30, 18, 14))])
    halftone(im, (255, 60, 140), (0, 0, W, 260), 22, 9, "down", 90)
    rnd = random.Random(41)
    pops = [(255, 214, 0), (0, 150, 255), (255, 40, 60), (0, 200, 110), (255, 120, 190), (255, 140, 0), (130, 70, 200)]
    d = nk.Blend(im)
    items = []
    for row in range(3):
        for k in range(16):
            x = k * 84 + rnd.uniform(-20, 20) + (row % 2) * 40
            items.append((row, x, rnd.choice(pops)))
    for row, x, col in items:
        base = 300 + row * 120 + rnd.uniform(-20, 20)
        tip = base - rnd.uniform(110, 190) + row * 10
        wdt = 34 + row * 10
        d.polygon([(x - wdt, H), (x - wdt, base), (x, tip), (x + wdt, base), (x + wdt, H)], fill=(235, 160, 90, 255))
        d.polygon([(x - wdt * 0.28, tip + (base - tip) * 0.28), (x, tip), (x + wdt * 0.28, tip + (base - tip) * 0.28)], fill=col + (255,))
        d.rectangle((x - wdt, base, x + wdt, H), fill=col + (255,))
        d.line([(x - wdt, H), (x - wdt, base), (x, tip), (x + wdt, base), (x + wdt, H)], fill=INK + (255,), width=4)
    # the hero pencil, pop-art yellow
    x, base, tip = 640, 330, 40
    d.polygon([(x - 70, H), (x - 70, base), (x, tip), (x + 70, base), (x + 70, H)], fill=(240, 175, 110, 255))
    d.rectangle((x - 70, base, x + 70, H), fill=(255, 222, 0, 255))
    d.polygon([(x - 18, tip + 75), (x, tip), (x + 18, tip + 75)], fill=(255, 222, 0, 255))
    d.line([(x - 70, H), (x - 70, base), (x, tip), (x + 70, base), (x + 70, H)], fill=INK + (255,), width=7)
    halftone(im, (255, 255, 255), (x - 60, base + 10, x + 60, H), 10, 3, "left", 120)
    marker_text(im, (60, 40), "POP!", 64, (255, 230, 0), 42, 8, outline=INK)
    doodles(im, 43, [(255, 255, 255), (255, 230, 0)], 8, (20, 20, W - 20, 240))
    return im


def scene_crimson_tree():
    from PIL import Image, ImageDraw
    im = vgrad([(0, (200, 30, 70)), (0.6, (240, 80, 90)), (1, (170, 20, 50))])
    sun = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sun).ellipse((250, 330, 360, 440), fill=(255, 250, 220, 255))
    im.alpha_composite(nk.glow(sun, 50, 2.2))
    halftone(im, (120, 0, 40), (0, 0, W, H), 16, 6, "up", 70)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(51)
    d.polygon([(860, H), (900, 330), (960, 330), (1010, H)], fill=(14, 4, 10, 255))       # trunk
    for ang, ln in [(-2.6, 170), (-2.1, 190), (-1.6, 150), (-1.0, 170), (-0.5, 160), (-3.0, 150)]:
        branch(d, 930, 340, ang, ln, 26, 9, rnd, (14, 4, 10, 255))
    d.rectangle((0, H - 30, W, H), fill=(14, 4, 10, 255))
    im.alpha_composite(lay)
    marker_text(im, (60, 470), "SUN", 44, (255, 245, 200), 52, 10)
    marker_text(im, (180, 470), "SET", 44, (20, 6, 12), 53, 10, cross=True)
    doodles(im, 54, [(255, 245, 210), (20, 6, 12)], 9, (30, 60, 560, 420))
    scribble(im, (380, 540, 560, 590), (255, 240, 200), 55, 5)
    return im


def scene_wisteria_riot():
    from PIL import Image, ImageDraw
    im = vgrad([(0, (120, 170, 240)), (0.5, (170, 205, 250)), (1, (110, 150, 230))])
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(61)
    for ang, ln in [(-1.4, 150), (-1.9, 130), (-0.9, 140), (-2.4, 120), (-0.4, 130)]:
        branch(d, 760, H, ang, ln, 30, 8, rnd, (80, 50, 40, 255))
    im.alpha_composite(lay)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(260):                                   # hanging flower racemes
        x, y = rnd.uniform(-40, W + 40), rnd.uniform(-40, H - 60)
        ln = rnd.uniform(40, 120)
        base = rnd.choice([(170, 90, 200), (200, 120, 220), (150, 70, 180), (220, 160, 235)])
        for k in range(14):
            t = k / 13
            r = (1 - t) * 9 + 2
            fx, fy = x + rnd.uniform(-r, r) + t * 8, y + t * ln
            c = tuple(min(255, int(v * (0.85 + 0.3 * t))) for v in base)
            d.ellipse((fx - r, fy - r * 0.7, fx + r, fy + r * 0.7), fill=c + (230,))
    im.alpha_composite(lay)
    # street-pop layer on top: raw marker words, scrawls, marks
    marker_text(im, (40, 40), "COLOR", 58, (255, 236, 0), 62, 9, outline=INK)
    marker_text(im, (40, 110), "NOISE", 40, INK, 63, 9, cross=True)
    marker_text(im, (1010, 520), "ECHO", 50, (255, 255, 255), 64, 10, outline=INK)
    marker_text(im, (1060, 40), "1/12", 36, INK, 65, 8)
    scribble(im, (280, 120, 520, 170), INK, 66, 7, 4)
    scribble(im, (900, 480, 1000, 540), (255, 236, 0), 67, 4, 4)
    doodles(im, 68, [INK, (255, 236, 0), (255, 60, 80), (255, 255, 255)], 22)
    halftone(im, INK, (0, 520, 520, H), 14, 4, "left", 150)
    return im


def logo_cutout():
    """The user's psychedelic eye medallion keyed off its black background (keeps its glow)."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = Image.open(os.path.join(ART, "logo_psychedelic.jpg")).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    lum = a.max(axis=2)
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(xx - w * 0.5, yy - h * 0.493)
    s = w / 1024.0
    alpha = np.maximum((r < 335 * s).astype(np.float32), np.clip((lum - 30) / 90, 0, 1) * (r < 420 * s))
    alpha = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    out = Image.fromarray(np.dstack([a.astype(np.uint8), np.asarray(alpha)]), "RGBA")
    return out.crop((int(90 * s), int(85 * s), int(935 * s), int(930 * s)))


def scene_synthwave_crt():
    """The user's CRT monitor with the sunset grid, cropped to the screen; the metal plate is lit like glass."""
    from PIL import Image, ImageEnhance
    im = Image.open(os.path.join(ART, "synthwave_crt.jpg")).convert("RGB")
    s = W / im.width
    im = im.resize((W, int(im.height * s)), Image.LANCZOS)
    top = (im.height - H) // 2
    im = im.crop((0, top, W, top + H)).convert("RGBA")
    im = ImageEnhance.Brightness(im).enhance(0.85)
    nk.scanlines(im, 22, 3)
    return im


def scene_psychedelic_eye():
    """Starfield with the logo's swirl as a huge glowing disc behind the wheel."""
    from PIL import Image, ImageEnhance, ImageFilter
    im = vgrad([(0, (10, 4, 22)), (0.6, (24, 6, 40)), (1, (6, 2, 14))])
    stars(im, 320, 81)
    lg = logo_cutout()
    big = lg.resize((660, 660), Image.LANCZOS)
    big = ImageEnhance.Brightness(big).enhance(0.75)
    im.alpha_composite(big.filter(ImageFilter.GaussianBlur(18)), (WC_X - 330, WC_Y - 330))
    im.alpha_composite(big, (WC_X - 330, WC_Y - 330))
    halo = Image.new("RGBA", im.size, (0, 0, 0, 0))
    nk.Blend(halo).ellipse((900, 380, 1260, 640), fill=(255, 60, 200, 60))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(60)))
    sparkles(im, 40, (255, 230, 200), 82)
    return im


SCENE_FUNCS = [scene_cosmic_orb, scene_dusk_highway, scene_gold_shore, scene_blue_ridge, scene_wheat_field,
               scene_pencil_pop, scene_crimson_tree, scene_wisteria_riot, scene_synthwave_crt, scene_psychedelic_eye]


# ---------------------------------------------------------------- PERFORM tab

def perform(P):
    c = nk.film_strip("scene", "scene", P("Scene"), NSCENES, 0, 0, W, H)
    c.append(nk.image("frame", "frame.png", 0, 0, W, H))
    for i in range(12):
        x, y = node_xy(i)
        c += nk.film_strip("halo %d" % i, "halo%d_" % i, P("Vis Note %d" % (i + 1)), 16, int(x - HALO / 2), int(y - HALO / 2), HALO, HALO, first=1)
    for i in range(12):
        x, y = node_xy(i)
        c.append(nk.toggle("note %d" % i, P(NOTES[i]), "non%d.png" % i, "noff%d.png" % i, int(x - NODE / 2), int(y - NODE / 2), NODE, NODE))
        dx, dy = WC_X + (WC_R - 58) * math.cos(math.radians(-90 + 30 * i)), WC_Y + (WC_R - 58) * math.sin(math.radians(-90 + 30 * i))
        c += nk.film_strip("lit %d" % i, "lit", P("Vis Lit %d" % (i + 1)), 3, int(dx - 9), int(dy - 9), 18, 18, first=1)
    c.append(nk.knob("color", P("Color"), "colorknob.png", 61, WC_X - KNOB // 2, WC_Y - KNOB // 2 - 14, KNOB, KNOB))
    c.append(nk.value("colorval", P("Color"), WC_X - 60, WC_Y + 62, 120, 30, 22, nk.WHITE))
    # right column
    for name, x, y, w, h in PICKS:   # tap to focus (data wheel), double-tap for the list
        c.append(nk.entry("pick %s" % name, "pick_%s" % name.lower(), nk.O(("version", 1), ("handleName", "Data")),
                          nk.bounds(x, y, w, h, focus="Yes"), [("Data", P(name))]))
    sw = [("Power", "POWER"), ("Quality", "HQ"), ("Spectral", "SPECTRAL"), ("MIDI", "MIDI"), ("Limiter", "LIMIT")]
    for k, (name, lab) in enumerate(sw):
        c.append(nk.toggle("sw %d" % k, P(name), "sw%d_on.png" % k, "sw%d_off.png" % k, RX + k * 122, 142, 118, 54))
    for k, (name, lab) in enumerate([("Octave", "OCTAVE"), ("Output", "OUTPUT")]):
        x = RX + 10 + k * 150
        c.append(nk.knob("k %s" % name, P(name), "knob%d.png" % k, 64, x, 240, 100, 100))
        c.append(nk.value("kv %s" % name, P(name), x - 20, 336, 150, 32, 22, nk.WHITE))
    for b in range(12):
        c += nk.film_strip("spec %d" % b, "spec", P("Vis Spec %d" % (b + 1)), 12, 960 + b * 22, 222, 18, 140, first=1)
    c += nk.film_strip("in", "meter", P("Vis In"), 16, 1236 - 0, 222, 12, 140, first=1)
    c += nk.film_strip("out", "meter", P("Vis Out"), 16, 1252, 222, 12, 140, first=1)
    for k in range(NSCENES):
        c.append(nk.button("pick %d" % k, "thumbsel.png", "blank.png", P("Scene"), k, NSCENES, TX0 + k * TSTEP - 4, 410, TW + 8, 52))
    c.append(nk.image("logo", "logo.png", LOGO_X, LOGO_Y, LOGO, LOGO))
    c.append(nk.value("scenename", P("Scene"), RX + 8, 512, 360, 34, 22, CREAM, "left verticallyCentred"))
    return c


def panel(im, box, fill=(8, 6, 20, 200), outline=NEON_C, width=2, radius=14, shadow=True):
    """Dark CRT glass with a glowing neon edge and a fine top highlight."""
    from PIL import Image, ImageDraw
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if shadow:
        d.rounded_rectangle((box[0] + 5, box[1] + 6, box[2] + 5, box[3] + 6), radius, fill=(0, 0, 0, 110))
    d.rounded_rectangle(box, radius, fill=fill)
    d.line((box[0] + radius, box[1] + 3, box[2] - radius, box[1] + 3), fill=(255, 255, 255, 40), width=2)
    im.alpha_composite(lay)
    line = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(line).rounded_rectangle(box, radius, outline=outline + (255,), width=width)
    im.alpha_composite(nk.glow(line, 6, 1.1))


def make_images(out):
    from PIL import Image, ImageDraw
    thumbs = []
    for k, f in enumerate(SCENE_FUNCS):
        im = f()
        nk.vignette(im, 110)
        nk.save(im.convert("RGB").convert("RGBA"), out, "scene%02d.png" % k)
        thumbs.append(im)
    # shared frame over every scene: hand-inked panels, wheel ring, labels
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ring)
    R = WC_R + 58
    d.ellipse((WC_X - R - 6, WC_Y - R - 6, WC_X + R + 6, WC_Y + R + 6), fill=(10, 6, 16, 150))
    for i in range(12):                                    # the colour wheel itself, 12 hue wedges
        a0, a1 = -90 + 30 * i - 15, -90 + 30 * i + 15
        d.pieslice((WC_X - R, WC_Y - R, WC_X + R, WC_Y + R), a0, a1, fill=hue(i, 0.9, 0.9) + (120,))
    d.ellipse((WC_X - R + 34, WC_Y - R + 34, WC_X + R - 34, WC_Y + R - 34), fill=(10, 6, 16, 235))
    d.ellipse((WC_X - 112, WC_Y - 126, WC_X + 112, WC_Y + 98), fill=(10, 6, 24, 235))
    fr.alpha_composite(ring)
    rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))               # neon rims: outer cyan, inner magenta, hub violet
    rd = ImageDraw.Draw(rim)
    rd.ellipse((WC_X - R, WC_Y - R, WC_X + R, WC_Y + R), outline=NEON_C + (255,), width=3)
    rd.ellipse((WC_X - R + 34, WC_Y - R + 34, WC_X + R - 34, WC_Y + R - 34), outline=NEON_M + (220,), width=2)
    rd.ellipse((WC_X - 112, WC_Y - 126, WC_X + 112, WC_Y + 98), outline=NEON_V + (255,), width=3)
    fr.alpha_composite(nk.glow(rim, 8, 1.2))
    rnd = random.Random(70)
    for i in range(12):
        x, y = node_xy(i)
        a = math.radians(-90 + 30 * i)
        lx, ly = WC_X + (R + 22) * math.cos(a), WC_Y + (R + 22) * math.sin(a)
    panel(fr, (RX - 12, 82, W - 10, 206), outline=NEON_M)
    panel(fr, (RX - 12, 214, 940, 376), outline=NEON_C)
    panel(fr, (950, 214, W - 10, 376), outline=NEON_V)
    panel(fr, (RX - 12, 384, W - 10, 556), outline=NEON_M)
    t = ImageDraw.Draw(fr)
    cap = font("black", 13)
    t.text((RX + 4, 86), "PRESET", font=cap, fill=NEON_M + (255,))
    t.text((RX + 314, 86), "KEY", font=cap, fill=NEON_C + (255,))
    t.text((RX + 394, 86), "SCALE", font=cap, fill=NEON_C + (255,))
    for name, x, y, w, h in PICKS[1:]:
        chip = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(chip).rounded_rectangle((x, y + 2, x + w, y + h), 9, fill=(10, 4, 30, 210), outline=NEON_C + (255,), width=2)
        fr.alpha_composite(nk.glow(chip, 5, 0.8))
        ImageDraw.Draw(fr).polygon([(x + w - 16, y + 16), (x + w - 6, y + 16), (x + w - 11, y + 23)], fill=NEON_C + (255,))
    t.text((960, 362), "SPECTRUM", font=font("black", 11), fill=NEON_V + (255,))
    for k, lab in enumerate(["OCTAVE", "OUTPUT"]):
        t.text((RX + 65 + k * 150, 226), lab, font=font("black", 13), fill=NEON_C + (255,), anchor="mt")
    t.text((1228, 362), "IN OUT", font=font("black", 9), fill=NEON_V + (255,))
    t.text((RX + 4, 392), "SCENE  -  SYNTHWAVE  >>>  PSYCHEDELIA  >>>  POP ART", font=cap, fill=NEON_M + (255,))
    for k, im in enumerate(thumbs):                       # scene thumbnails
        th = im.resize((TW, TH)).convert("RGBA")
        x, y = TX0 + k * TSTEP, 418
        ImageDraw.Draw(fr).rectangle((x - 2, y - 2, x + TW + 1, y + TH + 1), fill=(0, 0, 0, 255), outline=NEON_C + (160,))
        fr.alpha_composite(th, (x, y))
        ImageDraw.Draw(fr).text((x + TW // 2, y + TH + 12), str(k + 1), font=font("black", 12), fill=CREAM + (255,), anchor="mm")
    # title: anime-sharp letters with a pop-art offset shadow, plus marker byline
    title = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(title)
    f = font("anton", 60)
    x = RX
    for k, ch in enumerate("COLORWHEEL"):
        td.text((x, -2), ch, font=f, fill=hue(k * 1.2, 0.75, 1.0) + (255,))
        x += f.getlength(ch)
    fr.alpha_composite(nk.glow(title, 7, 1.0))
    ImageDraw.Draw(fr).text((x + 14, 44), "by ECHOSCAPE", font=font("black", 16), fill=NEON_C + (255,), anchor="lm")
    t.text((18, 10), "TAP THE KEY", font=font("black", 14), fill=NEON_C + (255,))
    t.text((640, 606), "TAP NOTES   DOUBLE-TAP KEY/SCALE FOR LIST   Q1 COLOR Q2 OCTAVE Q3 OUTPUT Q4 PRESET Q5 SCENE Q6 KEY Q7 SCALE",
           font=font("black", 15), fill=CREAM + (230,), anchor="mm")
    lg = logo_cutout().resize((LOGO, LOGO), Image.LANCZOS)
    nk.save(lg, out, "logo.png")
    nk.save(fr, out, "frame.png")

    # bg for generated pages: a darkened scene
    pg = thumbs[8].copy()
    pg.alpha_composite(Image.new("RGBA", (W, H), (10, 6, 16, 150)))
    nk.save(pg.convert("RGB").convert("RGBA"), out, "bg_pages.png")

    fnote = font("black", 26)
    for i in range(12):
        col = hue(i)
        for on in (True, False):                          # note discs: pop-art fill or dark with hue rim
            im = Image.new("RGBA", (NODE, NODE), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            m = 6
            if on:                                        # lit: glowing hue glass with a white rim
                d.ellipse((m, m, NODE - m - 2, NODE - m - 2), fill=col + (255,), outline=(255, 255, 255, 255), width=3)
                d.ellipse((m + 12, m + 9, m + 28, m + 21), fill=(255, 255, 255, 150))
                d.text((NODE / 2 - 1, NODE / 2 - 2), NOTES[i], font=fnote, fill=(16, 8, 30, 255), anchor="mm")
                im = nk.glow(im, 5, 1.2)
            else:                                         # unlit: dark CRT glass with a thin neon rim
                d.ellipse((m, m, NODE - m - 2, NODE - m - 2), fill=(12, 8, 26, 235), outline=col + (230,), width=2)
                d.text((NODE / 2 - 1, NODE / 2 - 2), NOTES[i], font=fnote, fill=col + (190,), anchor="mm")
                im = nk.glow(im, 3, 0.7)
            nk.save(im, out, ("non%d.png" if on else "noff%d.png") % i)
        for k in range(1, 16):                           # resonance halo
            im = Image.new("RGBA", (HALO, HALO), (0, 0, 0, 0))
            r = NODE / 2 + 4 + (HALO / 2 - NODE / 2 - 8) * k / 15
            ImageDraw.Draw(im).ellipse((HALO / 2 - r, HALO / 2 - r, HALO / 2 + r, HALO / 2 + r), fill=col + (int(60 + 150 * k / 15),))
            nk.save(nk.glow(im, 6, 1.0), out, "halo%d_%02d.png" % (i, k))
    for k, (colr, lab) in enumerate([((255, 255, 255), None), ((255, 236, 0), None)]):
        pass
    lit1 = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
    ImageDraw.Draw(lit1).ellipse((5, 5, 13, 13), fill=(255, 255, 255, 90))
    nk.save(lit1, out, "lit01.png")
    lit2 = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
    ImageDraw.Draw(lit2).ellipse((3, 3, 15, 15), fill=(255, 250, 200, 255))
    nk.save(nk.glow(lit2, 4, 1.4), out, "lit02.png")

    # COLOR knob: chunky inked dial with a rainbow arc that runs hot past 100 %
    frames = 61
    strip = Image.new("RGBA", (KNOB, KNOB * frames), (0, 0, 0, 0))
    for k in range(frames):
        tt = k / (frames - 1)
        im = Image.new("RGBA", (KNOB, KNOB), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = KNOB / 2
        box = (14, 14, KNOB - 14, KNOB - 14)
        d.arc(box, 135, 405, fill=(50, 40, 64, 255), width=14)
        segs = int(270 * tt)
        for s in range(0, segs, 3):
            d.arc(box, 135 + s, 135 + min(segs, s + 4), fill=hue(s / 270 * 11, 0.9 if tt <= 0.5 else 1.0, 1.0) + (255,), width=14)
        d.ellipse((40, 40, KNOB - 40, KNOB - 40), fill=(30, 20, 40, 255), outline=INK + (255,), width=6)
        ang = math.radians(135 + 270 * tt)
        d.line((c + 18 * math.cos(ang), c + 18 * math.sin(ang), c + 46 * math.cos(ang), c + 46 * math.sin(ang)), fill=CREAM + (255,), width=7)
        if tt > 0.5:                                      # extreme zone: hot glow
            im = nk.glow(im, 4 + int(10 * (tt - 0.5) * 2), 0.6 + 1.2 * (tt - 0.5))
        strip.paste(im, (0, k * KNOB))
    nk.save(strip, out, "colorknob.png")
    for k, cols in enumerate([[(0, 200, 255), (255, 60, 160)], [(255, 220, 0), (255, 80, 40)]]):
        nk.knob_strip(out, "knob%d.png" % k, 64, 110, cols, bipolar=(k == 0))
    pcols = [(255, 60, 90), (0, 200, 255), (255, 214, 0), (190, 110, 255), (60, 230, 140)]
    for k, lab in enumerate(["POWER", "HQ", "SPECTRAL", "MIDI", "LIMIT"]):
        for on in (True, False):
            im = Image.new("RGBA", (118, 54), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((5, 7, 112, 47), 12, fill=(pcols[k] if on else (14, 10, 28)) + (255,), outline=(255, 255, 255, 255) if on else pcols[k] + (255,), width=2)
            d.text((58, 27), lab, font=font("black", 15 if len(lab) < 7 else 12), fill=((16, 8, 30) if on else pcols[k]) + (255,), anchor="mm")
            im = nk.glow(im, 6 if on else 3, 1.2 if on else 0.6)
            nk.save(im, out, "sw%d_%s.png" % (k, "on" if on else "off"))
    for k in range(1, 12):                               # spectrum bars: hue climbs with the bar
        im = Image.new("RGBA", (18, 140), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        h = int(140 * k / 11)
        for s in range(0, h, 7):
            d.rectangle((1, 140 - s - 6, 16, 140 - s - 1), fill=hue(s / 140 * 10) + (255,))
        nk.save(im, out, "spec%02d.png" % k)
    for k in range(1, 16):
        im = Image.new("RGBA", (12, 140), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        h = int(140 * k / 15)
        for s in range(0, h, 6):
            col = (60, 230, 140) if s < 90 else (255, 214, 0) if s < 120 else (255, 60, 90)
            d.rectangle((1, 140 - s - 5, 10, 140 - s - 1), fill=col + (255,))
        nk.save(im, out, "meter%02d.png" % k)
    sel = Image.new("RGBA", (TW + 8, 52), (0, 0, 0, 0))
    ImageDraw.Draw(sel).rectangle((2, 4, TW + 5, TH + 9), outline=(255, 236, 0, 255), width=3)
    nk.save(sel, out, "thumbsel.png")


def add_pick_defs(path):
    """Local component definitions for the PERFORM selector chips: a focus ring plus the value text.
    Tap = focus (data wheel / Q-link), double-tap or Enter = the full list in the kit's menu overlay."""
    tui = nk.load_pairs(path)
    defs = nk.get(nk.get(nk.get(tui, "pageData"), "componentDefinitions"), "localComponentDefinitions")
    for name, x, y, w, h in PICKS:
        col = CREAM if name == "Preset" else (255, 255, 255)
        just = "left verticallyCentred" if name == "Preset" else "horizontallyCentred verticallyCentred"
        tx, tw = (6, w - 10) if name == "Preset" else (4, w - 22)
        focus = nk.entry("focus", "Focus", nk.O(("version", 1), ("backgroundColour", "2600e6ff"), ("outlineColour", "ff00e6ff"),
                                                ("backgroundInset", 2.0), ("outlineThickness", 2.0)),
                         nk.O(("version", 1), ("acceptsHWFocus", "No"), ("showWhenDataModelInvalid", "Show"),
                              ("whenVisible", "WhenFocussed"), ("boundsType", "Absolute"), ("bounds", "0 0 %d %d" % (w, h))))
        val = nk.label_value("value", "Data", tx, 2, tw, h - 2, 22, nk.argb(col), just)
        act = lambda on, hd, add: nk.O(("version", 1), ("onAction", on), ("handler", hd), ("handleName", "Data"), ("additionalData", add))
        bg = nk.O(("version", 1), ("colour", "00000000"), ("image", ""))
        comp = nk.O(("version", 2),
                    ("actions", [act("Mouse Down", "Q-Link", ""), act("Double Click", "Show Overlay", "menu overlay"),
                                 act("Enter Pressed", "Show Overlay", "menu overlay")]),
                    ("backgroundData", nk.O(("version", 1), ("focussed", bg), ("unfocussed", nk.O(*list(bg))))),
                    ("ignoreMousePresses", False), ("disableCoarseDataWheel", True), ("componentsData", [focus, val]))
        defs.append(nk.O(("key", "pick_%s" % name.lower()), ("value", comp)))
    open(path, "w").write(nk.dump_pairs(tui) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sdk", required=True)
    ap.add_argument("--basic", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--preview", default=None)
    ap.add_argument("--scenes", default=None, help="write a contact sheet of the 8 scenes here")
    a = ap.parse_args()
    custom = [dict(name="PERFORM", key=0, sub=0, build=perform, qlinks=QLINKS, bg="scene08.png")]
    dest = nk.build(PROJECT, a.sdk, PAGES, FN, custom, THEME, make_images, DYNAMIC, BIPOLAR, out=a.out, basic=a.basic)
    if not a.basic:
        add_pick_defs(os.path.join(dest, "TUI.json"))
    if a.preview and not a.basic:
        nk.preview(dest, "PERFORM", a.preview)
    if a.scenes:
        from PIL import Image
        sheet = Image.new("RGB", (W, H), (0, 0, 0))
        for k in range(min(8, NSCENES)):
            im = Image.open(os.path.join(dest, "scene%02d.png" % (k + NSCENES - 8))).resize((W // 4, H // 2))
            sheet.paste(im, ((k % 4) * (W // 4), (k // 4) * (H // 2)))
        sheet.save(a.scenes)


if __name__ == "__main__":
    main()
