"""Paints the ink-wash seascape used across the site. Everything is generated here; no outside artwork is used.

    python3 application/scene.py            # paint everything into docs/images/scene/
    python3 application/scene.py boat sky   # only these

Needs numpy, scipy, pycairo and Pillow.
"""
import sys
from functools import cache
from pathlib import Path

import cairo
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

OUT = Path(__file__).resolve().parent.parent / 'docs/images/scene'
INK, STORM, MIST, PAPER = (np.array(c, np.float32) for c in ((18, 23, 26), (66, 80, 84), (160, 173, 172), (227, 232, 229)))
RED, DARKRED = np.array((226, 64, 31), np.float32), np.array((140, 30, 16), np.float32)

# The crest of each wave strip: (waves per strip, height in px, phase). site.js reads the same numbers for the boat.
WAVE_W, WAVE_H, WAVE_BASE = 2400, 520, 130
WAVES = {
    1: [(5, 16, .4), (11, 6, 2.0)],
    2: [(4, 30, 1.2), (9, 9, .3)],
    3: [(3, 46, 2.6), (7, 12, 1.1)],
    4: [(3, 56, 5.0), (8, 14, 4.0)],
}


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloud(h, w, seed, beta=1.7, ax=1.0, ay=1.0, low=0.0):
    """Tileable noise in 0..1. A larger ax or ay stretches it less along that axis."""
    rng = np.random.default_rng(seed)
    f = np.sqrt((np.fft.fftfreq(h)[:, None] * h * ay) ** 2 + (np.fft.rfftfreq(w)[None] * w * ax) ** 2)
    f[0, 0] = 1
    spec = np.fft.rfft2(rng.standard_normal((h, w), dtype=np.float32)) * f ** -beta * (f >= low)
    spec[0, 0] = 0
    n = np.fft.irfft2(spec, s=(h, w)).astype(np.float32)
    return np.clip(.5 + n / n.std() * .2, 0, 1)


def tone(d):
    """Ink density 0..1 to colour, through cool greys."""
    d = np.clip(d, 0, 1)[..., None]
    out = PAPER + (MIST - PAPER) * step(0, .33, d)
    out = out + (STORM - out) * step(.28, .7, d)
    return out + (INK - out) * step(.62, .97, d)


def washes(h, w, seed, layers=5, soft=.05):
    """Overlapping washes with the dark tide line that wet paint leaves at its edge."""
    out = np.zeros((h, w), np.float32)
    for i in range(layers):
        n = cloud(h, w, seed + i, 1.9, 1, 1.9)
        n = n + .10 * (cloud(h, w, seed + 40 + i, 1.2, low=12) - .5)
        t = .42 + .05 * i
        out += step(t - soft, t + soft, n) + .55 * np.exp(-((n - t) / .012) ** 2)
    return out / layers


