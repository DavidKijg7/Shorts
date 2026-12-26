#!/usr/bin/env python3
"""Render the "Reh Lotte" Short in a viral-Shorts structure:
continuous neural narration, word-by-word captions synced to the voice, moving camera, quick cuts.

Usage:  python3 tools/reh_short.py OUT.mp4 [--preview] [--voice de-DE-SeraphinaMultilingualNeural]
Needs:  Pillow, numpy, ffmpeg, edge-tts (network access to speech.platform.bing.com).
"""
import asyncio, math, os, ssl, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import aiohttp, edge_tts

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from robin_short import (W, H, FPS, FONT_B, hexc, vgrad, sprite, E, P, R, L, paste, ease,
                         heart, draw_snow, draw_float, HEART_S, PAW_S, caption_layer, end_bg)

FONT_CAP = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
VOICE = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else "de-DE-SeraphinaMultilingualNeural"
RATE = "+6%"

SCENES = [
    ("fence", "Siehst du ein Reh im Zaun hängen: Stopp. Befrei es nicht selbst."),
    ("hesitate", "Lisa hätte es fast getan. Und warum dieses Reh jetzt jeden Abend zurückkommt, ist noch seltsamer."),
    ("call", "Das junge Reh zappelte vor Angst im Draht. Lisa rief die Polizei."),
    ("forester", "Der Förster kam, legte eine Decke über seine Augen, und das Reh wurde ruhig."),
    ("cut", "Vorsichtig schnitt er den Draht durch."),
    ("jump", "Das Reh sprang auf und verschwand im Wald."),
    ("dusk", "Doch seitdem steht es jeden Abend um sechs am Waldrand und schaut zu Lisas Fenster."),
    ("window", "Warum? Das weiß niemand. Aber Lisa lässt jetzt immer das Licht an."),
    ("endcard", "Folge für mehr Rettungsgeschichten."),
]

# ---------------------------------------------------------------- drawings
BODY, BELLY, DARK = "#A8693A", "#EAD2B2", "#5A3A22"

def deer(mode="stand"):
    """Young roe deer, side view facing left. mode: stand | stuck | scared | calm | jump | look"""
    def fn(d, s):
        legs = {"front": [(175, 300, 175, 470), (205, 300, 205, 470)],
                "hind": [(330, 300, 330, 470), (360, 300, 360, 470)]}
        if mode == "stuck":
            legs["hind"][1] = (360, 300, 430, 395)
        if mode == "jump":
            legs["front"] = [(175, 300, 95, 390), (205, 300, 120, 410)]
            legs["hind"] = [(330, 300, 440, 400), (360, 300, 465, 380)]
        for (x0, y0, x1, y1) in legs["hind"] + legs["front"]:
            L(d, s, [(x0, y0), (x1, y1)], hexc(BODY), 18)
            E(d, s, (x1 - 10, y1 - 6, x1 + 10, y1 + 10), hexc(DARK))
        E(d, s, (145, 200, 405, 322), hexc(BODY))
        E(d, s, (195, 262, 360, 326), hexc(BELLY))
        E(d, s, (388, 200, 424, 240), hexc("#FFFFFF"))                       # white rump patch
        P(d, s, [(150, 255), (205, 232), (165, 118), (112, 140)], hexc(BODY))  # neck
        P(d, s, [(118, 92), (128, 30), (152, 96)], hexc("#8E5730"))           # back ear
        E(d, s, (60, 80, 172, 162), hexc(BODY))                              # head
        E(d, s, (30, 112, 92, 152), hexc("#B9794A"))                         # snout
        E(d, s, (26, 118, 46, 136), hexc("#1E1610"))                         # nose
        P(d, s, [(138, 98), (172, 36), (178, 104)], hexc(BODY))              # front ear
        P(d, s, [(146, 96), (168, 52), (170, 100)], hexc("#E9B9A0"))
        if mode == "calm":   # blanket over the eyes
            P(d, s, [(48, 70), (190, 62), (200, 168), (150, 200), (56, 160)], hexc("#8D96A3"))
            for k in range(3):
                L(d, s, [(70 + k * 40, 72), (78 + k * 40, 160)], hexc("#7A8390"), 5)
        else:
            r = 13 if mode == "scared" else 10
            if mode == "scared":
                E(d, s, (105 - r - 4, 108 - r - 4, 105 + r + 4, 108 + r + 4), hexc("#FFFFFF"))
            E(d, s, (105 - r, 108 - r, 105 + r, 108 + r), hexc("#1E1610"))
            E(d, s, (100 - 3, 101 - 3, 100 + 3, 101 + 3), hexc("#FFFFFF"))
    return sprite(520, 500, fn)

