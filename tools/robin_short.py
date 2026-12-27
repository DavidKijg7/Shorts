#!/usr/bin/env python3
"""Render the 2026-12-19 Rotkehlchen Short ("Pip") in the channel's illustrated style.

Usage:  python3 tools/robin_short.py OUT.mp4 [--preview]
Needs:  Pillow, numpy, ffmpeg, pico2wave (apt: libttspico-utils) for the German narration.
"""
import math, os, random, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FADE = 0.35
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_M = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
FONT_SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

SCENES = [
    ("garden_night", "Bevor du heute dein Vogelhaus auffüllst, schau einmal darunter."),
    ("garden_found", "Genau dort wäre Pip fast erfroren. Zwei Stunden lang sah ihn niemand."),
    ("closeup", "Bei minus acht Grad hatte er keine Kraft mehr zum Fliegen."),
    ("girl", "Ein Mädchen wollte Körner streuen und hörte ein leises Piepen."),
    ("box", "In einer Schachtel mit Handtuch wurde Pip langsam wieder warm."),
    ("station", "In der Vogelstation bekam er Ruhe, Wärme und Futter."),
    ("flap", "Nach ein paar Tagen flatterte er schon wieder kräftig."),
    ("garden_morning", "Heute sitzt Pip wieder auf dem Vogelhaus und singt. Schau heute einmal darunter."),
    ("endcard", "Folge für mehr Rettungsgeschichten."),
]

# ---------------------------------------------------------------- helpers
def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

def vgrad(w, h, top, bottom):
    t, b = np.array(hexc(top)[:3], float), np.array(hexc(bottom)[:3], float)
    k = np.linspace(0, 1, h)[:, None]
    col = (t * (1 - k) + b * k).astype(np.uint8)
    arr = np.repeat(col[:, None, :], w, axis=1)
    return Image.fromarray(arr, "RGB").convert("RGBA")

def sprite(w, h, fn, ss=4):
    """Draw at ss x resolution with fn(draw, s) and downsample (antialiasing)."""
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), ss)
    return im.resize((w, h), Image.LANCZOS)

def E(d, s, box, fill):  # ellipse in 1x units
    d.ellipse([v * s for v in box], fill=fill)

def P(d, s, pts, fill):
    d.polygon([(x * s, y * s) for x, y in pts], fill=fill)

def R(d, s, box, fill, r=0):
    d.rounded_rectangle([v * s for v in box], radius=r * s, fill=fill)

def L(d, s, pts, fill, w):
    d.line([(x * s, y * s) for x, y in pts], fill=fill, width=int(w * s), joint="curve")