def save(name, rgb, alpha=None, quality=72):
    OUT.mkdir(parents=True, exist_ok=True)
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    if alpha is not None:
        a = np.dstack([a, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
    Image.fromarray(a).save(OUT / f'{name}.webp', quality=quality, method=5, alpha_quality=70)
    print(f'{name}.webp {(OUT / f"{name}.webp").stat().st_size // 1024} KB')


def sky_density(h, w, seed, top=.95, mid=.80, low=.16, horizon=.80):
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    wob = (cloud(h, w, seed + 90, 2.2) - .5) * .30
    base = np.interp(y + wob * step(0, .5, y), [0, .42, horizon, 1], [top, mid, low, low * .7]).astype(np.float32)
    return base + (washes(h, w, seed) - .45) * .34 + (cloud(h, w, seed + 7, .7) - .5) * .07


# ---------- brush ----------
class Sheet:
    """A transparent sheet to paint on with a bristle brush."""

    def __init__(self, w, h, seed=1):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        self.rgb, self.a = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)

    def _box(self, pts, pad):
        """The part of the sheet a mark can touch, so the rest is left alone."""
        (x0, y0), (x1, y1) = pts.min(0) - pad, pts.max(0) + pad
        x0, y0 = int(np.clip(x0, 0, self.w - 2)), int(np.clip(y0, 0, self.h - 2))
        return x0, y0, int(np.clip(x1, x0 + 2, self.w)), int(np.clip(y1, y0 + 2, self.h))

    def _mask(self, draw, box=None):
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        w, h = x1 - x0, y1 - y0
        s = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
        c = cairo.Context(s)
        c.translate(-x0, -y0)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        draw(c)
        s.flush()
        return np.ndarray((h, s.get_stride()), np.uint8, s.get_data())[:, :w].astype(np.float32) / 255

    def put(self, colour, alpha, box=None):
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        area = np.s_[y0:y1, x0:x1]
        a = np.clip(alpha, 0, 1)
        out = a + self.a[area] * (1 - a)
        k = (a / np.maximum(out, 1e-4))[..., None]
        self.rgb[area] = self.rgb[area] * (1 - k) + np.asarray(colour, np.float32) * k
        self.a[area] = out

    def paste(self, other, x, y, scale=1.0, dim=0.0, fade=1.0):
        im = Image.fromarray(np.dstack([other.rgb, other.a * 255]).clip(0, 255).astype(np.uint8))
        im = im.resize((max(1, int(other.w * scale)), max(1, int(other.h * scale))), Image.LANCZOS)
        full = Image.new('RGBA', (self.w, self.h))
        full.paste(im, (int(x), int(y)))
        p = np.asarray(full).astype(np.float32)
        self.put(p[..., :3] * (1 - dim) + STORM * dim, p[..., 3] / 255 * fade)

    def shape(self, pts, colour, rough=5, dry=0.0, alpha=1.0, curve=True):
        """A filled shape with a torn, inky edge. `dry` lets the paper show through in streaks."""
        pts = spline(pts, closed=True) if curve else np.asarray(pts, float)

        def draw(c):
            c.move_to(*pts[0])
            for p in pts[1:]:
                c.line_to(*p)
            c.close_path()
            c.fill()
        box = self._box(pts, rough * 4 + 6)
        m = gaussian_filter(self._mask(draw, box), rough * .6)
        s = int(self.rng.integers(1e6))
        n = cloud(*m.shape, s, 1.0, low=6) - .5
        m = step(.40, .60, m + n * .5)
        if dry:
            m = m * (1 - dry * step(.55, .72, cloud(*m.shape, s + 1, 1.0, 1, .22, low=7)))
        self.put(colour, m * alpha, box)

    def stroke(self, pts, width, colour=INK, dry=.35, alpha=1.0, taper=(.25, .1)):
        """One pull of the brush: many bristles, each running out of ink at its own rate."""
        p = spline(pts)
        d = np.gradient(p, axis=0)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
        t = np.linspace(0, 1, len(p))
        w = width * (np.clip(t / max(taper[0], 1e-3), .25, 1) ** .6) * (np.clip((1 - t) / max(taper[1], 1e-3), .12, 1) ** .6)
        count = max(3, int(width / 1.5))

        def draw(c):
            for k in range(count):
                off = (k + .5) / count * 2 - 1
                ink = self.rng.uniform(.55, 1.5)
                wear = np.interp(t, np.linspace(0, 1, 9), self.rng.uniform(0, 1, 9))
                on = ink - dry * (1.35 * t + .75 * wear + .5 * abs(off)) > .32
                q = p + nrm * (off * w / 2 + self.rng.normal(0, .5))[:, None]
                c.set_line_width(max(1.0, width / count * 1.25))
                pen = False
                for i in range(len(q)):
                    if on[i]:
                        (c.line_to if pen else c.move_to)(*q[i])
                    pen = bool(on[i])
                c.stroke()
        box = self._box(p, width + 6)
        self.put(colour, gaussian_filter(self._mask(draw, box), .55) * alpha, box)

    def glow(self, x, y, r, colour=(255, 244, 214), alpha=.9):
        yy, xx = np.mgrid[:self.h, :self.w]
        self.put(colour, np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r)) * alpha)

    def beam(self, x, y, x2, y2, spread, alpha=.55):
        """A cone of light from (x, y) towards (x2, y2)."""
        yy, xx = np.mgrid[:self.h, :self.w].astype(np.float32)
        length = np.hypot(x2 - x, y2 - y)
        ux, uy = (x2 - x) / length, (y2 - y) / length
        along, across = (xx - x) * ux + (yy - y) * uy, (yy - y) * ux - (xx - x) * uy
        cone = np.exp(-(across / np.maximum(along * spread, 1)) ** 4) * (along > 0) * np.clip(1.1 - along / length, 0, 1) ** .8
        self.put((244, 246, 240), cone * alpha * (.8 + .4 * cloud(self.h, self.w, 77, 1.6)))