def person(kind="lisa", pose="reach"):
    """Channel's helper figure. kind: lisa (red beanie, green coat) | forester (green hat, brown coat).
    pose: reach | phone | cup | stand"""
    coat = "#3F7A55" if kind == "lisa" else "#6B4B2E"
    def fn(d, s):
        R(d, s, (95, 245, 285, 500), hexc(coat), 60)
        if pose == "reach":
            L(d, s, [(115, 330), (20, 420)], hexc(coat), 46); E(d, s, (0, 400, 44, 444), hexc("#F2C3A0"))
        elif pose == "phone":
            L(d, s, [(115, 320), (95, 215)], hexc(coat), 46)
            R(d, s, (74, 168, 112, 236), hexc("#222831"), 8); E(d, s, (80, 200, 118, 238), hexc("#F2C3A0"))
        elif pose == "cup":
            L(d, s, [(130, 330), (150, 360)], hexc(coat), 46)
            R(d, s, (130, 330, 190, 395), hexc("#F4F1EA"), 10); R(d, s, (186, 345, 204, 375), hexc("#F4F1EA"), 8)
        if kind == "lisa":
            E(d, s, (95, 80, 285, 270), hexc("#5B3A26"))
            E(d, s, (115, 105, 265, 255), hexc("#F2C3A0"))
            E(d, s, (95, 60, 285, 210), hexc("#C8323A")); R(d, s, (100, 150, 280, 182), hexc("#A82630"), 14)
            R(d, s, (178, 30, 202, 60), hexc("#C8323A"), 12)
            R(d, s, (110, 238, 275, 276), hexc("#C8323A"), 18); R(d, s, (230, 260, 262, 340), hexc("#C8323A"), 12)
        else:
            E(d, s, (115, 100, 265, 255), hexc("#E8B48F"))
            P(d, s, [(118, 190), (262, 190), (240, 270), (190, 290), (140, 270)], hexc("#8A6A50"))  # beard
            R(d, s, (60, 120, 320, 146), hexc("#2E5E3A"), 12)                                  # hat brim
            R(d, s, (110, 50, 270, 132), hexc("#2E5E3A"), 30)
            R(d, s, (110, 104, 270, 120), hexc("#7A3B2E"))
        E(d, s, (150, 185, 162, 197), hexc("#2A1E14")); E(d, s, (215, 185, 227, 197), hexc("#2A1E14"))
        if kind == "lisa" or pose != "stand":
            d.arc([170 * s, 205 * s, 210 * s, 228 * s], 20, 160, fill=hexc("#8A4A3A"), width=4 * s)
    return sprite(300, 520, fn)

def fir(h=520, snow=True):
    def fn(d, s):
        R(d, s, (130, h - 70, 170, h), hexc("#4A3426"))
        for k in range(4):
            y0 = 20 + k * (h - 90) / 4; w = 60 + k * 32
            P(d, s, [(150, y0), (150 - w, y0 + (h - 90) / 3), (150 + w, y0 + (h - 90) / 3)], hexc("#2F5D46"))
            if snow:
                P(d, s, [(150, y0 + 6), (150 - w * 0.45, y0 + (h - 90) / 7), (150 + w * 0.45, y0 + (h - 90) / 7)],
                  hexc("#F2F5FA"))
    return sprite(300, h, fn)