def paste(base, spr, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        spr = spr.resize((max(1, int(spr.width * scale)), max(1, int(spr.height * scale))), Image.LANCZOS)
    if alpha < 1.0:
        a = spr.getchannel("A").point(lambda v: int(v * alpha))
        spr = spr.copy(); spr.putalpha(a)
    base.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- characters
BROWN, DARK, ORANGE, CREAM = "#8A6A48", "#6B4F35", "#E5652C", "#F4E7D2"

def robin(mode="normal"):
    """mode: normal | puffed | sleepy | sleep | sing | flap.  400x400 sprite facing left."""
    def fn(d, s):
        puff = 1.12 if mode in ("puffed", "sleepy") else 1.0
        cx, cy = 200, 245
        rx, ry = 112 * puff, 112 * puff
        if mode == "flap":  # wings spread up behind the body
            P(d, s, [(215, 230), (360, 95), (385, 150), (330, 250)], hexc(DARK))
            P(d, s, [(185, 230), (60, 110), (40, 165), (110, 255)], hexc(DARK))
        P(d, s, [(270, 290), (365, 330), (350, 360), (265, 335)], hexc(DARK))  # tail
        for lx in (178, 222):  # legs
            L(d, s, [(lx, cy + ry - 15), (lx, cy + ry + 25)], hexc("#A96A3F"), 6)
            L(d, s, [(lx - 14, cy + ry + 27), (lx + 12, cy + ry + 27)], hexc("#A96A3F"), 6)
        E(d, s, (cx - rx, cy - ry, cx + rx, cy + ry), hexc(BROWN))
        E(d, s, (cx - rx + 6, cy - ry * 0.55, cx + rx * 0.45, cy + ry * 0.95), hexc(ORANGE))
        E(d, s, (cx - rx * 0.5, cy + ry * 0.25, cx + rx * 0.55, cy + ry * 0.98), hexc(CREAM))
        if mode != "flap":
            E(d, s, (cx + 5, cy - 10, cx + rx + 8, cy + ry * 0.75), hexc(DARK))  # folded wing
            for i in range(3):
                L(d, s, [(cx + 40 + i * 18, cy + 40), (cx + 52 + i * 18, cy + 70)], hexc("#5A412B"), 4)
        ex, ey = cx - 52, cy - 62
        if mode in ("sleepy", "sleep"):
            d.arc([(ex - 16) * s, (ey - 14) * s, (ex + 16) * s, (ey + 12) * s],
                  20, 160, fill=hexc("#2A1E14"), width=5 * s)
        else:
            E(d, s, (ex - 16, ey - 16, ex + 16, ey + 16), hexc("#1E1610"))
            E(d, s, (ex - 9, ey - 11, ex - 1, ey - 3), hexc("#FFFFFF"))
        bx, by = cx - rx + 14, cy - 50
        if mode == "sing":
            P(d, s, [(bx + 6, by - 4), (bx - 40, by - 22), (bx + 8, by + 6)], hexc("#3E2F22"))
            P(d, s, [(bx + 6, by + 8), (bx - 34, by + 22), (bx + 8, by + 18)], hexc("#3E2F22"))
        else:
            P(d, s, [(bx + 8, by - 6), (bx - 36, by + 6), (bx + 8, by + 16)], hexc("#3E2F22"))
        if mode in ("puffed", "sleepy"):  # snow on its head and back
            for (x, y, r) in ((cx - 10, cy - ry + 8, 14), (cx + 35, cy - ry + 18, 11), (cx + 70, cy - 60, 9)):
                E(d, s, (x - r, y - r, x + r, y + r), hexc("#F7F9FC"))
    return sprite(400, 420, fn)

def heart(size=100, color="#F27A93"):
    def fn(d, s):
        c = hexc(color)
        E(d, s, (0, 0, 55, 55), c); E(d, s, (45, 0, 100, 55), c)
        P(d, s, [(3, 36), (97, 36), (50, 92)], c)
    return sprite(100, 100, fn).resize((size, size), Image.LANCZOS)

def paw(size=90, color="#FBD2B4"):
    def fn(d, s):
        c = hexc(color)
        E(d, s, (22, 42, 78, 92), c)
        for (x, y) in ((14, 32), (34, 14), (60, 14), (82, 32)):
            E(d, s, (x - 11, y - 12, x + 11, y + 12), c)
    return sprite(100, 100, fn).resize((size, size), Image.LANCZOS)

def girl():
    """Matches the channel's helper figure: red beanie, red scarf, green coat, arm out."""
    def fn(d, s):
        R(d, s, (95, 245, 285, 500), hexc("#3F7A55"), 60)          # coat
        L(d, s, [(115, 330), (20, 420)], hexc("#3F7A55"), 46)         # arm
        E(d, s, (0, 400, 44, 444), hexc("#F2C3A0"))                   # hand
        E(d, s, (95, 80, 285, 270), hexc("#5B3A26"))                  # hair
        E(d, s, (115, 105, 265, 255), hexc("#F2C3A0"))                # face
        E(d, s, (95, 60, 285, 210), hexc("#C8323A"))                  # beanie
        R(d, s, (100, 150, 280, 182), hexc("#A82630"), 14)
        R(d, s, (178, 30, 202, 60), hexc("#C8323A"), 12)
        E(d, s, (150, 192, 162, 204), hexc("#2A1E14")); E(d, s, (215, 192, 227, 204), hexc("#2A1E14"))
        d.arc([170 * s, 205 * s, 210 * s, 232 * s], 20, 160, fill=hexc("#8A4A3A"), width=4 * s)
        R(d, s, (110, 238, 275, 276), hexc("#C8323A"), 18)            # scarf
        R(d, s, (230, 260, 262, 340), hexc("#C8323A"), 12)
    return sprite(300, 520, fn)

def bowl():
    def fn(d, s):
        E(d, s, (0, 20, 120, 60), hexc("#E6D3A8"))
        for i in range(14):
            x = 15 + (i * 37) % 90; y = 22 + (i * 13) % 18
            E(d, s, (x, y, x + 9, y + 7), hexc("#9C6B3C"))
        P(d, s, [(0, 40), (120, 40), (100, 80), (20, 80)], hexc("#4F7FB8"))
    return sprite(120, 85, fn)

def feeder(snow=True):
    def fn(d, s):
        R(d, s, (140, 250, 170, 660), hexc("#6B4A33"))                       # pole
        R(d, s, (40, 210, 270, 250), hexc("#8C5A38"), 6)                     # tray
        R(d, s, (65, 110, 245, 215), hexc("#B5784C"), 4)                     # house
        E(d, s, (125, 140, 185, 200), hexc("#3B2A1E"))                       # opening
        P(d, s, [(30, 125), (155, 20), (280, 125)], hexc("#7A3B2E"))         # roof
        if snow:
            P(d, s, [(48, 112), (155, 25), (262, 112), (250, 104), (155, 40), (60, 104)], hexc("#F7F9FC"))
            R(d, s, (40, 200, 270, 216), hexc("#F7F9FC"), 8)
        for i in range(9):
            x = 60 + i * 22; E(d, s, (x, 236, x + 10, 244), hexc("#C99A5B"))
    return sprite(310, 670, fn)

# ---------------------------------------------------------------- backgrounds (drawn once per scene)
def bare_trees(img, color="#2C2C3E"):
    def fn(d, s):
        for x in (70, 360):
            R(d, s, (x, 500, x + 38, 1390), hexc(color))
            for k in range(4):
                y = 600 + k * 190
                L(d, s, [(x + 19, y + 40), (x - 90, y - 20)], hexc(color), 12)
                L(d, s, [(x + 19, y + 80), (x + 140, y + 10)], hexc(color), 12)
    img.alpha_composite(sprite(W, H, fn, ss=2))

def garden(night=True, feeder_top=760):
    if night:
        img = vgrad(W, H, "#1B1F3A", "#34406A"); bare_trees(img)
        ground = "#DDE4EF"
    else:
        img = vgrad(W, H, "#9FD3F2", "#E8F3FA")
        sun = sprite(260, 260, lambda d, s: E(d, s, (0, 0, 260, 260), hexc("#FFE6A0")))
        img.alpha_composite(sun, (60, 980)); bare_trees(img, "#6E5A4A")
        ground = "#F1F5FA"
    g = Image.new("RGBA", (W, H)); ImageDraw.Draw(g).rectangle([0, 1390, W, H], fill=hexc(ground))
    img.alpha_composite(g)
    paste(img, feeder(), 760, feeder_top + 335)
    return img

def house_wall():
    img = vgrad(W, H, "#1B1F3A", "#34406A")
    def fn(d, s):
        R(d, s, (0, 300, W, 1390), hexc("#8E5440"))
        for y in range(330, 1390, 46):
            L(d, s, [(0, y), (W, y)], hexc("#7A4636"), 3)
        R(d, s, (560, 660, 1000, 1180), hexc("#F2F2F2"))
        R(d, s, (578, 678, 982, 1162), hexc("#FFE39A"))
        R(d, s, (772, 678, 788, 1162), hexc("#F2F2F2")); R(d, s, (578, 912, 982, 928), hexc("#F2F2F2"))
        # thermometer on the window frame
        R(d, s, (450, 700, 520, 1100), hexc("#FFFFFF"), 30)
        R(d, s, (476, 740, 494, 1040), hexc("#D9DEE6"), 9)
        R(d, s, (476, 960, 494, 1040), hexc("#3E7BD6"), 9)
        E(d, s, (462, 1020, 508, 1066), hexc("#3E7BD6"))
        R(d, s, (0, 1390, W, H), hexc("#DDE4EF"))
    img.alpha_composite(sprite(W, H, fn, ss=2))
    f = ImageFont.truetype(FONT_B, 54)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([395, 1125, 580, 1205], 20, fill=hexc("#FFFFFF"))
    d.text((487, 1165), "−8 °C", font=f, fill=hexc("#2D5FB0"), anchor="mm")
    return img

def warm_bg():
    img = vgrad(W, H, "#F7C9A0", "#F6B98C")
    def fn(d, s):
        E(d, s, (240, 640, 840, 1240), hexc("#FCE3BE"))
        R(d, s, (0, 1290, W, H), hexc("#A86A4E"))
        R(d, s, (310, 1080, 770, 1420), hexc("#C59A6C"), 6)      # box
    img.alpha_composite(sprite(W, H, fn, ss=2))
    return img

def box_front():
    def fn(d, s):
        R(d, s, (0, 120, 460, 340), hexc("#B98B5E"), 6)
        R(d, s, (40, 40, 420, 160), hexc("#F2CF4B"), 50)        # towel roll
        for y in (75, 100, 125):
            L(d, s, [(70, y), (390, y)], hexc("#E0B53A"), 5)
    return sprite(460, 340, fn)

def station_bg():
    img = vgrad(W, H, "#E4F0F6", "#F4F8FA")
    def fn(d, s):
        R(d, s, (0, 1385, W, 1395), hexc("#9FB3C2"))
        R(d, s, (880, 720, 1040, 880), hexc("#FFFFFF"), 18)
        R(d, s, (940, 740, 980, 860), hexc("#2E9E5B")); R(d, s, (900, 780, 1020, 820), hexc("#2E9E5B"))
    img.alpha_composite(sprite(W, H, fn, ss=2))
    paste(img, bowl(), 300, 1372, 1.6)
    return img

def end_bg():
    return vgrad(W, H, "#FBB890", "#EE7B76")

# ---------------------------------------------------------------- particles & overlays
rng = random.Random(19)
SNOW = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(40, 110), rng.uniform(3, 8), rng.uniform(0, 6.3))
        for _ in range(160)]

