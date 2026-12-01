#!/usr/bin/env python3
"""Composite 1240x1080 screenshots of the companion HUD from original assets."""
from __future__ import annotations
import ctypes
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import layout as L

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "HyruleWarriorsDS" / "dualscreen" / "img"
BUILD = ROOT / "previews"
MOD = Path(__file__).resolve().parents[1] / "module"

def load(name):
    return Image.open(IMG / name).convert("RGBA")

def paste(dst, src, x, y, w=None, h=None):
    im = src
    if w and h and im.size != (w, h):
        im = im.resize((int(w), int(h)), Image.Resampling.LANCZOS)
    dst.alpha_composite(im, (int(x), int(y)))

def heart_row(canvas, halves):
    total = 10 * L.HEART_SIZE + 9 * L.HEART_GAP
    x0 = (L.W - total) // 2
    full, half, empty = load("heart_full.png"), load("heart_half.png"), load("heart_empty.png")
    for i in range(10):
        x = x0 + i * (L.HEART_SIZE + L.HEART_GAP)
        slot = halves - 2 * i
        if slot >= 2:
            sprite = full
        elif slot == 1:
            sprite = half
        else:
            sprite = empty
        paste(canvas, sprite, x, L.HEART_Y, L.HEART_SIZE, L.HEART_SIZE)

FONT = Path(__file__).resolve().parents[2] / "fonts" / "cinzel-700.ttf"

def diag_label(canvas, text):
    """Approximates Eden's label: cap height = text_scale * 5 px, centred, ink colour."""
    from PIL import ImageFont
    cap = L.DIAG_SCALE * 5
    size = 8
    while True:
        f = ImageFont.truetype(str(FONT), size)
        b = f.getbbox("H")
        if b[3] - b[1] >= cap:
            break
        size += 1
    d = ImageDraw.Draw(canvas)
    w = d.textlength(text, font=f)
    top = f.getbbox("H")[1]
    d.text((L.W / 2 - w / 2, L.DIAG_Y - top), text, font=f, fill=(0x40, 0x2C, 0x12, 0xE0))