def fence_layer(y_top=1150, y_bot=1460, broken=False):
    def fn(d, s):
        for x in range(30, W, 300):
            R(d, s, (x, y_top - 30, x + 24, y_bot), hexc("#6B4A33"))
        c = hexc("#9AA3AE")
        for y in range(y_top, y_bot, 44):
            L(d, s, [(0, y), (W, y)], c, 4)
        for x in range(-400, W + 400, 44):
            if broken and 600 < x < 740: continue
            L(d, s, [(x, y_top), (x + 310, y_bot)], c, 3)
    return sprite(W, H, fn, ss=2)

def cutter():
    def fn(d, s):
        R(d, s, (20, 160, 70, 380), hexc("#D33A2C"), 22); R(d, s, (90, 160, 140, 380), hexc("#D33A2C"), 22)
        P(d, s, [(40, 170), (70, 20), (90, 30), (75, 175)], hexc("#7D8792"))
        P(d, s, [(120, 170), (90, 20), (70, 30), (85, 175)], hexc("#A4ADB8"))
        E(d, s, (66, 150, 94, 178), hexc("#3B3F45"))
    return sprite(160, 390, fn)

# ---------------------------------------------------------------- backgrounds
def night_bg(trees=True):
    img = vgrad(W, H, "#1B1F3A", "#34406A")
    if trees:
        for x, hh in ((-40, 760), (170, 640), (820, 700), (960, 600)):
            img.alpha_composite(fir(hh), (x, 1400 - hh))
    g = Image.new("RGBA", (W, H)); ImageDraw.Draw(g).rectangle([0, 1390, W, H], fill=hexc("#DDE4EF"))
    img.alpha_composite(g); return img

def dusk_bg(window_big=False):
    img = vgrad(W, H, "#2B2F5A", "#E8956B")
    for x, hh in ((-60, 720), (110, 600), (260, 520)):
        img.alpha_composite(fir(hh), (x, 1400 - hh))
    def fn(d, s):
        if window_big:
            R(d, s, (380, 300, W, 1400), hexc("#8E5440"))
            for y in range(330, 1400, 46): L(d, s, [(380, y), (W, y)], hexc("#7A4636"), 3)
            R(d, s, (480, 560, 1000, 1180), hexc("#F2F2F2")); R(d, s, (500, 580, 980, 1160), hexc("#FFD982"))
        else:
            R(d, s, (640, 600, W, 1400), hexc("#8E5440"))
            for y in range(630, 1400, 46): L(d, s, [(640, y), (W, y)], hexc("#7A4636"), 3)
            P(d, s, [(600, 610), (860, 420), (1120, 610)], hexc("#6A3226"))
            R(d, s, (740, 820, 980, 1080), hexc("#F2F2F2")); R(d, s, (756, 836, 964, 1064), hexc("#FFD982"))
            R(d, s, (852, 836, 866, 1064), hexc("#F2F2F2"))
        R(d, s, (0, 1390, W, H), hexc("#E7E2EC"))
    img.alpha_composite(sprite(W, H, fn, ss=2)); return img

def cut_bg():
    img = vgrad(W, H, "#2A3256", "#46557F")
    def fn(d, s):
        c = hexc("#B5BDC8")
        for y in range(300, 1700, 150): L(d, s, [(0, y), (W, y)], c, 12)
        for x in range(-900, W + 900, 150):
            if 380 < x < 560: continue
            L(d, s, [(x, 300), (x + 1050, 1700)], c, 10)
    img.alpha_composite(sprite(W, H, fn, ss=2)); return img