def draw_snow(img, t, density=1.0):
    d = ImageDraw.Draw(img)
    for i, (x, y0, v, r, ph) in enumerate(SNOW):
        if i / len(SNOW) > density: break
        y = (y0 + v * t) % H; xx = x + 18 * math.sin(t * 0.8 + ph)
        d.ellipse([xx - r, y - r, xx + r, y + r], fill=(244, 247, 252, 235))

HEART_S = heart(90); HEART_BIG = heart(170, "#FFFFFF"); PAW_S = paw(90)
FLOAT = [(rng.uniform(80, W - 80), rng.uniform(0, 1), rng.uniform(0.6, 1.2), rng.uniform(0.35, 0.8)) for _ in range(26)]

def draw_float(img, t, spr, n, x0=0, x1=W, y_bottom=H, rise=260):
    for i, (x, ph, sp, sc) in enumerate(FLOAT[:n]):
        x = x0 + (x - 80) / (W - 160) * (x1 - x0)
        k = (t * sp * 0.25 + ph) % 1.0
        y = y_bottom - k * rise * 4 + 0
        a = math.sin(k * math.pi)
        paste(img, spr, x + 20 * math.sin(t + i), y, sc, a * 0.9)

def caption_layer(text, end=False):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # tag pill
    tf = ImageFont.truetype(FONT_M, 31); tag = "KI-Illustration · Geschichte"
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle([40, 120, 40 + tw + 46, 176], 28, fill=(0, 0, 0, 105) if not end else (110, 70, 55, 170))
    d.text((63, 148), tag, font=tf, fill=(255, 255, 255, 240), anchor="lm")
    # caption box, wrapped
    size = 80
    while True:
        f = ImageFont.truetype(FONT_B, size); maxw = 850
        lines, cur = [], ""
        for w_ in text.split():
            trial = (cur + " " + w_).strip()
            if d.textlength(trial, font=f) <= maxw: cur = trial
            else: lines.append(cur); cur = w_
        lines.append(cur)
        if len(lines) <= 5 or size <= 62: break
        size -= 4
    lh = int(size * 1.2)
    bw = max(d.textlength(l, font=f) for l in lines) + 90
    top = 205 if not end else 300
    bh = lh * len(lines) + 70
    fill = (10, 12, 20, 160) if not end else (106, 72, 58, 225)
    d.rounded_rectangle([W / 2 - bw / 2, top, W / 2 + bw / 2, top + bh], 40, fill=fill)
    for i, l in enumerate(lines):
        d.text((W / 2, top + 35 + lh * i + lh / 2), l, font=f, fill=(255, 255, 255, 255), anchor="mm",
               stroke_width=2, stroke_fill=(40, 30, 25, 160))
    return layer