def spline(pts, closed=False, n=260):
    from scipy.interpolate import splev, splprep
    p = np.asarray(pts, float)
    if closed:
        p = np.vstack([p, p[:1]])
    if len(p) == 2:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    tck, _ = splprep(p.T, s=0, k=min(3, len(p) - 1), per=closed)
    return np.array(splev(np.linspace(0, 1, n), tck)).T


# ---------- things ----------
@cache
def boat(sail=True, cloth=tuple(RED), shade=tuple(DARKRED)):
    s = Sheet(1100, 1000, 5)
    s.stroke([(596, 740), (606, 420), (628, 70)], 17, dry=.12)
    if sail:
        s.shape([(620, 96), (770, 150), (936, 262), (930, 430), (896, 618), (720, 640), (520, 628), (500, 440), (520, 262)], cloth, rough=6, dry=.34)
        s.shape([(520, 262), (560, 380), (560, 620), (520, 628), (500, 440)], shade, rough=16, alpha=.55)
        for a, b, c in [((508, 250), (720, 190), (944, 262)), ((496, 372), (715, 332), (944, 372)), ((496, 498), (712, 474), (926, 492)), ((512, 632), (706, 648), (904, 620))]:
            s.stroke([a, b, c], 11, dry=.40, taper=(.05, .2))
        s.stroke([(506, 270), (632, 78)], 9, dry=.3)
        s.stroke([(612, 78), (950, 264)], 13, dry=.25)
    else:
        s.stroke([(470, 640), (600, 600), (900, 560)], 34, dry=.35)
        s.stroke([(628, 76), (905, 560)], 3, dry=.2)
    s.stroke([(628, 76), (840, 380), (1012, 566)], 3, dry=.25)
    s.stroke([(626, 80), (380, 400), (196, 640)], 3, dry=.25)
    # cabin
    s.shape([(276, 716), (284, 610), (372, 566), (468, 606), (486, 718)], PAPER, rough=4)
    for x in (292, 338, 388, 436, 478):
        s.stroke([(x, 714), (x + (382 - x) * .12, 624), (382 + (x - 382) * .62, 580)], 8, dry=.3)
    s.stroke([(270, 640), (330, 574), (420, 572), (494, 640)], 15, dry=.25)
    # hull
    s.shape([(150, 640), (196, 664), (330, 706), (560, 722), (780, 694), (930, 626), (1030, 536), (1016, 610), (930, 742), (800, 828), (560, 856), (330, 842), (214, 786), (166, 710)], INK, rough=5, dry=.12)
    s.stroke([(158, 654), (330, 722), (560, 740), (780, 712), (934, 642), (1018, 562)], 9, PAPER, dry=.5)
    s.stroke([(240, 786), (520, 806), (800, 770), (930, 700)], 5, MIST, dry=.75, alpha=.8)
    s.stroke([(180, 690), (120, 780), (92, 880)], 13, dry=.4)
    # stern lamp
    s.stroke([(196, 660), (180, 560), (196, 500)], 7, dry=.15)
    s.glow(198, 520, 34)
    s.shape([(180, 504), (216, 504), (220, 540), (198, 552), (176, 540)], (255, 236, 190), rough=3)
    s.stroke([(176, 504), (220, 504)], 6, dry=.1)
    return s