# ---------------------------------------------------------------- narration with word timings
async def _tts(text, out):
    ctx = ssl.create_default_context(cafile="/root/.ccr/ca-bundle.crt") \
        if os.path.exists("/root/.ccr/ca-bundle.crt") else ssl.create_default_context()
    c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary",
                             connector=aiohttp.TCPConnector(ssl=ctx), proxy=os.environ.get("HTTPS_PROXY"))
    words = []
    with open(out, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
    return words

def narrate(tmp):
    clips, words = [], []
    for i, (_, text) in enumerate(SCENES):
        mp3 = os.path.join(tmp, f"s{i}.mp3"); wav = mp3[:-4] + ".wav"
        wb = asyncio.run(_tts(text, mp3))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", "48000", wav], check=True)
        with wave.open(wav) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
        clips.append(a); words.append(wb)
    return clips, words

# ---------------------------------------------------------------- scenes
class Scene:
    def __init__(self, kind, text):
        self.kind = kind
        k = kind
        self.bg = {"fence": night_bg, "hesitate": night_bg, "call": night_bg, "forester": night_bg,
                   "cut": cut_bg, "jump": night_bg, "dusk": dusk_bg, "window": lambda: dusk_bg(True),
                   "endcard": end_bg}[k]()
        if k in ("fence", "hesitate", "call", "forester"):
            self.fence = fence_layer()
        self.deer = {"fence": deer("stuck"), "hesitate": deer("stuck"), "call": deer("scared"),
                     "forester": deer("calm"), "jump": deer("jump"), "dusk": deer("stand"),
                     "window": deer("stand"), "endcard": deer("stand")}.get(k)
        self.person = {"hesitate": person("lisa", "reach"), "call": person("lisa", "phone"),
                       "forester": person("forester", "stand"), "window": person("lisa", "cup")}.get(k)
        if k == "cut": self.cutter = cutter()
        if k == "fence": self.banner = caption_layer("Befrei es NICHT selbst!")
        if k == "endcard": self.banner = caption_layer(text, end=True)

    def camera(self, img, t, dur, zoom=0.08, cx=540, cy=1200):
        z = 1 + zoom * ease(t / max(dur, 0.1))
        cw, ch = W / z, H / z
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)

    def frame(self, t, dur):
        k = self.kind; img = self.bg.copy()
        if k == "fence":
            j = 6 * math.sin(t * 30) if (t % 1.2) < 0.45 else 0
            paste(img, self.deer, 520 + j, 1135, 1.35); img.alpha_composite(self.fence)
            img = self.camera(img, t, dur, 0.12, 520, 1200); draw_snow(img, t)
        elif k == "hesitate":
            paste(img, self.deer, 360, 1171, 1.2); img.alpha_composite(self.fence)
            reach = 20 * ease(min(1, t / 1.0)) - 30 * ease(max(0, (t - 1.6) / 0.6))
            paste(img, self.person, 830 - reach, 1110, 1.4)
            d = ImageDraw.Draw(img)
            a = int(255 * ease(min(1, max(0, t - 1.8) / 0.4)))
            d.text((330, 860), "?", font=ImageFont.truetype(FONT_CAP, 170), anchor="mm", fill=(255, 255, 255, a),
                   stroke_width=8, stroke_fill=(0, 0, 0, a))
            img = self.camera(img, t, dur, 0.06, 600, 1200); draw_snow(img, t)
        elif k == "call":
            j = 9 * math.sin(t * 34)
            paste(img, self.deer, 320 + j, 1171, 1.2); img.alpha_composite(self.fence)
            d = ImageDraw.Draw(img)
            for i in range(3):  # panic motion lines
                d.line([(150 + i * 30, 1050 + i * 40), (110 + i * 30, 1020 + i * 40)], fill=(255, 255, 255, 200), width=6)
            paste(img, self.person, 850, 1110, 1.4)
            blue = Image.new("RGBA", (W, H), (60, 110, 255, int(45 + 40 * math.sin(t * 9))))
            m = Image.linear_gradient("L").rotate(-90).resize((W, H))
            blue.putalpha(m.point(lambda v: int(v * (0.16 + 0.1 * math.sin(t * 9)))))
            img.alpha_composite(blue)
            img = self.camera(img, t, dur, 0.08, 540, 1200); draw_snow(img, t)
        elif k == "forester":
            paste(img, self.deer, 380, 1160, 1.25); img.alpha_composite(self.fence)
            paste(img, self.person, 790, 1098, 1.45)
            d = ImageDraw.Draw(img)
            ph = (t * 0.6) % 1.0  # calm breath clouds
            r = 10 + 26 * ph
            d.ellipse([95 - r - ph * 50, 1005 - r, 95 + r - ph * 50, 1005 + r],
                      fill=(255, 255, 255, int(120 * (1 - ph))))
            img = self.camera(img, t, dur, 0.1, 480, 1150); draw_snow(img, t, 0.7)
        elif k == "cut":
            snap = ease(min(1, t / 0.9))
            ang = 18 - 18 * snap
            c = self.cutter.rotate(ang, resample=Image.BICUBIC, expand=True)
            paste(img, c, 520, 1060, 1.4)
            d = ImageDraw.Draw(img)
            if t > 0.9:  # cut wire springs away
                f = min(1, (t - 0.9) / 0.5)
                d.line([(470, 960), (470 - 160 * f, 960 - 220 * f)], fill=hexc("#D9DEE6"), width=10)
                d.line([(600, 1110), (600 + 160 * f, 1110 + 200 * f)], fill=hexc("#D9DEE6"), width=10)
            img = self.camera(img, t, dur, 0.1, 520, 1060)
        elif k == "jump":
            f = ease(min(1, t / max(dur * 0.85, 0.1)))
            x = 900 - 700 * f; y = 1250 - 260 * math.sin(math.pi * min(1, f * 1.0))
            d = ImageDraw.Draw(img)
            for i in range(int(f * 8)):  # tracks in the snow
                xx = 900 - i * 90
                d.ellipse([xx - 12, 1450 + (i % 2) * 22, xx + 12, 1464 + (i % 2) * 22], fill=hexc("#B8C3D3"))
            paste(img, self.deer, x, y - 60, 1.15)
            img = self.camera(img, t, dur, 0.05, 540, 1150); draw_snow(img, t)
        elif k == "dusk":
            paste(img, self.deer, 370, 1200, 1.0)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([700, 250, 1000, 370], 30, fill=(255, 255, 255, 235))
            d.text((850, 310), "18:00", font=ImageFont.truetype(FONT_CAP, 76), anchor="mm", fill=hexc("#2B2F5A"))
            img = self.camera(img, t, dur, 0.08, 560, 1100); draw_snow(img, t, 0.3)
        elif k == "window":
            paste(img, self.person, 740, 980, 1.0)
            ov = Image.new("RGBA", (W, H)); od = ImageDraw.Draw(ov)   # window frame over Lisa (she is inside)
            od.rectangle([480, 1160, 1000, 1400], fill=hexc("#8E5440"))
            for y in range(1170, 1400, 46): od.line([(480, y), (1000, y)], fill=hexc("#7A4636"), width=3)
            od.rectangle([480, 560, 1000, 580], fill=hexc("#F2F2F2")); od.rectangle([480, 1160, 1000, 1180], fill=hexc("#F2F2F2"))
            od.rectangle([480, 560, 500, 1180], fill=hexc("#F2F2F2")); od.rectangle([980, 560, 1000, 1180], fill=hexc("#F2F2F2"))
            img.alpha_composite(ov)
            paste(img, self.deer, 220, 1270, 0.8)
            draw_float(img, t, HEART_S, 10, 120, 600, 1400, 220)
            img = self.camera(img, t, dur, 0.07, 540, 1050); draw_snow(img, t, 0.2)
        elif k == "endcard":
            draw_float(img, t * 0.6, PAW_S, 18, 60, 1020, 1950, 520)
            draw_float(img, t, HEART_S, 12, 80, 1000, 1800, 420)
            paste(img, heart(170, "#FFFFFF"), 540, 760 + 8 * math.sin(t * 2.5), 1.0 + 0.04 * math.sin(t * 5))
            paste(img, self.deer, 560, 1130, 0.75)
        if k in ("fence",) and t < dur: img.alpha_composite(self.banner)
        if k == "endcard": img.alpha_composite(self.banner)
        return img