NOTE_F = ImageFont.truetype(FONT_SYM, 90)

# ---------------------------------------------------------------- scenes
class Scene:
    def __init__(self, kind, text):
        self.kind, self.text = kind, text
        self.cap = caption_layer(text, end=(kind == "endcard"))
        k = kind
        self.bg = {"garden_night": garden, "garden_found": garden, "closeup": house_wall,
                   "girl": house_wall, "box": warm_bg, "station": station_bg, "flap": station_bg,
                   "garden_morning": lambda: garden(False, 900), "endcard": end_bg}[k]()
        if k == "girl":  # same wall, but wider shot: no thermometer focus needed
            pass
        self.spr = {
            "garden_found": robin("puffed"), "closeup": robin("sleepy"), "girl": robin("puffed"),
            "box": robin("sleep"), "station": robin("normal"), "flap": robin("flap"),
            "garden_morning": robin("sing"), "endcard": robin("normal"),
        }.get(k)
        if k == "girl": self.girl = girl()
        if k == "box": self.front = box_front()

    def frame(self, t, dur):
        k = self.kind
        img = self.bg.copy()
        if k == "garden_night":   # slow push toward the snow under the feeder
            z = 1 + 0.16 * ease(t / dur); cx, cy = 760, 1420
            cw, ch = W / z, H / z
            x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch * 0.62, 0), H - ch)
            img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
            draw_snow(img, t)
        elif k == "garden_found":
            jit = 3 * math.sin(t * 38) if (t % 1.6) < 0.5 else 0  # shivering
            paste(img, self.spr, 640 + jit, 1440, 0.95); draw_snow(img, t)
        elif k == "closeup":
            paste(img, self.spr, 300, 1530, 1.55 + 0.02 * math.sin(t * 1.5)); draw_snow(img, t)
        elif k == "girl":
            paste(img, self.girl, 790, 1150 + 8 * math.sin(t * 1.2), 1.15)
            paste(img, self.spr, 330, 1500, 0.8)
            a = ease(t / 1.2); paste(img, HEART_S, 345, 1270 - 40 * ease(t / 2.0), 0.7, a)
            draw_snow(img, t, 0.6)
        elif k == "box":
            paste(img, self.spr, 540, 990 + 6 * math.sin(t * 1.4), 1.0)
            img.alpha_composite(self.front, (310, 1080))
            for i in range(3):  # little "z"s
                ph = (t * 0.5 + i / 3) % 1.0
                d = ImageDraw.Draw(img)
                d.text((700 + ph * 80, 950 - ph * 220), "z", font=ImageFont.truetype(FONT_B, int(40 + 30 * ph)),
                       fill=(120, 80, 60, int(255 * math.sin(ph * math.pi))))
        elif k == "station":
            paste(img, self.spr, 620, 1205 + 4 * math.sin(t * 2), 1.0)
            draw_float(img, t, HEART_S, 8, 150, 950, 1500)
        elif k == "flap":
            hop = abs(math.sin(t * 3.2)) * 60
            spr = self.spr if int(t * 6) % 2 == 0 else robin_cache("normal")
            paste(img, spr, 640, 1190 - hop, 1.05)
            draw_float(img, t, HEART_S, 14, 120, 980, 1550)
        elif k == "garden_morning":
            spr = self.spr if int(t * 3) % 2 == 0 else robin_cache("normal")
            paste(img, spr, 760, 812, 0.6)
            d = ImageDraw.Draw(img)
            for i in range(3):
                ph = (t * 0.45 + i / 3) % 1.0
                d.text((620 - ph * 120 + 20 * math.sin(ph * 6), 830 - ph * 200), "♪♫"[i % 2], font=NOTE_F,
                       fill=(90, 70, 160, int(255 * math.sin(ph * math.pi))))
            draw_snow(img, t, 0.25)
        elif k == "endcard":
            draw_float(img, t * 0.6, PAW_S, 18, 60, 1020, 1950, 520)
            draw_float(img, t, HEART_S, 12, 80, 1000, 1800, 420)
            paste(img, HEART_BIG, 540, 760 + 8 * math.sin(t * 2.5), 1.0 + 0.04 * math.sin(t * 5))
            paste(img, self.spr, 540, 1080, 0.9)
        img.alpha_composite(self.cap)
        return img.convert("RGB")