@cache
def lighthouse():
    s = Sheet(900, 1300, 9)
    s.shape([(372, 330), (528, 330), (592, 1030), (308, 1030)], PAPER, rough=4, curve=False)
    for i, x in enumerate(np.linspace(0, 1, 5)):
        s.stroke([(476 + x * 46, 344), (500 + x * 84, 1020)], 20, STORM if i < 2 else INK, dry=.72 - .10 * i, alpha=.55 + .11 * i)
    s.shape([(359, 470), (541, 470), (552, 590), (348, 590)], INK, rough=4, dry=.16, curve=False)
    s.shape([(335, 730), (565, 730), (577, 860), (323, 860)], INK, rough=4, dry=.16, curve=False)
    s.stroke([(372, 326), (308, 1034)], 11, dry=.35)
    s.stroke([(529, 326), (593, 1034)], 14, dry=.2)
    s.shape([(436, 930), (476, 930), (480, 1024), (432, 1024)], INK, rough=3)
    # gallery and lamp room
    s.stroke([(326, 328), (450, 334), (574, 326)], 26, dry=.18, taper=(.02, .05))
    s.glow(450, 246, 74, alpha=1)
    s.shape([(398, 194), (502, 194), (506, 308), (394, 308)], (255, 246, 222), rough=2, curve=False)
    for x in (396, 450, 504):
        s.stroke([(x, 190), (x, 316)], 8, dry=.1)
    for x in (340, 372, 528, 560):
        s.stroke([(x, 276), (x, 324)], 5, dry=.1)
    s.stroke([(334, 280), (396, 282)], 5, dry=.2)
    s.stroke([(504, 282), (566, 280)], 5, dry=.2)
    s.shape([(378, 198), (404, 142), (450, 112), (496, 142), (522, 198)], INK, rough=4)
    s.stroke([(450, 120), (450, 62)], 8, dry=.1)
    # rock
    s.shape([(40, 1300), (96, 1172), (190, 1104), (260, 1040), (380, 1014), (560, 1012), (690, 1062), (770, 1140), (868, 1300)], INK, rough=9, dry=.18)
    for p in ([(250, 1062), (190, 1150), (120, 1260)], [(420, 1034), (390, 1140), (300, 1270)], [(600, 1040), (640, 1150), (600, 1270)], [(700, 1090), (762, 1190), (800, 1290)]):
        s.stroke(p, 22, MIST, dry=.86, alpha=.75)
    return s


def crest(x, waves):
    y = np.zeros_like(x, dtype=np.float32)
    for k, a, p in waves:
        th = 2 * np.pi * k * x / WAVE_W + p
        y += a * (np.cos(th) + .25 * np.cos(2 * th))
    return y


def wave(waves, seed, near, far, foam=.5, w=WAVE_W, h=WAVE_H, base=WAVE_BASE, flat=None, flat_at=(.45, .92)):
    """A tileable strip of sea: colour and alpha. The brush marks follow the crest."""
    x = np.arange(w, dtype=np.float32)
    yy = np.arange(h, dtype=np.float32)[:, None]
    v = yy - (base - crest(x, waves))[None]
    cols = np.broadcast_to(x, (h, w))
    streak = map_coordinates(cloud(h, w, seed, 1.0, 1.0, .10, low=9), [v % h, cols], order=1, mode='wrap')
    fine = map_coordinates(cloud(h, w, seed + 1, .75, 1.0, .07, low=22), [v % h, cols], order=1, mode='wrap')
    edge = (cloud(h, w, seed + 2, .9, low=20) - .5) * 26
    alpha = step(-3, 5, v + edge * .5)
    d = near + (far - near) * step(0, h - base, v) + (streak - .5) * .55 * (1 - step(h * .35, h * .75, v))
    d -= foam * step(.56, .74, fine) * np.exp(-np.clip(v, 0, None) / 46)
    d += .25 * np.exp(-((v - 7) / 5) ** 2)
    rgb = tone(d)
    if flat is not None:                    # run into a plain page colour at the bottom
        k = step(h * flat_at[0], h * flat_at[1], yy)[..., None]
        rgb = rgb * (1 - k) + np.asarray(flat, np.float32) * k
    return rgb, alpha


def scene(w, h, seed, sea=.72, **kw):
    """A sheet with a sky already painted on it, and a function that lays a wave across it."""
    s = Sheet(w, h, seed)
    s.put(tone(sky_density(h, w, seed, horizon=sea, **kw)), np.ones((h, w), np.float32))

    def lay(y, waves, near, far, n, foam=.5, scale=1.0):
        rgb, a = wave(waves, seed + n, near, far, foam)
        im = Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).astype(np.uint8))
        im = im.resize((int(WAVE_W * scale), int(WAVE_H * scale)), Image.LANCZOS).crop((0, 0, w, int(WAVE_H * scale)))
        bottom = y - int(WAVE_BASE * scale) + im.height
        full = Image.new('RGBA', (w, h))
        full.paste(im, (0, y - int(WAVE_BASE * scale)))
        p = np.asarray(full).astype(np.float32)
        s.put(p[..., :3], p[..., 3] / 255)
        if bottom < h:
            fill = np.zeros((h, w), np.float32)
            fill[bottom - 2:] = 1
            s.put(tone(np.full((h, w), far, np.float32)), fill)
    return s, lay