# ---------------------------------------------------------------- captions
CAPF = ImageFont.truetype(FONT_CAP, 122)
TAGF = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 31)

def overlay(img, words, lt, kind):
    d = ImageDraw.Draw(img)
    tag = "KI-Illustration · Geschichte"; tw = d.textlength(tag, font=TAGF)
    d.rounded_rectangle([40, 120, 40 + tw + 46, 176], 28, fill=(0, 0, 0, 105))
    d.text((63, 148), tag, font=TAGF, fill=(255, 255, 255, 240), anchor="lm")
    if kind == "endcard": return
    cur = [w for w in words if w[0] - 0.02 <= lt]
    if not cur: return
    st, en, wd = cur[-1]
    if lt > en + 0.6: return
    k = min(1.0, (lt - st) / 0.07)
    size = int(122 * (0.82 + 0.18 * k))
    f = CAPF if size == 122 else ImageFont.truetype(FONT_CAP, size)
    while d.textlength(wd, font=f) > W - 80:
        size -= 6; f = ImageFont.truetype(FONT_CAP, size)
    col = (255, 214, 64) if wd.lower().strip(".,?!:") in ("stopp", "nicht", "angst", "seitdem", "jeden", "warum", "niemand", "licht") else (255, 255, 255)
    d.text((W / 2, 1690), wd, font=f, anchor="mm", fill=col, stroke_width=11, stroke_fill=(0, 0, 0))