_RC = {}
def robin_cache(m):
    if m not in _RC: _RC[m] = robin(m)
    return _RC[m]

# ---------------------------------------------------------------- narration
def narrate(lines, tmp):
    clips = []
    for i, line in enumerate(lines):
        p = os.path.join(tmp, f"l{i}.wav")
        subprocess.run(["pico2wave", "-l", "de-DE", "-w", p, f"<speed level='100'>{line}</speed>"], check=True)
        with wave.open(p) as w:
            sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
        nz = np.nonzero(np.abs(a) > 300)[0]  # trim silence pico adds
        a = a[max(0, nz[0] - 200): nz[-1] + 800]
        clips.append(a)
    return sr, clips

def main():
    out = sys.argv[1]; preview = "--preview" in sys.argv
    tmp = tempfile.mkdtemp()
    sr, clips = narrate([s[1] for s in SCENES], tmp)
    LEAD, GAP = 0.35, 1.45
    durs = [LEAD + len(c) / sr + GAP for c in clips]
    durs[-1] = LEAD + len(clips[-1]) / sr + 1.6
    total = sum(durs)
    audio = np.zeros(int((total + 0.5) * sr), np.float32); t0 = 0.0
    for c, dur in zip(clips, durs):
        s = int((t0 + LEAD) * sr); audio[s:s + len(c)] += c; t0 += dur
    audio = audio / max(1.0, np.abs(audio).max()) * 0.85 * 32767
    wav = os.path.join(tmp, "voice.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(audio.astype(np.int16).tobytes())

    scenes = [Scene(k, txt) for k, txt in SCENES]
    starts = np.cumsum([0] + durs[:-1])
    if preview:
        for i, (sc, d) in enumerate(zip(scenes, durs)):
            sc.frame(d * 0.6, d).save(os.path.join(os.path.dirname(out) or ".", f"preview_{i}.png"))
        print("previews written"); return

    nframes = int(total * FPS)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-af", "aresample=48000,loudnorm=I=-16:TP=-1.5",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "128k", "-ac", "1", "-ar", "48000", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for n in range(nframes):
        t = n / FPS
        i = int(np.searchsorted(starts, t, side="right") - 1)
        lt = t - starts[i]
        img = scenes[i].frame(lt, durs[i])
        if i + 1 < len(scenes) and lt > durs[i] - FADE:  # crossfade into the next scene
            nxt = scenes[i + 1].frame(0.0, durs[i + 1])
            img = Image.blend(img, nxt, (lt - (durs[i] - FADE)) / FADE)
        ff.stdin.write(img.tobytes())
        if n % 150 == 0: print(f"{n}/{nframes}", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"done: {out}  {total:.1f}s")

if __name__ == "__main__":
    main()
