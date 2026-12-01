#!/usr/bin/env python3
"""Cinzel (OFL) -> MFNT metrics + white/alpha atlas for the built-in settings page."""
import struct, pathlib
from PIL import Image, ImageFont, ImageDraw

FONT = pathlib.Path(__file__).resolve().parents[1] / "fonts" / "cinzel-700.ttf"
CAP = 35
LAST = 0x203A
EXTRA = [0xA2, 0xB7, 0xD7, 0xE9, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2039, 0x203A]

def main():
    out = pathlib.Path(__file__).resolve().parents[1] / "HyruleWarriorsDS" / "dualscreen" / "img"
    size = 40
    while True:
        f = ImageFont.truetype(str(FONT), size)
        b = f.getbbox("H")
        if b[3] - b[1] >= CAP:
            break
        size += 1
    f = ImageFont.truetype(str(FONT), size)
    asc, _desc = f.getmetrics()
    cap_top = f.getbbox("H")[1]
    baseline = asc
    line_height = baseline - cap_top
    cps = list(range(0x20, 0x7F)) + EXTRA
    W, x, y, rowh, pad = 1024, 1, 1, 0, 2
    glyphs = {}
    atlas = Image.new("L", (W, 512), 0)
    d = ImageDraw.Draw(atlas)
    for cp in cps:
        ch = chr(cp)
        adv = round(f.getlength(ch))
        bb = f.getbbox(ch)
        if bb[2] <= bb[0] or bb[3] <= bb[1]:
            glyphs[cp] = (0, 0, 0, 0, 0, 0, adv)
            continue
        gw, gh = bb[2] - bb[0] + 2, bb[3] - bb[1] + 2
        if x + gw + pad > W:
            x, y, rowh = 1, y + rowh + pad, 0
        d.text((x - bb[0] + 1, y - bb[1] + 1), ch, font=f, fill=255)
        bearing_x = bb[0] - 1
        bearing_y = baseline - (bb[1] - 1)
        glyphs[cp] = (x, y, gw, gh, bearing_x, bearing_y, adv)
        x += gw + pad
        rowh = max(rowh, gh)
    H = y + rowh + 2
    atlas = atlas.crop((0, 0, W, H))
    rgba = Image.new("RGBA", atlas.size, (255, 255, 255, 0))
    rgba.putalpha(atlas)
    count = 1 + (LAST - 0x20 + 1)
    first = 0x60
    hdr = bytearray(first)
    hdr[0:4] = b"MFNT"
    struct.pack_into("<I", hdr, 0x1C, line_height)
    struct.pack_into("<I", hdr, 0x20, count)
    struct.pack_into("<I", hdr, 0x28, first)
    recs = bytearray(14 * count)
    for i in range(1, count):
        cp = 0x1F + i
        g = glyphs.get(cp, (0, 0, 0, 0, 0, 0, 0))
        struct.pack_into("<HHHHhhh", recs, i * 14, *g)
    out.mkdir(parents=True, exist_ok=True)
    (out / "cinzel.mfnt").write_bytes(bytes(hdr) + bytes(recs))
    rgba.save(out / "cinzel_atlas.png")
    print("wrote", out / "cinzel.mfnt", "and atlas", rgba.size, "line_height", line_height)

if __name__ == "__main__":
    main()