# ---------------------------------------------------------------- main
def main():
    out = sys.argv[1]; preview = "--preview" in sys.argv
    tmp = tempfile.mkdtemp()
    clips, words = narrate(tmp)
    sr = 48000; GAP, LEAD = 0.18, 0.15
    durs = [LEAD + len(c) / sr + GAP for c in clips]; durs[-1] += 0.9
    total = sum(durs); starts = np.cumsum([0] + durs[:-1])
    track = np.zeros(int((total + 0.2) * sr), np.float32)
    for c, st in zip(clips, starts):
        s0 = int((st + LEAD) * sr); track[s0:s0 + len(c)] += c
    track = track / max(1, np.abs(track).max()) * 0.9 * 32767
    wav = os.path.join(tmp, "voice.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(track.astype(np.int16).tobytes())
    words = [[(a + LEAD, b + LEAD, t) for a, b, t in ws] for ws in words]

    scenes = [Scene(k, t) for k, t in SCENES]
    if preview:
        for i, (sc, du) in enumerate(zip(scenes, durs)):
            im = sc.frame(du * 0.5, du); overlay(im, words[i], du * 0.5, sc.kind)
            im.convert("RGB").save(os.path.join(os.path.dirname(out) or ".", f"reh_preview_{i}.png"))
        print("previews written", [round(x, 1) for x in durs]); return

    FADE = 0.12
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-af", "loudnorm=I=-15:TP=-1.5",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1", "-shortest",
                           "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n_frames = int(total * FPS)
    for n in range(n_frames):
        t = n / FPS
        i = int(np.searchsorted(starts, t, side="right") - 1); lt = t - starts[i]
        img = scenes[i].frame(lt, durs[i])
        if i + 1 < len(scenes) and lt > durs[i] - FADE:
            nxt = scenes[i + 1].frame(0.0, durs[i + 1])
            img = Image.blend(img, nxt, (lt - (durs[i] - FADE)) / FADE)
        overlay(img, words[i], lt, scenes[i].kind)
        ff.stdin.write(img.convert("RGB").tobytes())
        if n % 150 == 0: print(f"{n}/{n_frames}", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"done: {out}  {total:.1f}s")

if __name__ == "__main__":
    main()
