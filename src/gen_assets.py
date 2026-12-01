#!/usr/bin/env python3
"""Original HUD art for the Hyrule Warriors DE companion. No ripped assets."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import layout as L

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "HyruleWarriorsDS" / "dualscreen" / "img"
FONT_DIR = ROOT / "fonts"
CINZEL = FONT_DIR / "cinzel-900.ttf"
CINZEL7 = FONT_DIR / "cinzel-700.ttf"

GOLD_HI = (255, 236, 170)
GOLD_MID = (220, 176, 64)
GOLD_DEEP = (150, 108, 28)
GOLD_DARK = (88, 58, 12)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def save(im: Image.Image, name: str) -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    path = IMG / name
    im.save(path, "PNG", optimize=True)
    print(f"  {path.name} {im.size} {im.mode} {path.stat().st_size}")


# ---------------------------------------------------------------------------
# Parchment
# ---------------------------------------------------------------------------
def torn_parchment(w: int, h: int, seed: int = 19) -> Image.Image:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    # Warm mid-brown field, slightly lighter in the centre
    base = np.stack([
        np.full((h, w), 126.0),
        np.full((h, w), 92.0),
        np.full((h, w), 52.0),
    ], axis=-1)
    cx, cy = w / 2, h / 2
    dist = np.sqrt(((xx - cx) / (w * 0.62)) ** 2 + ((yy - cy) / (h * 0.62)) ** 2)
    base += ((1.0 - np.clip(dist, 0, 1.3)) * 18)[..., None] * np.array([1.1, 0.95, 0.7])
    # Multi-octave fibre noise
    noise = np.zeros((h, w), dtype=np.float32)
    for octv, amp in ((6, 16), (18, 10), (48, 6), (120, 3.5)):
        sh, sw = max(2, h // octv), max(2, w // octv)
        small = rng.random((sh, sw)).astype(np.float32)
        big = np.array(
            Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC),
            dtype=np.float32,
        )
        noise += (big / 255.0 - 0.5) * amp
    # Horizontal fibres
    fibres = 3.0 * np.sin(yy * 0.11 + xx * 0.015 + 2 * np.sin(yy * 0.03))
    arr = base + noise[..., None] + fibres[..., None] * np.array([0.9, 0.7, 0.4])
    # Darker rim (still on the page, before the tear)
    rim = np.clip(dist, 0, 1.4) ** 1.8 * 28
    arr -= rim[..., None] * np.array([0.9, 1.0, 1.1])
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    page = Image.fromarray(arr, "RGB")

    # Deckle / torn alpha, with a dark table behind
    table = np.stack([
        np.full((h, w), 28.0),
        np.full((h, w), 18.0),
        np.full((h, w), 10.0),
    ], axis=-1)
    tnoise = rng.random((h // 8, w // 8)).astype(np.float32)
    tbig = np.array(Image.fromarray((tnoise * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32)
    table += (tbig / 255.0 - 0.5)[..., None] * 8
    table = np.clip(table, 0, 255).astype(np.uint8)
    table_im = Image.fromarray(table, "RGB")

    # Edge distance with noisy bite
    margin = 28
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(np.float32)
    bite = np.zeros((h, w), dtype=np.float32)
    for octv, amp in ((10, 14), (24, 9), (60, 5)):
        sh, sw = max(2, h // octv), max(2, w // octv)
        small = rng.random((sh, sw)).astype(np.float32)
        big = np.array(
            Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC),
            dtype=np.float32,
        )
        bite += (big / 255.0 - 0.5) * amp
    # A few deeper tears
    for _ in range(18):
        side = int(rng.integers(0, 4))
        pos = int(rng.integers(40, (w if side < 2 else h) - 40))
        depth = float(rng.uniform(10, 28))
        width = float(rng.uniform(40, 140))
        if side == 0:  # top
            dx, dy = xx - pos, yy
        elif side == 1:  # bottom
            dx, dy = xx - pos, (h - 1 - yy)
        elif side == 2:  # left
            dx, dy = yy - pos, xx
        else:
            dx, dy = yy - pos, (w - 1 - xx)
        tear = depth * np.exp(-(dx ** 2) / (2 * width * width)) * np.exp(-(np.clip(dy, 0, 80) ** 2) / (2 * (depth * 1.4) ** 2))
        bite -= tear
    alpha_d = edge + bite - margin
    alpha = np.clip(alpha_d * 18, 0, 255).astype(np.uint8)
    # Soften the deckle
    a_im = Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(1.2))
    # Darken the torn lip
    lip = Image.fromarray(np.clip((12 - alpha_d) * 10, 0, 80).astype(np.uint8), "L")
    dark = Image.new("RGB", (w, h), (42, 26, 12))
    page = Image.composite(dark, page, lip)

    out = table_im.convert("RGBA")
    pg = page.convert("RGBA")
    pg.putalpha(a_im)
    # Soft drop of the page onto the table
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh.putalpha(a_im.point(lambda v: int(v * 0.55)))
    sh = sh.transform((w, h), Image.Transform.AFFINE, (1, 0, -4, 0, 1, -7))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    out = Image.alpha_composite(out, sh)
    out = Image.alpha_composite(out, pg)
    return out.convert("RGB")


# ---------------------------------------------------------------------------
# Gold 3D typography
# ---------------------------------------------------------------------------
def gold_glyph(ch: str, cap: int, font_path=None) -> Image.Image:
    """Beveled gold serif glyph with a soft drop shadow, transparent ground."""
    font_path = font_path or CINZEL
    size = cap
    font = ImageFont.truetype(str(font_path), size)
    # Measure with padding for shadow and bevel
    bbox = font.getbbox(ch)
    gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = max(16, cap // 8)
    W, H = gw + pad * 2, gh + pad * 2
    # Mask
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((pad - bbox[0], pad - bbox[1]), ch, font=font, fill=255)
    # Slightly tighter for punctuation
    # Height field ≈ distance inside the glyph (coarse)
    inv = ImageChops.invert(mask)
    # Use a few dilate/blur bands as "depth"
    layers = []
    m = mask
    for k, blur in enumerate((0, 1, 2, 3, 5)):
        mm = m.filter(ImageFilter.GaussianBlur(blur)) if blur else m
        layers.append(np.array(mm, dtype=np.float32) / 255.0)

    inside = layers[0]
    # Light from upper left: shift mask
    up = np.array(mask.transform((W, H), Image.Transform.AFFINE, (1, 0, 2, 0, 1, 3)), dtype=np.float32) / 255.0
    down = np.array(mask.transform((W, H), Image.Transform.AFFINE, (1, 0, -2, 0, 1, -3)), dtype=np.float32) / 255.0
    highlight = np.clip(inside - up, 0, 1)
    shade = np.clip(inside - down, 0, 1)
    edge = np.clip(layers[0] - layers[2], 0, 1)

    rgb = np.zeros((H, W, 3), dtype=np.float32)
    # Base gold
    for i, c in enumerate(GOLD_MID):
        rgb[..., i] = c
    # Shade toward deep/dark
    for i, c in enumerate(GOLD_DARK):
        rgb[..., i] = rgb[..., i] * (1 - shade * 0.85) + c * (shade * 0.85)
    # Highlight toward hi
    for i, c in enumerate(GOLD_HI):
        rgb[..., i] = rgb[..., i] * (1 - highlight * 0.9) + c * (highlight * 0.9)
    # Thin dark outline where coverage falls
    for i, c in enumerate((40, 24, 6)):
        rgb[..., i] = rgb[..., i] * (1 - edge * 0.65) + c * (edge * 0.65)
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    glyph = Image.fromarray(rgb, "RGB")
    a = mask.point(lambda v: 255 if v > 20 else int(v * 12))
    a = a.filter(ImageFilter.GaussianBlur(0.6))
    glyph = glyph.convert("RGBA")
    glyph.putalpha(a)

    # Drop shadow
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(mask.point(lambda v: int(v * 0.55)))
    sh = sh.transform((W, H), Image.Transform.AFFINE, (1, 0, -3, 0, 1, -5))
    sh = sh.filter(ImageFilter.GaussianBlur(3.5))
    out = Image.alpha_composite(out, sh)
    out = Image.alpha_composite(out, glyph)
    return out


def gold_digit_sheet() -> None:
    # Digits share a common cap box so a number lines up on the baseline.
    cap = 220
    font = ImageFont.truetype(str(CINZEL), cap)
    def ink_bbox(im, pad=4):
        a = im.split()[-1]
        b = a.getbbox()
        if not b:
            return im
        l, t, r, bot = b
        l, t = max(0, l - pad), max(0, t - pad)
        r, bot = min(im.size[0], r + pad), min(im.size[1], bot + pad)
        return im.crop((l, t, r, bot))

    glyphs = {}
    inks = {}
    max_w = max_h = 0
    for ch in "0123456789,:":
        g = gold_glyph(ch, cap)
        glyphs[ch] = g
        ink = ink_bbox(g, pad=6)
        inks[ch] = ink
        if ch in "0123456789":
            max_w = max(max_w, ink.size[0])
            max_h = max(max_h, ink.size[1])
    def boxed(ch, name, shared=True):
        g = inks[ch]
        if not shared:
            save(g, name)
            return
        canvas = Image.new("RGBA", (max_w, max_h), (0, 0, 0, 0))
        x = (max_w - g.size[0]) // 2
        y = max_h - g.size[1]
        canvas.alpha_composite(g, (x, y))
        save(canvas, name)

    for i in range(10):
        boxed(str(i), f"d{i}.png", shared=True)
    boxed(",", "comma.png", shared=False)
    boxed(":", "colon.png", shared=False)

    save(gold_glyph("KOs", 120, CINZEL7), "word_kos.png")
    save(gold_glyph("Waiting for game", 72, CINZEL7), "waiting.png")


# ---------------------------------------------------------------------------
# Hearts
# ---------------------------------------------------------------------------
def _heart_pts(s, ox=0, oy=0, scale=1.0):
    pad = int(s * 0.08)
    pts = []
    for i in range(72):
        t = i / 71 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        nx = s / 2 + (x / 16.0) * (s / 2 - pad) * scale + ox
        ny = s / 2 - (y / 17.0) * (s / 2 - pad) * scale + oy + int(s * 0.04)
        pts.append((nx, ny))
    return pts


def heart_icon(kind: str, size: int = 256) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    # Shadow
    sh = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon(_heart_pts(s, 3, 6, 1.02), fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    im.alpha_composite(sh)

    # Gold rim (outer) then inner well / fill
    d = ImageDraw.Draw(im)
    d.polygon(_heart_pts(s, 0, 0, 1.0), fill=GOLD_DARK + (255,))
    d.polygon(_heart_pts(s, 0, 0, 0.92), fill=GOLD_MID + (255,))
    # highlight on the rim
    hi = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(hi).polygon(_heart_pts(s, -s * 0.02, -s * 0.03, 0.88), fill=GOLD_HI + (160,))
    # We'll clip highlight to the rim band later by subtracting inner
    inner = Image.new("L", (s, s), 0)
    ImageDraw.Draw(inner).polygon(_heart_pts(s, 0, 0, 0.78), fill=255)
    hr, hg, hb, ha = hi.split()
    ha = ImageChops.subtract(ha, inner)
    hi = Image.merge("RGBA", (hr, hg, hb, ha))
    im.alpha_composite(hi)

    # Inner well
    d.polygon(_heart_pts(s, 0, 0, 0.78), fill=(40, 14, 14, 255))

    def fill_heart(dest, clip_frac=1.0):
        fill = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fill)
        fd.polygon(_heart_pts(s, 0, 0, 0.78), fill=(120, 12, 16, 255))
        fd.polygon(_heart_pts(s, 0, 0, 0.70), fill=(200, 28, 34, 255))
        # glossy blobs
        fd.ellipse([int(s * 0.30), int(s * 0.26), int(s * 0.48), int(s * 0.42)], fill=(255, 170, 176, 200))
        fd.ellipse([int(s * 0.52), int(s * 0.28), int(s * 0.62), int(s * 0.38)], fill=(255, 220, 220, 120))
        if clip_frac < 0.995:
            mask = Image.new("L", (s, s), 0)
            ImageDraw.Draw(mask).rectangle([0, 0, int(s * clip_frac), s], fill=255)
            r, g, b, a = fill.split()
            fill = Image.merge("RGBA", (r, g, b, ImageChops.multiply(a, mask)))
        dest.alpha_composite(fill)

    if kind == "full":
        fill_heart(im, 1.0)
    elif kind == "half":
        fill_heart(im, 0.50)
    # empty: just the well
    # Gold inner lip
    d.line(_heart_pts(s, 0, 0, 0.78) + [_heart_pts(s, 0, 0, 0.78)[0]], fill=GOLD_DARK + (220,), width=max(2, s // 40))
    return im


# ---------------------------------------------------------------------------
# Rupee
# ---------------------------------------------------------------------------
def rupee_icon(size: int = 256) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = s / 2, s / 2 + s * 0.02
    w, h = s * 0.32, s * 0.42
    # shadow
    sh_pts = [(cx, cy - h + 8), (cx + w + 4, cy - h * 0.25 + 10), (cx + w + 4, cy + h * 0.25 + 12),
              (cx, cy + h + 14), (cx - w + 4, cy + h * 0.25 + 12), (cx - w + 4, cy - h * 0.25 + 10)]
    d.polygon(sh_pts, fill=(0, 0, 0, 110))
    pts = [(cx, cy - h), (cx + w, cy - h * 0.28), (cx + w, cy + h * 0.28),
           (cx, cy + h), (cx - w, cy + h * 0.28), (cx - w, cy - h * 0.28)]
    d.polygon(pts, fill=(10, 90, 40, 255))
    d.polygon([pts[0], pts[1], pts[2], pts[3]], fill=(8, 80, 34, 255))
    d.polygon([pts[0], pts[5], pts[4], pts[3]], fill=(48, 210, 100, 255))
    mid_l, mid_r = (cx - w * 0.32, cy), (cx + w * 0.26, cy)
    d.polygon([pts[0], mid_r, pts[3], mid_l], fill=(28, 170, 74, 255))
    d.polygon([pts[0], pts[5], (cx - w * 0.12, cy - h * 0.12)], fill=(190, 255, 210, 230))
    d.line(pts + [pts[0]], fill=(6, 46, 20, 255), width=max(3, s // 28))
    d.ellipse([cx - w * 0.32, cy - h * 0.32, cx - w * 0.08, cy - h * 0.12], fill=(235, 255, 240, 200))
    return im


# ---------------------------------------------------------------------------
# Crossed swords
# ---------------------------------------------------------------------------
def crossed_swords(size: int = 320, flip: bool = False) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    def one_sword(base, ang_deg, shade=0):
        layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cx, cy = s / 2, s / 2
        # Local coords: blade along +y (down) then rotate. We'll draw in a vertical sword
        # and rotate around centre.
        sw = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sw)
        # blade
        blade = [(cx - s * 0.045, cy + s * 0.02), (cx + s * 0.045, cy + s * 0.02),
                 (cx + s * 0.03, cy - s * 0.28), (cx, cy - s * 0.42), (cx - s * 0.03, cy - s * 0.28)]
        sd.polygon(blade, fill=(168 + shade, 176 + shade, 186 + shade, 255))
        # fuller / highlight
        sd.polygon([(cx - s * 0.012, cy + s * 0.00), (cx, cy - s * 0.36), (cx - s * 0.002, cy + s * 0.00)],
                   fill=(230, 236, 242, 200))
        # edge line
        sd.line([(cx, cy - s * 0.42), (cx + s * 0.045, cy + s * 0.02)], fill=(80, 86, 94, 200), width=2)
        # guard (gold)
        sd.rounded_rectangle([cx - s * 0.13, cy + s * 0.00, cx + s * 0.13, cy + s * 0.06],
                             radius=s * 0.02, fill=GOLD_MID + (255,))
        sd.rectangle([cx - s * 0.13, cy + s * 0.00, cx + s * 0.13, cy + s * 0.02], fill=GOLD_HI + (180,))
        sd.rounded_rectangle([cx - s * 0.13, cy + s * 0.00, cx + s * 0.13, cy + s * 0.06],
                             radius=s * 0.02, outline=GOLD_DARK + (255,), width=2)
        # grip
        sd.rounded_rectangle([cx - s * 0.035, cy + s * 0.05, cx + s * 0.035, cy + s * 0.22],
                             radius=s * 0.015, fill=GOLD_DEEP + (255,))
        sd.rectangle([cx - s * 0.035, cy + s * 0.05, cx - s * 0.01, cy + s * 0.22], fill=GOLD_MID + (120,))
        # pommel
        r = s * 0.045
        sd.ellipse([cx - r, cy + s * 0.20, cx + r, cy + s * 0.20 + 2 * r], fill=GOLD_MID + (255,))
        sd.ellipse([cx - r * 0.5, cy + s * 0.21, cx + r * 0.15, cy + s * 0.21 + r], fill=GOLD_HI + (180,))
        # rotate
        sw = sw.rotate(ang_deg, resample=Image.Resampling.BICUBIC, center=(cx, cy))
        return sw

    # Two swords, crossing
    a = one_sword(im, -38, 0)
    b = one_sword(im, 42, -20)
    # shadow
    sh = ImageChops.add(a.split()[-1], b.split()[-1], 2, 0)
    shadow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    shadow.putalpha(sh.point(lambda v: int(min(160, v * 0.5))))
    shadow = shadow.transform((s, s), Image.Transform.AFFINE, (1, 0, -3, 0, 1, -5))
    shadow = shadow.filter(ImageFilter.GaussianBlur(4))
    im.alpha_composite(shadow)
    im.alpha_composite(a)
    im.alpha_composite(b)
    if flip:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im


# ---------------------------------------------------------------------------
# Magic bar frame + fill
# ---------------------------------------------------------------------------
def magic_frame(w: int = 1600, h: int = 220) -> Image.Image:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([8, 14, w - 4, h - 4], radius=h // 2, fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    im.alpha_composite(sh)
    # Outer ornate body
    d.rounded_rectangle([4, 4, w - 6, h - 10], radius=h // 2 - 2, fill=GOLD_DARK + (255,))
    d.rounded_rectangle([10, 10, w - 12, h - 16], radius=h // 2 - 6, fill=GOLD_MID + (255,))
    # Highlight along the top
    d.arc([20, 10, w - 22, h - 20], 200, 340, fill=GOLD_HI + (160,), width=6)
    # End caps: circular bosses
    for cx in (h // 2 + 4, w - h // 2 - 6):
        r = h // 2 - 4
        cy = h // 2 - 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD_DARK + (255,))
        d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], fill=GOLD_MID + (255,))
        d.ellipse([cx - r + 10, cy - r + 8, cx - 4, cy], fill=GOLD_HI + (160,))
        # tiny centre
        cr = r // 4
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=GOLD_DEEP + (255,))
        d.ellipse([cx - cr + 3, cy - cr + 2, cx, cy], fill=GOLD_HI + (200,))
    # Well
    inset_x, inset_y = h // 2 + 8, 36
    d.rounded_rectangle([inset_x, inset_y, w - inset_x, h - inset_y - 8],
                        radius=(h - 2 * inset_y) // 2, fill=(18, 28, 14, 255))
    d.rounded_rectangle([inset_x, inset_y, w - inset_x, h - inset_y - 8],
                        radius=(h - 2 * inset_y) // 2, outline=GOLD_DARK + (255,), width=3)
    return im


def magic_fill(w: int = 1200, h: int = 80) -> Image.Image:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(18, 150, 42, 255))
    # horizontal gradient via strips
    for i in range(w):
        t = i / max(1, w - 1)
        col = lerp((16, 130, 36), (70, 230, 90), 0.3 + 0.7 * t)
        d.line([(i, 2), (i, h - 3)], fill=col + (255,))
    # top sheen
    d.rounded_rectangle([6, 3, w - 8, h // 3], radius=h // 5, fill=(210, 255, 200, 90))
    return im


# ---------------------------------------------------------------------------
# Special tray + pips
# ---------------------------------------------------------------------------
def special_tray(w: int = 840, h: int = 220) -> Image.Image:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([8, 12, w - 4, h - 4], radius=h // 3, fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    im.alpha_composite(sh)
    d.rounded_rectangle([4, 4, w - 6, h - 10], radius=h // 3, fill=GOLD_DARK + (255,))
    d.rounded_rectangle([10, 10, w - 12, h - 16], radius=h // 3 - 4, fill=GOLD_MID + (255,))
    d.rounded_rectangle([16, 12, w - 18, h // 3 + 4], radius=16, fill=GOLD_HI + (100,))
    # inner well
    d.rounded_rectangle([22, 22, w - 24, h - 26], radius=h // 4, fill=(42, 28, 10, 255))
    d.rounded_rectangle([22, 22, w - 24, h - 26], radius=h // 4, outline=GOLD_DARK + (255,), width=3)
    return im


def stock_pip(filled: bool, size: int = 160) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy, r = s // 2, s // 2, s // 2 - 8
    # shadow
    d.ellipse([cx - r + 4, cy - r + 8, cx + r + 4, cy + r + 10], fill=(0, 0, 0, 110))
    if filled:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD_DARK + (255,))
        d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], fill=GOLD_MID + (255,))
        d.ellipse([cx - r + 14, cy - r + 12, cx, cy], fill=GOLD_HI + (200,))
        # inner cabochon
        ir = r // 3
        d.ellipse([cx - ir, cy - ir + 4, cx + ir, cy + ir + 4], fill=GOLD_DEEP + (255,))
        d.ellipse([cx - ir + 4, cy - ir + 6, cx, cy], fill=(255, 220, 140, 200))
    else:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD_DARK + (255,))
        d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], fill=GOLD_DEEP + (255,))
        d.ellipse([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], fill=(28, 18, 8, 255))
        d.ellipse([cx - r + 16, cy - r + 14, cx - 4, cy], fill=(80, 56, 20, 80))
    return im


# ---------------------------------------------------------------------------
# Clock
# ---------------------------------------------------------------------------
def clock_face(size: int = 256) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy, r = s // 2, s // 2, s // 2 - 6
    d.ellipse([cx - r + 4, cy - r + 8, cx + r + 4, cy + r + 10], fill=(0, 0, 0, 120))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD_DARK + (255,))
    d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], fill=GOLD_MID + (255,))
    d.arc([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], 200, 330, fill=GOLD_HI + (160,), width=5)
    # face
    fr = r - 16
    d.ellipse([cx - fr, cy - fr, cx + fr, cy + fr], fill=(236, 220, 180, 255))
    d.ellipse([cx - fr, cy - fr, cx + fr, cy + fr], outline=GOLD_DARK + (255,), width=3)
    # ticks and numerals
    font = ImageFont.truetype(str(CINZEL7), max(16, s // 7))
    for hour in range(12):
        ang = math.radians(-90 + hour * 30)
        # tick
        r0, r1 = fr - 8, fr - 2
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        d.line([(x0, y0), (x1, y1)], fill=GOLD_DARK + (255,), width=2)
        if hour % 3 == 0:
            label = {0: "12", 3: "3", 6: "6", 9: "9"}[hour]
            # text position
            tx = cx + math.cos(ang) * (fr - s * 0.20)
            ty = cy + math.sin(ang) * (fr - s * 0.20)
            bbox = font.getbbox(label)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            d.text((tx - tw / 2 - bbox[0], ty - th / 2 - bbox[1]), label, font=font, fill=GOLD_DARK + (255,))
    # centre boss
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=GOLD_MID + (255,))
    d.ellipse([cx - 4, cy - 5, cx + 2, cy + 1], fill=GOLD_HI + (200,))
    return im


def clock_hand(kind: str, size: int = 256) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = s // 2, s // 2
    # Hands drawn pointing at 12 o'clock (up, 0°) so rotate_bind can use clock degrees.
    if kind == "hour":
        length, width = s * 0.28, 8
    else:
        length, width = s * 0.38, 6
    # gold tapered hand
    pts = [
        (cx - width, cy + 8),
        (cx + width, cy + 8),
        (cx + width * 0.4, cy - length),
        (cx - width * 0.4, cy - length),
    ]
    d.polygon(pts, fill=GOLD_DEEP + (255,))
    d.polygon([
        (cx - width * 0.3, cy),
        (cx, cy - length + 4),
        (cx - width * 0.05, cy),
    ], fill=GOLD_HI + (180,))
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=GOLD_MID + (255,))
    return im


# ---------------------------------------------------------------------------
# Settings gear
# ---------------------------------------------------------------------------
def gear_icon(size: int = 128) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy, r = s // 2, s // 2, s // 2 - 8
    # teeth
    teeth = 8
    for i in range(teeth):
        ang = math.radians(i * (360 / teeth) - 90)
        tx, ty = cx + math.cos(ang) * (r - 4), cy + math.sin(ang) * (r - 4)
        tr = r * 0.28
        d.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=GOLD_MID + (255,))
    d.ellipse([cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8], fill=GOLD_MID + (255,))
    d.ellipse([cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8], outline=GOLD_DARK + (255,), width=3)
    d.ellipse([cx - r * 0.38, cy - r * 0.38, cx + r * 0.38, cy + r * 0.38], fill=(40, 24, 8, 0))
    # punch hole
    hole = Image.new("L", (s, s), 255)
    ImageDraw.Draw(hole).ellipse([cx - r * 0.38, cy - r * 0.38, cx + r * 0.38, cy + r * 0.38], fill=0)
    rch, gch, bch, a = im.split()
    im = Image.merge("RGBA", (rch, gch, bch, ImageChops.multiply(a, hole)))
    # add gold ring in the hole rim
    d = ImageDraw.Draw(im)
    d.ellipse([cx - r * 0.38, cy - r * 0.38, cx + r * 0.38, cy + r * 0.38], outline=GOLD_DARK + (255,), width=3)
    return im


def main():
    print("parchment...")
    save(torn_parchment(L.W, L.H), "bg_parchment.png")
    print("gold digits...")
    gold_digit_sheet()
    print("hearts...")
    save(heart_icon("full"), "heart_full.png")
    save(heart_icon("half"), "heart_half.png")
    save(heart_icon("empty"), "heart_empty.png")
    print("rupee...")
    save(rupee_icon(), "rupee.png")
    print("swords...")
    save(crossed_swords(320, False), "swords_left.png")
    save(crossed_swords(320, True), "swords_right.png")
    print("magic...")
    save(magic_frame(), "magic_frame.png")
    save(magic_fill(), "magic_fill.png")
    print("special...")
    save(special_tray(), "special_tray.png")
    save(stock_pip(True), "stock_full.png")
    save(stock_pip(False), "stock_empty.png")
    print("clock...")
    save(clock_face(), "clock_face.png")
    save(clock_hand("hour"), "clock_hour.png")
    save(clock_hand("minute"), "clock_min.png")
    print("gear...")
    save(gear_icon(), "gear.png")
    print("done")


if __name__ == "__main__":
    main()
