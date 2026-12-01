#!/usr/bin/env python3
"""Emit the Eden Duo manifest and the 1.0.1 points file from layout.py."""
from __future__ import annotations
import json
from pathlib import Path
import layout as L
from PIL import Image

DS = Path(__file__).resolve().parents[1] / "HyruleWarriorsDS" / "dualscreen"
BID = "815A2C19D1767896"
TID = "0100AE00096EA000"

IMG = DS / "img"
DIGIT_SRCS = [f"file:img/d{i}.png" for i in range(10)]


def img(src, rect, **kw):
    w = {"type": "image", "rect": list(rect), "src": src}
    w.update(kw)
    return w

def widgets():
    w = []
    w.append(img("file:img/bg_parchment.png", [0, 0, L.W, L.H]))
    # Hearts: empty always; full/half gated
    total = 10 * L.HEART_SIZE + 9 * L.HEART_GAP
    x0 = (L.W - total) // 2
    for i in range(10):
        x = x0 + i * (L.HEART_SIZE + L.HEART_GAP)
        r = [x, L.HEART_Y, L.HEART_SIZE, L.HEART_SIZE]
        w.append(img("file:img/heart_empty.png", r, id=f"heart_empty_{i+1}"))
        w.append(img("file:img/heart_full.png", r, need_bind=f"heart_full_{i+1}", id=f"heart_full_{i+1}"))
        w.append(img("file:img/heart_half.png", r, need_bind=f"heart_half_{i+1}", id=f"heart_half_{i+1}"))

    # Swords
    sw = 200
    w.append(img("file:img/swords_left.png", [0, L.KO_Y + 10, sw, sw],
                 x_bind="sword_l_x", x_scale=1, need_bind="in_match", id="swords_l"))
    w.append(img("file:img/swords_right.png", [0, L.KO_Y + 10, sw, sw],
                 x_bind="sword_r_x", x_scale=1, need_bind="in_match", id="swords_r"))
    # Module doesn't publish sword positions. Compute from first/last digit in the preview;
    # for the live HUD, place swords at fixed positions that frame a typical 3-digit KO,
    # OR publish sword_l_x / sword_r_x from the module.
    # We'll add those publishes... for now use fixed places that look good for 3 digits
    # and also work for 1-5 via module-published offsets.
    # Simpler: fixed positions matching the concept (3-digit). Good enough + module can
    # publish sword xs. I'll have the module publish sword_l_x and sword_r_x.

    for i in range(5):
        w.append(img("file:img/d0.png", [0, L.KO_Y, L.KO_DIGIT_W, L.KO_DIGIT_H],
                     bind=f"kos_d{i}", src_names=DIGIT_SRCS,
                     x_bind=f"kos_x{i}", x_scale=1, need_bind=f"kos_s{i}", id=f"kos_d{i}"))
    kos = "file:img/word_kos.png"
    # word_kos is 286x120; draw at ~90px tall, centered
    kw, kh = 286, 120
    scale = 90 / kh
    ww, hh = int(kw * scale), int(kh * scale)
    w.append(img(kos, [(L.W - ww) // 2, L.KOS_LABEL_Y, ww, hh], need_bind="in_match", id="kos_label"))

    w.append(img("file:img/magic_frame.png", [L.MAGIC_X, L.MAGIC_Y, L.MAGIC_W, L.MAGIC_H],
                 need_bind="in_match", id="magic_frame"))
    well = L.MAGIC_WELL
    w.append({
        "type": "bar",
        "rect": [well[0], well[1], well[2], well[3]],
        "bind": "magic",
        "max_bind": "magic_max",
        "image": "file:img/magic_fill.png",
        "fill": "stretch",
        "frame": 0,
        "color": "#FF3AD25A",
        "bg": "#00000000",
        "need_bind": "in_match",
        "id": "magic_bar",
    })

    w.append(img("file:img/special_tray.png", [L.TRAY_X, L.TRAY_Y, L.TRAY_W, L.TRAY_H],
                 need_bind="in_match", id="special_tray"))
    gap = 24
    row_w = 3 * L.STOCK_SIZE + 2 * gap
    sx0 = L.TRAY_X + (L.TRAY_W - row_w) // 2
    sy = L.TRAY_Y + (L.TRAY_H - L.STOCK_SIZE) // 2 - 2
    for i in range(3):
        r = [sx0 + i * (L.STOCK_SIZE + gap), sy, L.STOCK_SIZE, L.STOCK_SIZE]
        w.append(img("file:img/stock_empty.png", r, need_bind="in_match", id=f"stock_empty_{i+1}"))
        w.append(img("file:img/stock_full.png", r, need_bind=f"special_ge_{i+1}", id=f"stock_full_{i+1}"))
        # subtle pulse on the tray when the chime fires
    w.append({
        "type": "rect",
        "rect": [L.TRAY_X, L.TRAY_Y, L.TRAY_W, L.TRAY_H],
        "color": "#FFE8C44A",
        "bg": "#00000000",
        "frame": 6,
        "pulse": True,
        "need_bind": "chime",
        "id": "chime_flash",
    })

    w.append(img("file:img/rupee.png", [L.RUPEE_ICON_X, L.RUPEE_ICON_Y, L.RUPEE_ICON, L.RUPEE_ICON],
                 need_bind="in_match", id="rupee_icon"))
    rh = int(L.RUPEE_DIGIT_W * 1.15)
    for i in range(8):
        w.append(img("file:img/d0.png", [0, L.RUPEE_Y, L.RUPEE_DIGIT_W, rh],
                     bind=f"rup_d{i}", src_names=DIGIT_SRCS,
                     x_bind=f"rup_x{i}", x_scale=1, need_bind=f"rup_s{i}", id=f"rup_d{i}"))
    ch = int(L.RUPEE_DIGIT_W * 0.55)
    cw = 16
    w.append(img("file:img/comma.png", [0, L.RUPEE_Y + int(L.RUPEE_DIGIT_W * 0.7), cw, ch],
                 x_bind="rupee_comma_x", x_scale=1, need_bind="rupee_comma", id="rupee_comma"))

    w.append(img("file:img/clock_face.png", [L.CLOCK_X, L.CLOCK_Y, L.CLOCK_FACE, L.CLOCK_FACE],
                 need_bind="timer_ok", id="clock_face"))
    w.append(img("file:img/clock_hour.png", [L.CLOCK_X, L.CLOCK_Y, L.CLOCK_FACE, L.CLOCK_FACE],
                 rotate_bind="timer_hour_deg", pivot=[L.CLOCK_FACE / 2, L.CLOCK_FACE / 2],
                 need_bind="timer_ok", id="clock_hour"))
    w.append(img("file:img/clock_min.png", [L.CLOCK_X, L.CLOCK_Y, L.CLOCK_FACE, L.CLOCK_FACE],
                 rotate_bind="timer_min_deg", pivot=[L.CLOCK_FACE / 2, L.CLOCK_FACE / 2],
                 need_bind="timer_ok", id="clock_min"))
    tw, th = 36, int(36 * 1.15)
    # timer digits: fixed cluster after the face (not module-positioned; four values)
    tx = L.CLOCK_TIME_X
    w.append(img("file:img/d0.png", [tx, L.CLOCK_TIME_Y, tw, th],
                 bind="clock_h_d0", src_names=DIGIT_SRCS, need_bind="timer_ok", id="t_h0"))
    w.append(img("file:img/d0.png", [tx + tw - 4, L.CLOCK_TIME_Y, tw, th],
                 bind="clock_h_d1", src_names=DIGIT_SRCS, need_bind="timer_ok", id="t_h1"))
    w.append(img("file:img/colon.png", [tx + 2 * (tw - 4), L.CLOCK_TIME_Y, 16, th],
                 need_bind="timer_ok", id="t_colon"))
    w.append(img("file:img/d0.png", [tx + 2 * (tw - 4) + 18, L.CLOCK_TIME_Y, tw, th],
                 bind="clock_m_d0", src_names=DIGIT_SRCS, need_bind="timer_ok", id="t_m0"))
    w.append(img("file:img/d0.png", [tx + 3 * (tw - 4) + 18, L.CLOCK_TIME_Y, tw, th],
                 bind="clock_m_d1", src_names=DIGIT_SRCS, need_bind="timer_ok", id="t_m1"))

    # Status banners: exactly one shows when the battle HUD is not live.
    for name, gate in (("waiting", "show_waiting"), ("update", "show_update"), ("offline", "!module_ready")):
        src = Image.open(IMG / f"{name}.png")
        scale = min(1.0, L.BANNER_W / src.size[0])
        ww, hh = int(src.size[0] * scale), int(src.size[1] * scale)
        w.append(img(f"file:img/{name}.png", [(L.W - ww) // 2, L.BANNER_Y, ww, hh],
                     need_bind=gate, id=name))
    # Small status line under the banner (never during a battle): which reads work, or why
    # the native module did not start. Read-only diagnostics; nothing to tap.
    diag = {"type": "label", "rect": [L.W // 2, L.DIAG_Y, 0, 0], "text_scale": L.DIAG_SCALE,
            "color": "#E0402C12", "align": "center"}
    w.append(dict(diag, bind_text="hw_diag", need_bind="show_diag", id="diag"))
    w.append(dict(diag, bind_text="module_error_message", need_bind="!module_ready", id="diag_host"))
    return w


def derived():
    d = []
    for i in range(1, 11):
        d.append({"name": f"heart_full_{i}", "expr": f"in_match && hp_halves >= {2*i}"})
        d.append({"name": f"heart_half_{i}", "expr": f"in_match && hp_halves == {2*i - 1}"})
    for i in range(1, 4):
        d.append({"name": f"special_ge_{i}", "expr": f"in_match && special_stocks >= {i}"})
    # module_ready is published by Eden every tick; hw_status / in_match by the module.
    d.append({"name": "show_waiting", "expr": "module_ready == 1 && hw_status != 2 && in_match == 0"})
    d.append({"name": "show_update", "expr": "module_ready == 1 && hw_status == 2"})
    d.append({"name": "show_diag", "expr": "module_ready == 1 && in_match == 0"})
    return d


def manifest():
    return {
        "format": 1,
        "name": "Hyrule Warriors Companion",
        "title_id": TID,
        "min_runtime": 18,
        "requires_module": True,
        "font": "file:img/cinzel.mfnt",
        "font_atlas": "file:img/cinzel_atlas.png",
        "canvas_w": L.W,
        "canvas_h": L.H,
        "background": "#FF1C120A",
        "_about": "Second-screen companion for Hyrule Warriors: Definitive Edition 1.0.1 (BID 815A2C19D1767896) on Eden Duo / AYN Thor. Read-only. Base game 1.0.0 (BID 0C869F41B8B9175E) loads only to say the update is needed. Shows a visual HP fraction (10 gold-rimmed hearts, half-heart steps), KOs, magic, three special stocks, rupees, and a match timer only after the clock unit is confirmed. Original art. No graphs, no settings.",
        "nav": {"toggle": "LS+RS"},
        "haptics": {"enabled": True, "respect_system": True, "tap": "click", "swipe": "light", "hold": "heavy", "refused": "off"},
        "derived": derived(),
        "pages": [
            {"id": "battle", "title": "Battle", "widgets": widgets()}
        ],
    }


def points():
    hp_ptr = ["main+0xC337F0", "0x10", "0x0", "0x0"]
    mag_ptr = ["main+0xC34DD8", "0x8", "0x0"]
    return {
        "_about": "Hyrule Warriors DE 1.0.1 (BID 815A2C19D1767896). Read-only pointer chains from public cheats. Atmosphere 580F1000 hops include a trailing 0x0 so Eden's walker actually dereferences the last hop (see Cuphead TABLES.md). Every chain that starts with 580F0000 (Read64 of main+X) carries at least one more token, because Eden only dereferences between tokens: a lone main+X token is read in place. v1.0.0 shipped KOs and rupees without that hop. The companion never writes these addresses.",
        "_memory_map": {
            "hp_a": {"source": "points", "addr": "[main+0xC337F0]+0x10+0x0 +0x44", "type": "f32",
                     "confidence": "verified-source: [inf link hp] writes 4800.0f at +0x44/+0x48/+0x4C; which float is current vs max needs a live read"},
            "hp_b": {"source": "points", "addr": "same +0x48", "type": "f32", "confidence": "verified-source: same cheat"},
            "hp_c": {"source": "points", "addr": "same +0x4C", "type": "f32", "confidence": "verified-source: same cheat"},
            "magic": {"source": "points", "addr": "[main+0xC34DD8]+0x8 +0x5C", "type": "u16",
                      "confidence": "verified-source: [03# Inf Magic and Special] writes 0x0101; packing (current/max bytes) needs a live check"},
            "special": {"source": "points", "addr": "[main+0xC34DD8]+0x8 +0x4C", "type": "u16",
                        "confidence": "verified-source: same cheat writes 0x0303; treated as current/max u8 pair for 3 stocks"},
            "kos_a": {"source": "points", "addr": "[main+0xC44CF0]-0x50A2C", "type": "u32",
                      "confidence": "verified-source: EdiZon [10,000 KOs]: 580F0000 then 780F1000, and Atmosphere code type 7 with C=1 is a subtraction"},
            "kos_b": {"source": "points", "addr": "[main+0xCA37F0]-0x331C0C", "type": "u32",
                      "confidence": "verified-source: EdiZon second KO copy (780E1000 = subtract)"},
            "kos_c": {"source": "points", "addr": "[main+0xC34DD8]+0xC4", "type": "u32",
                      "confidence": "verified-source: [06# ko 9999] on the session object; preferred in-match candidate"},
            "rupees": {"source": "points", "addr": "[main+0xC337F0]+0xADC74", "type": "u32",
                       "confidence": "verified-source: EdiZon [Infinite Rupees] running wallet"},
            "timer": {"source": "points", "addr": "main+0xC33798", "type": "u32",
                      "confidence": "likely: [04# Time is zero] writes 0 here every cheat tick; unit unconfirmed. Hidden until the module sees a seconds or 60 fps clock."},
        },
        "points": {
            "hp_a": {"type": "f32", "ptr": hp_ptr, "offset": "0x44", "_confidence": "known"},
            "hp_b": {"type": "f32", "ptr": hp_ptr, "offset": "0x48", "_confidence": "known"},
            "hp_c": {"type": "f32", "ptr": hp_ptr, "offset": "0x4C", "_confidence": "known"},
            "magic": {"type": "u16", "ptr": mag_ptr, "offset": "0x5C", "_confidence": "known"},
            "special": {"type": "u16", "ptr": mag_ptr, "offset": "0x4C", "_confidence": "known"},
            "kos_a": {"type": "u32", "ptr": ["main+0xC44CF0", "0x0"], "offset": "-0x50A2C", "_confidence": "known"},
            "kos_b": {"type": "u32", "ptr": ["main+0xCA37F0", "0x0"], "offset": "-0x331C0C", "_confidence": "known"},
            "kos_c": {"type": "u32", "ptr": ["main+0xC34DD8", "0x0"], "offset": "0xC4", "_confidence": "known"},
            "rupees": {"type": "u32", "ptr": ["main+0xC337F0", "0x0"], "offset": "0xADC74", "_confidence": "known"},
            "timer": {"type": "u32", "addr": "main+0xC33798", "_confidence": "likely"},
        },
    }


def main():
    DS.mkdir(parents=True, exist_ok=True)
    man = manifest()
    (DS / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (DS / f"{BID}.json").write_text(json.dumps(points(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", DS / "manifest.json", "widgets", len(man["pages"][0]["widgets"]))
    print("wrote", DS / f"{BID}.json")


if __name__ == "__main__":
    main()