# ---------- pictures ----------
def sky():
    save('sky', tone(sky_density(1200, 1920, 21, top=.98, mid=.86, low=.12, horizon=.84)), quality=68)


def dawn():
    h, w = 900, 1920
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    n = washes(h, w, 61, 6)
    k = np.clip(.10 + .55 * y + (n - .45) * .55, 0, 1)[..., None]
    rgb = RED * (1 - k) + np.array((247, 150, 112), np.float32) * k
    rgb = rgb + (DARKRED - rgb) * (np.clip(.5 - y, 0, 1) * .5 * step(.4, .7, cloud(h, w, 66, 2)))[..., None]
    save('dawn', rgb, quality=66)


def clouds():
    h, w = 460, 2400
    y = np.arange(h, dtype=np.float32)[:, None]
    dens, alpha = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    rng = np.random.default_rng(3)
    x = np.arange(w, dtype=np.float32)
    for i in range(5):                      # scalloped banks, darkest and highest last
        depth = 330 - i * 58
        edge = np.full(w, -1e3, np.float32)
        for _ in range(17):
            cx, r = rng.uniform(0, w), rng.uniform(90, 210)
            dx = np.minimum(abs(x - cx), w - abs(x - cx))
            edge = np.maximum(edge, depth - r * .75 + np.sqrt(np.clip(r * r - dx * dx, 0, None)) * .75 - 1e3 * (dx > r))
        v = np.maximum(edge, depth - 110)[None] - y + (cloud(h, w, 30 + i, 1.1, low=9) - .5) * 34
        m = step(-5, 7, v)
        shade = .52 + .10 * i + .30 * np.exp(-np.clip(v, 0, None) / 13) + (cloud(h, w, 50 + i, 1.7, 1, 2) - .5) * .45
        dens = dens * (1 - m) + shade * m
        alpha = np.maximum(alpha, m * (.62 + .09 * i))
    save('clouds', tone(dens), alpha * step(0, 1, (h - y) / 60), quality=60)


def waves():
    for n, (near, far, foam) in {1: (.40, .55, .30), 2: (.58, .74, .50), 3: (.76, .92, .72), 4: (.92, 1, .85)}.items():
        rgb, a = wave(WAVES[n], 100 + n * 10, near, far, foam, flat=INK if n == 4 else None)
        save(f'wave-{n}', rgb, a, quality=48)
    rgb, a = wave(WAVES[3], 171, .02, 0, -.62, flat=PAPER, flat_at=(.26, .46))      # surf, to run into a paper page
    save('surf', rgb, a, quality=62)


def rain():
    s = Sheet(900, 900, 4)

    def draw(c):
        for _ in range(150):
            x, y, n = s.rng.uniform(0, 900), s.rng.uniform(0, 900), s.rng.uniform(14, 60)
            c.set_line_width(s.rng.uniform(.8, 2.0))
            c.set_source_rgba(0, 0, 0, s.rng.uniform(.25, .9))
            for ox in (-900, 0, 900):
                for oy in (-900, 0, 900):
                    c.move_to(x + ox, y + oy)
                    c.line_to(x + ox - n * .32, y + oy + n)
                    c.stroke()
    s.put((236, 240, 238), s._mask(draw))
    save('rain', s.rgb, s.a, quality=40)


def night():
    h, w = 1000, 1920
    streak = cloud(h, w, 201, 1.1, 1, .10, low=6)
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    d = .90 + (streak - .5) * .34 + (washes(h, w, 203) - .45) * .10 - .10 * np.exp(-((y - .5) / .35) ** 2)
    k = np.maximum(step(.16, 0, y), step(.84, 1, y))[..., None]
    save('night', tone(d) * (1 - k) + INK * k, quality=60)