def compose(state: dict) -> Image.Image:
    bg = load("bg_parchment.png")
    canvas = bg.convert("RGBA")
    in_match = state.get("in_match", 1)
    halves = state.get("hp_halves", 0)
    # hearts always (empty when waiting)
    heart_row(canvas, halves if in_match else 0)

    if in_match:
        # swords + KO digits
        sw = 200
        swords_l, swords_r = load("swords_left.png"), load("swords_right.png")
        # KO digits first to know width
        n = state["kos_n"]
        xs = state["kos_x"]
        ds = state["kos_d"]
        # swords sit just outside the first/last digit
        if n:
            paste(canvas, swords_l, xs[0] - sw + 10, L.KO_Y + 10, sw, sw)
            last = xs[n - 1] + L.KO_DIGIT_W
            paste(canvas, swords_r, last - 20, L.KO_Y + 10, sw, sw)
        for i in range(n):
            dig = load(f"d{ds[i]}.png")
            paste(canvas, dig, xs[i], L.KO_Y, L.KO_DIGIT_W, L.KO_DIGIT_H)
        kos = load("word_kos.png")
        kw, kh = kos.size
        # scale KOs label to ~90 px tall
        scale = 90 / kh
        paste(canvas, kos, (L.W - int(kw * scale)) // 2, L.KOS_LABEL_Y, int(kw * scale), int(kh * scale))

        # magic frame + fill
        frame = load("magic_frame.png")
        paste(canvas, frame, L.MAGIC_X, L.MAGIC_Y, L.MAGIC_W, L.MAGIC_H)
        mag, mag_max = state.get("magic", 0), max(1, state.get("magic_max", 1))
        frac = max(0.0, min(1.0, mag / mag_max))
        well = L.MAGIC_WELL
        fill_w = int(well[2] * frac)
        if fill_w > 4:
            fill = load("magic_fill.png").resize((fill_w, well[3]), Image.Resampling.LANCZOS)
            paste(canvas, fill, well[0], well[1])

        # special tray + 3 pips
        tray = load("special_tray.png")
        paste(canvas, tray, L.TRAY_X, L.TRAY_Y, L.TRAY_W, L.TRAY_H)
        stocks = state.get("special_stocks", 0)
        full_p, empty_p = load("stock_full.png"), load("stock_empty.png")
        gap = 24
        row_w = 3 * L.STOCK_SIZE + 2 * gap
        sx0 = L.TRAY_X + (L.TRAY_W - row_w) // 2
        sy = L.TRAY_Y + (L.TRAY_H - L.STOCK_SIZE) // 2 - 2
        for i in range(3):
            pip = full_p if i < stocks else empty_p
            paste(canvas, pip, sx0 + i * (L.STOCK_SIZE + gap), sy, L.STOCK_SIZE, L.STOCK_SIZE)

        # rupee
        paste(canvas, load("rupee.png"), L.RUPEE_ICON_X, L.RUPEE_ICON_Y, L.RUPEE_ICON, L.RUPEE_ICON)
        for i in range(state["rupee_n"]):
            paste(canvas, load(f"d{state['rupee_d'][i]}.png"),
                  state["rupee_x"][i], L.RUPEE_Y, L.RUPEE_DIGIT_W, int(L.RUPEE_DIGIT_W * 1.15))
        if state.get("rupee_comma"):
            comma = load("comma.png")
            ch = int(L.RUPEE_DIGIT_W * 0.55)
            cw = max(8, int(ch * comma.size[0] / comma.size[1]))
            paste(canvas, comma, state["rupee_comma_x"], L.RUPEE_Y + int(L.RUPEE_DIGIT_W * 0.7), cw, ch)

        if state.get("timer_ok"):
            face = load("clock_face.png")
            paste(canvas, face, L.CLOCK_X, L.CLOCK_Y, L.CLOCK_FACE, L.CLOCK_FACE)
            # hands, rotated about the face centre
            def rot_hand(name, deg, size):
                hand = load(name).resize((size, size), Image.Resampling.LANCZOS)
                return hand.rotate(-deg, resample=Image.Resampling.BICUBIC, center=(size/2, size/2))
            cx = L.CLOCK_X
            # both hands are size of the face
            hour = rot_hand("clock_hour.png", state.get("timer_hour_deg", 0), L.CLOCK_FACE)
            minute = rot_hand("clock_min.png", state.get("timer_min_deg", 0), L.CLOCK_FACE)
            paste(canvas, hour, L.CLOCK_X, L.CLOCK_Y)
            paste(canvas, minute, L.CLOCK_X, L.CLOCK_Y)
            # MM:SS
            tw = 36
            th = int(tw * 1.15)
            digits = [state["clock_h_d0"], state["clock_h_d1"], "colon",
                      state["clock_m_d0"], state["clock_m_d1"]]
            x = L.CLOCK_TIME_X
            for item in digits:
                if item == "colon":
                    col = load("colon.png")
                    cw = max(8, int(th * col.size[0] / col.size[1]))
                    paste(canvas, col, x, L.CLOCK_TIME_Y, cw, th)
                    x += cw + 2
                else:
                    paste(canvas, load(f"d{item}.png"), x, L.CLOCK_TIME_Y, tw, th)
                    x += tw - 4
    else:
        banner = state.get("banner", "waiting")
        wim = load(f"{banner}.png")
        scale = min(1.0, L.BANNER_W / wim.size[0])
        ww, hh = int(wim.size[0] * scale), int(wim.size[1] * scale)
        paste(canvas, wim, (L.W - ww) // 2, L.BANNER_Y, ww, hh)
        if state.get("diag"):
            diag_label(canvas, state["diag"])

    return canvas.convert("RGB")

# Bind to the C match module for honest layouts
def run_match(**kwargs):
    # Compile isn't needed — call a tiny helper by reimplementing via subprocess? 
    # We'll use ctypes after compiling a shared object with hosted libc.
    so = Path("/tmp/libmatch.so")
    src = MOD / "match.c"
    if (not so.exists()) or so.stat().st_mtime < src.stat().st_mtime:
        import subprocess
        subprocess.check_call([
            "cc", "-std=c11", "-O0", "-fPIC", "-shared",
            "-o", str(so), str(src),
        ])
    lib = ctypes.CDLL(str(so))

    class MS(ctypes.Structure):
        _fields_ = [
            ("in_match", ctypes.c_int), ("miss_ticks", ctypes.c_int),
            ("hp", ctypes.c_float), ("hp_max", ctypes.c_float),
            ("have_hp", ctypes.c_int), ("hp_halves", ctypes.c_int),
            ("magic", ctypes.c_int), ("magic_max", ctypes.c_int), ("have_magic", ctypes.c_int),
            ("special_stocks", ctypes.c_int), ("special_max", ctypes.c_int),
            ("special_full", ctypes.c_int), ("special_was_full", ctypes.c_int),
            ("chime", ctypes.c_int), ("chime_ticks", ctypes.c_int),
            ("kos", ctypes.c_int), ("have_kos", ctypes.c_int), ("prev_kos", ctypes.c_int),
            ("rupees", ctypes.c_int), ("have_rupees", ctypes.c_int),
            ("timer_ok", ctypes.c_int), ("timer_unit", ctypes.c_int), ("timer_sec", ctypes.c_int),
            ("timer_hour_deg", ctypes.c_int), ("timer_min_deg", ctypes.c_int),
            ("have_timer", ctypes.c_int), ("prev_timer_raw", ctypes.c_uint),
            ("timer_acc_n", ctypes.c_int), ("timer_acc_delta", ctypes.c_uint),
            ("kos_n", ctypes.c_int),
            ("kos_d", ctypes.c_int * 5), ("kos_show", ctypes.c_int * 5), ("kos_x", ctypes.c_int * 5),
            ("rupee_n", ctypes.c_int),
            ("rupee_d", ctypes.c_int * 8), ("rupee_show", ctypes.c_int * 8), ("rupee_x", ctypes.c_int * 8),
            ("rupee_comma", ctypes.c_int), ("rupee_comma_x", ctypes.c_int),
            ("clock_h_d0", ctypes.c_int), ("clock_h_d1", ctypes.c_int),
            ("clock_m_d0", ctypes.c_int), ("clock_m_d1", ctypes.c_int),
            ("sword_l_x", ctypes.c_int), ("sword_r_x", ctypes.c_int),
        ]

    lib.match_init.argtypes = [ctypes.POINTER(MS)]
    lib.match_sample.argtypes = [
        ctypes.POINTER(MS),
        ctypes.c_int, ctypes.c_float, ctypes.c_int, ctypes.c_float, ctypes.c_int, ctypes.c_float,
        ctypes.c_int, ctypes.c_uint, ctypes.c_int, ctypes.c_uint,
        ctypes.c_int, ctypes.c_uint, ctypes.c_int, ctypes.c_uint, ctypes.c_int, ctypes.c_uint,
        ctypes.c_int, ctypes.c_uint, ctypes.c_int, ctypes.c_uint,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ]
    s = MS()
    lib.match_init(ctypes.byref(s))
    # helper to feed
    def feed(ha,a,hb,b,hc,c, mok,mag, sok,sp, ka,kos_a,kb,kos_b,kc,kos_c, rok,ru, tok,tm, chime=1):
        lib.match_sample(ctypes.byref(s),
            ha,a,hb,b,hc,c, mok,mag, sok,sp,
            ka,kos_a,kb,kos_b,kc,kos_c, rok,ru, tok,tm,
            chime, L.KO_DIGIT_W, L.KO_DIGIT_GAP, L.KO_CENTER_X,
            L.RUPEE_DIGIT_W, L.RUPEE_DIGIT_GAP, L.RUPEE_LEFT_X)
    warmup = kwargs.pop("warmup", None)
    if warmup:
        warmup(feed, s)
    else:
        feed(**kwargs) if False else None
        feed(*kwargs["args"])
    # pack
    return {
        "in_match": s.in_match,
        "hp_halves": s.hp_halves,
        "magic": s.magic, "magic_max": s.magic_max,
        "special_stocks": s.special_stocks, "special_full": s.special_full,
        "kos": s.kos, "kos_n": s.kos_n,
        "kos_d": list(s.kos_d), "kos_x": list(s.kos_x),
        "rupees": s.rupees, "rupee_n": s.rupee_n,
        "rupee_d": list(s.rupee_d), "rupee_x": list(s.rupee_x),
        "rupee_comma": s.rupee_comma, "rupee_comma_x": s.rupee_comma_x,
        "timer_ok": s.timer_ok, "timer_sec": s.timer_sec,
        "timer_hour_deg": s.timer_hour_deg, "timer_min_deg": s.timer_min_deg,
        "clock_h_d0": s.clock_h_d0, "clock_h_d1": s.clock_h_d1,
        "clock_m_d0": s.clock_m_d0, "clock_m_d1": s.clock_m_d1,
        "chime": s.chime,
    }

def main():
    BUILD.mkdir(parents=True, exist_ok=True)

    def in_match_feed(hp, magic=0x0101, special=0x0203, kos=724, rupees=1860, seconds=22*60+14):
        def warmup(feed, s):
            # Confirm the timer as a seconds clock, ending at `seconds`.
            t = max(0, seconds - 2)
            for i in range(130):
                if i and (i % 60) == 0:
                    t += 1
                feed(1, hp, 1, 4800.0, 1, hp, 1, magic, 1, special,
                     0, 0, 0, 0, 1, kos, 1, rupees, 1, t, 1)
            # snap to exact display time
            feed(1, hp, 1, 4800.0, 1, hp, 1, magic, 1, special,
                 0, 0, 0, 0, 1, kos, 1, rupees, 1, seconds, 1)
        return warmup

    shots = [
        ("01_full_hp.png", in_match_feed(4800.0, 0x0101, 0x0203, 724, 1860, 22*60+14)),
        ("02_low_hp.png",  in_match_feed(960.0,  0x0000, 0x0103, 724, 1860, 22*60+14)),
        ("03_special_full.png", in_match_feed(4080.0, 0x0101, 0x0303, 724, 1860, 22*60+14)),
    ]
    for name, warmup in shots:
        st = run_match(warmup=warmup, args=None)
        print(name, {k: st[k] for k in ("in_match","hp_halves","special_stocks","special_full","kos","timer_ok","timer_sec","rupees")})
        im = compose(st)
        path = BUILD / name
        im.save(path, "PNG", optimize=True)
        print("  wrote", path, im.size, path.stat().st_size)

    # waiting: no live data
    def waiting(feed, s):
        for _ in range(3):
            feed(0,0,0,0,0,0, 0,0,0,0, 0,0,0,0,0,0, 0,0, 0,0, 1)
    st = run_match(warmup=waiting, args=None)
    print("04_waiting.png", st["in_match"])
    # Status line text is the module's own output for a 1.0.1 game sitting in menus
    # (module_test prints the same string).
    st["diag"] = "GAME 1.0.1  HP no  MAG no  SP no  KO no  RUP no  CLK no"
    for name, extra in (
        ("04_waiting.png", {}),
        ("05_update_needed.png", {"banner": "update",
            "diag": "GAME 1.0.0 (0C869F41B8B9175E)  NEEDS UPDATE 1.0.1"}),
        ("06_offline.png", {"banner": "offline",
            "diag": "dual-screen module does not support this game build"}),
    ):
        im = compose(dict(st, **extra))
        path = BUILD / name
        im.save(path, "PNG", optimize=True)
        print("  wrote", path, im.size)

if __name__ == "__main__":
    main()
