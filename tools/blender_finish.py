#!/usr/bin/env python3
"""Turn rendered Blender frames into a Short: upscale to 1080x1920, word-by-word captions, German narration.
Usage: python3 tools/blender_finish.py FRAMES_DIR OUT.mp4 "Sentence one. Sentence two."
"""
import glob, os, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
frames_dir, out, text = sys.argv[1], sys.argv[2], sys.argv[3]
frames = sorted(glob.glob(os.path.join(frames_dir, "*.png")))
dur = len(frames) / FPS

# narration
tmp = tempfile.mkdtemp(); wav = os.path.join(tmp, "v.wav")
try:  # natural neural voice; fall back to pico if the voice service is unreachable
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from tts import say
    mp3 = os.path.join(tmp, "v.mp3"); say("de-DE-SeraphinaMultilingualNeural", text, mp3, rate="+4%")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", "48000", wav], check=True)
except Exception as e:
    print("neural voice failed, using pico:", e)
    subprocess.run(["pico2wave", "-l", "de-DE", "-w", wav, text], check=True)
with wave.open(wav) as w:
    sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
nz = np.nonzero(np.abs(a) > 200)[0]; a = a[nz[0]: nz[-1] + 400]
LEAD = 0.35
speech = len(a) / sr
if LEAD + speech + 0.6 > dur:  # hold the last frame so the sentence is not cut off
    extra = int((LEAD + speech + 0.6 - dur) * FPS) + 1
    frames += [frames[-1]] * extra; dur = len(frames) / FPS
track = np.zeros(int(dur * sr), np.float32)
s0 = int(LEAD * sr); track[s0:s0 + len(a)] = a[: len(track) - s0]
track = track / max(1, np.abs(track).max()) * 0.85 * 32767
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(track.astype(np.int16).tobytes())

# word timings, proportional to word length (plus a little for punctuation pauses)
words = text.split()
weights = [len(x) + (4 if x[-1] in ".,?!" else 0) + 2 for x in words]
tot = sum(weights); t = LEAD; times = []
for wd, wt in zip(words, weights):
    d = speech * wt / tot; times.append((t, t + d, wd)); t += d

font = ImageFont.truetype(FONT, 128)
def caption(img, tt):
    cur = [x for x in times if x[0] <= tt < x[1] + 0.05]
    if not cur: return
    st, en, wd = cur[-1]
    k = min(1.0, (tt - st) / 0.08)                       # quick pop-in
    size = int(128 * (0.85 + 0.15 * k))
    f = font if size == 128 else ImageFont.truetype(FONT, size)
    d = ImageDraw.Draw(img)
    d.text((W / 2, H * 0.6), wd, font=f, anchor="mm", fill=(255, 255, 255),
           stroke_width=10, stroke_fill=(0, 0, 0))

ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-i", wav, "-af", "aresample=48000",
                       "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
                       "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "1", "-shortest",
                       "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for i, fp in enumerate(frames):
    img = Image.open(fp).convert("RGB").resize((W, H), Image.LANCZOS)
    caption(img, i / FPS)
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()
print("done", out, f"{dur:.1f}s")