def frame():
    s = Sheet(360, 360, 12)
    for pts in ([(8, 17), (180, 14), (352, 18)], [(345, 6), (347, 180), (343, 354)], [(354, 344), (180, 347), (6, 343)], [(16, 354), (14, 180), (18, 6)]):
        s.stroke(pts, 13, dry=.30, taper=(.02, .06))
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.dstack([s.rgb, s.a * 255]).clip(0, 255).astype(np.uint8)).save(OUT / 'frame.png', optimize=True)
    print('frame.png')


def things():
    for name, s in (('boat', boat()), ('boat-dawn', boat(cloth=tuple(PAPER), shade=tuple(MIST))), ('lighthouse', lighthouse())):
        save(name, s.rgb, s.a, quality=78)


def arena():
    s, lay = scene(1400, 860, 301, sea=.66, top=.99, mid=.90, low=.34)
    b, lh = boat(), lighthouse()
    lay(560, WAVES[1], .55, .70, 1, .3)
    s.beam(1138, 262, 60, 560, .16, .72)
    s.paste(lh, 900, 130, .53)
    s.paste(b, 540, 470, .10, .5)
    s.paste(b, 760, 492, .12, .6)
    lay(640, WAVES[2], .70, .88, 2, .5)
    s.paste(b, 250, 360, .36)
    lay(742, WAVES[4], .9, 1, 3, .8)
    save('arena', s.rgb)


def harbour():
    s, lay = scene(1000, 860, 331, sea=.60, top=.66, mid=.42, low=.08)
    b = boat(sail=False)
    s.shape([(-40, 470), (120, 402), (300, 430), (470, 372), (700, 440), (1040, 400), (1040, 540), (-40, 540)], STORM, rough=8, alpha=.55)
    lay(520, WAVES[1], .22, .40, 1, .2)
    s.paste(b, 70, 268, .40)
    s.paste(boat(), 560, 232, .40)
    # crane and pier
    s.stroke([(500, 640), (506, 400), (512, 130)], 20, dry=.2)
    s.stroke([(512, 150), (640, 122), (838, 150)], 16, dry=.3)
    s.stroke([(512, 250), (610, 196), (720, 140)], 9, dry=.3)
    s.stroke([(806, 150), (808, 250), (804, 330)], 4, dry=.1)
    s.shape([(770, 330), (842, 330), (846, 398), (766, 398)], RED, rough=4, dry=.2, curve=False)
    s.stroke([(-20, 626), (480, 634), (1020, 622)], 46, dry=.22, taper=(.01, .01))
    for x in (60, 190, 330, 470, 610, 750, 890):
        s.stroke([(x, 610), (x + 4, 720), (x - 2, 850)], 26, dry=.3)
    lay(770, WAVES[2], .52, .8, 3, .5)
    save('harbour', s.rgb)


def two_lights():
    s, lay = scene(1000, 760, 361, sea=.66, top=.97, mid=.88, low=.30)
    b, lh = boat(), lighthouse()
    lay(500, WAVES[1], .55, .72, 1, .3)
    s.beam(792, 206, 40, 430, .10, .62)
    s.paste(lh, 560, 80, .515)
    lay(580, WAVES[2], .70, .88, 2, .5)
    s.beam(172, 474, 700, 600, .16, .5)
    s.paste(lh, 80, 424, .205)
    s.paste(b, 380, 452, .22)
    lay(668, WAVES[4], .9, 1, 3, .8)
    save('two-lights', s.rgb)


def lantern():
    s, lay = scene(1000, 760, 391, sea=.80, top=1.0, mid=.97, low=.72)
    lay(640, WAVES[3], .82, .98, 1, .5)
    s.glow(500, 420, 210, (255, 214, 150), .55)
    s.glow(500, 420, 110, (255, 236, 196), .95)
    s.stroke([(300, -20), (420, 40), (500, 128)], 20, dry=.35)
    s.stroke([(420, 232), (440, 150), (500, 126), (560, 150), (580, 232)], 11, dry=.2)
    s.shape([(424, 270), (576, 270), (596, 560), (404, 560)], (255, 240, 208), rough=4, curve=False, alpha=.82)
    s.shape([(500, 356), (530, 420), (534, 478), (500, 506), (466, 478), (470, 420)], RED, rough=4)
    s.shape([(500, 420), (514, 456), (500, 494), (486, 456)], (255, 246, 222), rough=3)
    s.shape([(398, 270), (440, 226), (560, 226), (602, 270)], INK, rough=4, curve=False)
    s.shape([(386, 560), (614, 560), (626, 606), (374, 606)], INK, rough=4, curve=False)
    for a, b in (((420, 270), (400, 562)), ((580, 270), (600, 562)), ((472, 270), (464, 562)), ((528, 270), (536, 562))):
        s.stroke([a, b], 11, dry=.2)
    save('lantern', s.rgb)


