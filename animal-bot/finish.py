"""Puts the words, icons and sound on top of the drawn pictures: python finish.py <work folder> [still seconds...]"""
import functools
import json
import os
import pathlib
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
A = HERE / "assets"
folder = pathlib.Path(sys.argv[1])
V = json.loads((folder / "video.json").read_text())
FPS, W, H = int(os.environ.get("FPS") or 24), 1080, 1920
ACCENT, DEEP = V["look"].get("accent", "#35c8ff"), V["look"].get("deep", "#0a6fae")
CODES = dict(x.split() for x in (A / "MaterialIcons-Regular.codepoints").read_text().splitlines())


def cl(x, a=0., b=1.):
    return min(b, max(a, x))


@functools.lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(A / name), size)


@functools.lru_cache(64)
def caption(text, size=70, file="Poppins.ttf", fill="#ffffff"):
    f = font(file, size)
    w = int(f.getlength(text)) + 80
    im = Image.new("RGBA", (w, size * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w / 2, size), text, font=f, fill="#000000c0", anchor="mm", stroke_width=10, stroke_fill="#000000c0")
    im = im.filter(ImageFilter.GaussianBlur(7))
    ImageDraw.Draw(im).text((w / 2, size), text, font=f, fill=fill, anchor="mm", stroke_width=6, stroke_fill="#14181c")
    return im


@functools.lru_cache(None)
def tile(icon, on):
    s, k = 96, 2
    im = Image.new("RGBA", (s * k, s * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top, side = (ACCENT, DEEP) if on else ("#3b4a52", "#1a2328")
    d.rounded_rectangle((8, 20, s * k - 8, s * k - 6), 40, fill=side)
    d.rounded_rectangle((8, 8, s * k - 8, s * k - 22), 40, fill=top)
    d.text((s * k / 2, s * k / 2 - 7), chr(int(CODES[icon], 16)), font=font("MaterialIcons-Regular.ttf", 116), fill="#0d2c3d" if on else "#c9d3d8", anchor="mm")
    return im.resize((s, s), Image.LANCZOS)


def paste(im, pic, cx, cy, k=1., a=1.):
    if k <= .02 or a <= .02:
        return
    if k != 1:
        pic = pic.resize((max(1, int(pic.width * k)), max(1, int(pic.height * k))), Image.BILINEAR)
    if a < 1:
        pic = pic.copy()
        pic.putalpha(pic.getchannel("A").point(lambda v: int(v * a)))
    im.paste(pic, (int(cx - pic.width / 2), int(cy - pic.height / 2)), pic)


chunks = []
for line in V["words"]:
    c = []
    for i, (w, t) in enumerate(line):
        if c and (len(c) == 2 or len(c[0][0]) + len(w) > 12):
            chunks.append(c)
            c = []
        c.append((w, t))
        if re.search(r"[.,!?]$", w):
            chunks.append(c)
            c = []
    if c:
        chunks.append(c)
CAPS = [(c[0][1] - .03, re.sub(r"[.,!?]", "", " ".join(w for w, _ in c)).lower(), c[-1][1]) for c in chunks]
CAPS = [(t, s, min(last + .8, CAPS[i + 1][0] if i + 1 < len(CAPS) else 1e9)) for i, (t, s, last) in enumerate(CAPS)]
TITLES = [a["t"] for a in V["actions"] if a["do"] == "title"]
COUNTS = [a for a in V["actions"] if a["do"] == "count"]
WHIPS = [s["t"] for s in V["shots"][1:] if s.get("whip")]


def decorate(im, t):
    im = im.resize((W, H), Image.LANCZOS)
    d = min((abs(t + .5 / FPS - w) for w in WHIPS), default=9)
    if d < .11:  # the picture smears sideways when the camera jumps
        n, x = int(260 * (1 - d / .11) ** 1.2) | 1, np.asarray(im.resize((W // 4, H // 4)), np.float32)
        k = max(1, n // 4)
        c = np.cumsum(np.pad(x, ((0, 0), (k, k), (0, 0)), "edge"), 1)
        x = (c[:, 2 * k:] - c[:, :-2 * k]) / (2 * k)
        im = Image.fromarray(x.clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    im = ImageEnhance.Color(im.convert("RGB")).enhance(1.14)
    first = TITLES[0] - 12 if TITLES and TITLES[0] > 14 else 1.5
    n = len(V["icons"])
    for i, icon in enumerate(V["icons"]):
        u = t - first - i * .06
        if u > 0:
            y = 262 - 60 * np.exp(-9 * u) * np.cos(14 * u)
            e = t - TITLES[i] - .1
            paste(im, tile(icon, e > 0), W / 2 + (i - (n - 1) / 2) * 104, y, 1 + (.45 * np.exp(-5 * e) * abs(np.cos(9 * e)) if 0 < e < 1.2 else 0), cl(u * 8))
    titled = any(-.1 < t - a < 1.35 for a in TITLES)
    counting = False
    for a in COUNTS:
        u = t - a["t"]
        if 0 <= u < a["dur"] + a["hold"]:
            counting = True
            k = cl(u / a["dur"])
            k = 1 - (1 - k) ** 2
            text = f"{round(a['from'] + (a['to'] - a['from']) * k)}{a['unit']}".replace("-", "\u2212")
            paste(im, caption(text, 170, "Lilita.ttf", ACCENT), W / 2, 620, 1 + .12 * max(0, 1 - abs(u - a["dur"]) * 6))
    c = next((c for c in CAPS if c[0] <= t < c[2]), None)
    if c:
        paste(im, caption(c[1]), W / 2, 1060 if titled else 1310, .8 + .2 * cl((t - c[0]) / .07))
    return im


def main():
    frames = round(V["duration"] * FPS)
    if "still" in sys.argv:
        for t in map(float, sys.argv[3:]):
            decorate(Image.open(folder / "frames" / f"{round(t * FPS):05d}.jpg"), t).save(folder / f"look-{t}.jpg")
        return
    missing = [f for f in range(frames) if not (folder / "frames" / f"{f:05d}.jpg").exists()]
    if missing:
        sys.exit(f"{len(missing)} pictures are missing, the first is {missing[0]}")
    import sound
    sound.make(folder / "vo.wav", V, V["set"] + str(V["duration"]), folder / "mix.wav")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(folder / "mix.wav"),
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(folder / "video.mp4")], stdin=subprocess.PIPE)
    for f in range(frames):
        p.stdin.write(decorate(Image.open(folder / "frames" / f"{f:05d}.jpg"), f / FPS).tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed")


if __name__ == "__main__":
    main()