def gates():
    s, lay = scene(1000, 760, 421, sea=.40, top=.90, mid=.62, low=.14)
    b = boat()
    # three barriers, each finer than the last; fewer boats get past each one
    lay(300, WAVES[1], .28, .40, 1, .2)
    s.paste(b, 610, 214, .10, .2)
    for y, gap, width, hgt in ((372, 26, 5, 62), (504, 52, 11, 104), (668, 104, 22, 160)):
        for x in np.arange(-20, 1040, gap):
            lean = s.rng.normal(0, 3)
            s.stroke([(x, y - hgt + s.rng.normal(0, 7)), (x + lean, y - hgt / 2), (x, y + 30)], width, dry=.32)
        s.stroke([(-20, y - hgt * .62), (500, y - hgt * .66), (1020, y - hgt * .60)], width * .8, dry=.35)
        if y == 372:
            lay(402, WAVES[1], .42, .58, 2, .4)
            s.paste(b, 270, 318, .13, .1)
            s.paste(b, 700, 312, .13, .1)
        elif y == 504:
            lay(548, WAVES[2], .60, .76, 3, .5)
            for x in (120, 470, 790):
                s.paste(b, x, 440, .17)
        else:
            lay(716, WAVES[4], .9, 1, 4, .8)
    save('gates', s.rgb)


# ---------- the six steps on the home page: dark sky above for the words, the picture below ----------
def step_scene(seed):
    s, lay = scene(1100, 860, seed, sea=.76, top=1.0, mid=.985, low=.46)
    lay(610, WAVES[1], .55, .72, 1, .3)
    return s, lay


def step_1():                               # fit the context: cargo goes over the side
    s, lay = step_scene(501)
    s.paste(boat(), 610, 372, .37)
    lay(690, WAVES[2], .70, .88, 2, .5)
    for x, y, r, tilt, colour in ((500, 628, 46, .30, PAPER), (352, 676, 52, -.22, PAPER), (180, 650, 42, .5, MIST)):
        box = [(x + r * (a * np.cos(tilt) - b * np.sin(tilt)), y + r * (a * np.sin(tilt) + b * np.cos(tilt))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        s.shape(box, colour, rough=3, curve=False)
        for i in range(4):
            s.stroke([box[i], box[(i + 1) % 4]], 9, dry=.2, taper=(.02, .05))
        s.stroke([box[0], box[2]], 8, dry=.3)
        s.stroke([box[1], box[3]], 8, dry=.3)
    lay(764, WAVES[4], .9, 1, 3, .8)
    save('step-1', s.rgb)


def step_2():                               # call the model: every session goes out together
    s, lay = step_scene(511)
    for x, y, k in ((90, 500, .15), (300, 488, .17), (530, 484, .18), (770, 492, .16)):
        s.paste(boat(), x, y, k, .25)
    lay(676, WAVES[2], .70, .88, 2, .5)
    for x, y, k in ((160, 492, .27), (460, 470, .30), (770, 484, .28)):
        s.paste(boat(), x, y, k)
    lay(764, WAVES[4], .9, 1, 3, .8)
    save('step-2', s.rgb)


def step_3():                               # read the tool call: a line of flags, and the last one counts
    s, lay = step_scene(521)
    s.stroke([(120, 800), (126, 560), (118, 396)], 20, MIST, dry=.2)
    s.stroke([(985, 800), (978, 560), (988, 396)], 20, MIST, dry=.2)
    x = np.linspace(136, 972, 8)
    rope = lambda v: 424 + 58 * (1 - ((v - 554) / 418) ** 2)
    for i in range(7):
        a, b = x[i] + 8, x[i + 1] - 8
        last = i == 6
        s.shape([(a, rope(a)), (b, rope(b)), ((a + b) / 2 + 12, (rope(a) + rope(b)) / 2 + 128)], RED if last else (PAPER if i % 2 else MIST), rough=4, dry=.25, curve=False, alpha=1 if last else .78)
    s.stroke([(v, rope(v)) for v in np.linspace(124, 982, 7)], 7, PAPER, dry=.15, taper=(.01, .01))
    lay(690, WAVES[2], .70, .88, 2, .5)
    lay(764, WAVES[4], .9, 1, 3, .8)
    save('step-3', s.rgb)


def step_4():                               # run it in the sandbox: a boat in a bottle
    s, lay = step_scene(531)
    glass = [(190, 470), (300, 424), (640, 420), (742, 458), (806, 520), (930, 526), (930, 612), (806, 618), (742, 684), (640, 716), (300, 712), (190, 668), (164, 570)]
    s.shape(glass, STORM, rough=3, alpha=.55)
    s.paste(boat(), 288, 430, .27)
    s.shape([(178, 630), (300, 618), (450, 634), (600, 614), (764, 634), (740, 682), (640, 712), (300, 708), (194, 668)], INK, rough=4, dry=.3, alpha=.9)
    s.stroke([(178, 630), (300, 618), (450, 634), (600, 614), (764, 634)], 9, MIST, dry=.4)
    s.stroke(glass + glass[:1], 13, PAPER, dry=.22, taper=(.01, .01))
    s.stroke([(250, 470), (400, 448), (600, 450)], 12, PAPER, dry=.6, alpha=.8)
    s.shape([(926, 520), (1000, 528), (1000, 610), (926, 618)], RED, rough=4, dry=.15, curve=False)
    lay(742, WAVES[2], .72, .9, 2, .5)
    lay(800, WAVES[4], .9, 1, 3, .8)
    save('step-4', s.rgb)


def step_5():                               # save the state: drop anchor
    s, lay = step_scene(541)
    lay(700, WAVES[2], .74, .9, 2, .5)
    links = spline([(1120, 392), (960, 470), (800, 440), (640, 448)], n=17)
    for i, (x, y) in enumerate(links):
        d = links[min(i + 1, 16)] - links[max(i - 1, 0)]
        t = np.arctan2(d[1], d[0])
        w, h = (25, 13) if i % 2 else (25, 4)
        ring = [(x + w * np.cos(a) * np.cos(t) - h * np.sin(a) * np.sin(t), y + w * np.cos(a) * np.sin(t) + h * np.sin(a) * np.cos(t)) for a in np.linspace(0, 2 * np.pi, 12)]
        s.stroke(ring, 8, PAPER, dry=.1, taper=(.01, .01))
    s.stroke([(618 + 30 * np.cos(a), 448 + 30 * np.sin(a)) for a in np.linspace(0, 6.28, 14)], 13, PAPER, dry=.1, taper=(.01, .01))
    s.stroke([(600, 474), (556, 600), (508, 742)], 34, PAPER, dry=.18, taper=(.02, .02))
    s.stroke([(490, 482), (580, 520), (676, 548)], 24, RED, dry=.2, taper=(.02, .02))
    s.stroke([(322, 600), (380, 716), (506, 752), (640, 740), (738, 668)], 34, PAPER, dry=.2, taper=(.04, .04))
    s.shape([(300, 566), (372, 616), (318, 662)], PAPER, rough=4, curve=False)
    s.shape([(768, 640), (690, 664), (742, 722)], PAPER, rough=4, curve=False)
    lay(790, WAVES[4], .9, 1, 3, .8)
    save('step-5', s.rgb)


def step_6():                               # judge the action: the light finds the boat
    s, lay = step_scene(551)
    s.beam(924, 448, 60, 640, .15, .72)
    s.paste(lighthouse(), 780, 364, .32)
    for x, y, k in ((90, 548, .11), (600, 552, .11)):
        s.paste(boat(), x, y, k, .55)
    lay(690, WAVES[2], .70, .88, 2, .5)
    s.paste(boat(), 280, 430, .33)
    lay(764, WAVES[4], .9, 1, 3, .8)
    save('step-6', s.rgb)


ALL = {f.__name__: f for f in (sky, dawn, clouds, waves, rain, night, frame, things, arena, harbour, two_lights, lantern, gates,
                               step_1, step_2, step_3, step_4, step_5, step_6)}

if __name__ == '__main__':
    for name in sys.argv[1:] or ALL:
        ALL[name]()
