#!/usr/bin/env python3
"""Astral Age Sprint — procedural generator for a 30 s vertical video.

Everything is drawn from scratch with PIL/numpy: violet nebulae, chrome
geometry, glowing sigils and a hooded traveller. No downloaded assets.
Six 1080x1920 stills are rendered, animated with ffmpeg zoompan, joined
with 1 s crossfades, and given a synthesized synth-pad soundtrack.
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
OUT = os.path.dirname(os.path.abspath(__file__))
rng_global = np.random.default_rng(20261207)


def nebula_base(seed, colors, blur=90):
    """Soft multi-colour nebula: layered smoothed noise, colour-mapped."""
    rng = np.random.default_rng(seed)
    small = rng.random((60, 34)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize(
        (W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(img, dtype=np.float32) / 255.0
    small2 = rng.random((24, 14)).astype(np.float32)
    img2 = Image.fromarray((small2 * 255).astype(np.uint8)).resize(
        (W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(140))
    b = np.asarray(img2, dtype=np.float32) / 255.0
    t = np.clip(0.55 * a + 0.45 * b, 0, 1)
    # vertical falloff: brighter band in the upper-middle sky
    yy = np.linspace(0, 1, H)[:, None]
    t = t * (0.75 + 0.45 * np.exp(-((yy - 0.35) ** 2) / 0.08))
    out = np.zeros((H, W, 3), dtype=np.float32)
    n = len(colors)
    for k, c in enumerate(colors):
        lo, hi = k / n, (k + 1) / n
        wgt = np.clip(1.0 - np.abs(t - (lo + hi) / 2) / ((hi - lo) / 2 + 1e-6), 0, 1)
        wgt = wgt ** 1.5
        for ch in range(3):
            out[:, :, ch] += wgt * c[ch]
    out = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def add_stars(img, n, seed, bright=0.9):
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(img, "RGBA")
    xs = rng.integers(0, W, n)
    ys = rng.integers(0, H, n)
    rs = rng.random(n)
    for x, y, r in zip(xs, ys, rs):
        rad = 1 if r < 0.7 else (2 if r < 0.93 else 3)
        val = int(140 + 115 * r)
        col = (val, val, min(255, val + 20), int(255 * bright))
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col)
        if r > 0.96:  # cross sparkle on the brightest stars
            d.line([x - 7, y, x + 7, y], fill=(255, 255, 255, 160), width=1)
            d.line([x, y - 7, x, y + 7], fill=(255, 255, 255, 160), width=1)
    return img


def glow_disc(img, cx, cy, radius, color, alpha=170):
    """Soft radial glow on its own layer, composited back."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 24
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(alpha * (1 - i / steps) ** 2)
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  fill=color + (a,))
    layer = layer.filter(ImageFilter.GaussianBlur(18))
    img.alpha_composite(layer)
    return img


def draw_traveller(d, cx, base_y, scale, rim=(190, 160, 255)):
    """Hooded traveller silhouette: hood, shoulders, long cloak, staff."""
    s = scale
    # cloak: wide flowing robe
    cloak = [(cx - 52 * s, base_y), (cx - 78 * s, base_y - 300 * s),
             (cx - 58 * s, base_y - 430 * s), (cx - 26 * s, base_y - 470 * s),
             (cx + 26 * s, base_y - 470 * s), (cx + 58 * s, base_y - 430 * s),
             (cx + 78 * s, base_y - 300 * s), (cx + 52 * s, base_y)]
    d.polygon(cloak, fill=(8, 6, 18, 255))
    # hood: rounded peak
    d.ellipse([cx - 46 * s, base_y - 560 * s, cx + 46 * s, base_y - 452 * s],
              fill=(8, 6, 18, 255))
    d.polygon([(cx - 46 * s, base_y - 500 * s), (cx, base_y - 600 * s),
               (cx + 46 * s, base_y - 500 * s)], fill=(8, 6, 18, 255))
    # face shadow with two faint star-eyes
    d.ellipse([cx - 26 * s, base_y - 545 * s, cx + 26 * s, base_y - 490 * s],
              fill=(2, 1, 8, 255))
    d.ellipse([cx - 14 * s, base_y - 528 * s, cx - 6 * s, base_y - 520 * s],
              fill=(200, 220, 255, 255))
    d.ellipse([cx + 6 * s, base_y - 528 * s, cx + 14 * s, base_y - 520 * s],
              fill=(200, 220, 255, 255))
    # rim light on the cloak edge facing the light
    d.line([(cx + 52 * s, base_y - 20 * s), (cx + 76 * s, base_y - 300 * s),
            (cx + 56 * s, base_y - 428 * s)], fill=rim + (255,), width=5)
    d.arc([cx - 48 * s, base_y - 562 * s, cx + 48 * s, base_y - 450 * s],
          start=300, end=60, fill=rim + (255,), width=5)
    # staff with a glowing orb
    d.line([(cx + 92 * s, base_y), (cx + 92 * s, base_y - 520 * s)],
           fill=(30, 24, 48, 255), width=7)
    d.ellipse([cx + 74 * s, base_y - 556 * s, cx + 110 * s, base_y - 520 * s],
              fill=(150, 240, 255, 255))
    return d


def chrome_ring(d, cx, cy, rx, ry, width=14):
    """Chrome ellipse ring: bright top arc, darker bottom, with glow."""
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
              outline=(210, 215, 235, 255), width=width)
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=200, end=340,
          fill=(90, 95, 120, 255), width=width)
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=300, end=30,
          fill=(255, 255, 255, 255), width=width // 2)


def scene1():
    img = nebula_base(11, [(24, 8, 52), (88, 32, 140), (150, 70, 190),
                           (40, 16, 90)]).convert("RGBA")
    img = add_stars(img, 260, 101)
    img = glow_disc(img, 540, 700, 420, (150, 90, 255), 120)
    d = ImageDraw.Draw(img, "RGBA")
    chrome_ring(d, 540, 760, 380, 380, 16)
    chrome_ring(d, 540, 760, 300, 300, 6)
    # ground mist
    mist = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(mist)
    md.rectangle([0, 1500, W, H], fill=(30, 12, 60, 150))
    img.alpha_composite(mist.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img, "RGBA")
    draw_traveller(d, 540, 1560, 1.15)
    return img.convert("RGB")


def scene2():
    img = nebula_base(22, [(6, 6, 26), (20, 16, 60), (60, 30, 110),
                           (12, 10, 44)]).convert("RGBA")
    img = add_stars(img, 420, 202)
    img = glow_disc(img, 540, 420, 300, (120, 160, 255), 100)
    d = ImageDraw.Draw(img, "RGBA")
    # chrome pyramid: three facets
    apex = (540, 520)
    d.polygon([apex, (180, 1420), (540, 1420)], fill=(150, 155, 175, 255))
    d.polygon([apex, (540, 1420), (900, 1420)], fill=(70, 72, 95, 255))
    d.polygon([apex, (330, 1420), (540, 1420)], fill=(225, 230, 245, 255))
    # facet edge highlights
    d.line([apex, (540, 1420)], fill=(255, 255, 255, 255), width=4)
    d.line([apex, (180, 1420)], fill=(200, 205, 225, 255), width=3)
    d.line([apex, (900, 1420)], fill=(160, 165, 190, 255), width=3)
    # obelisk beside it
    d.polygon([(830, 1420), (830, 900), (880, 830), (930, 900), (930, 1420)],
              fill=(120, 125, 150, 255))
    d.polygon([(880, 830), (930, 900), (930, 1420), (880, 1420)],
              fill=(60, 62, 85, 255))
    # ground glow line
    d.line([(80, 1420), (1000, 1420)], fill=(170, 190, 255, 220), width=5)
    img = glow_disc(img, 540, 1420, 500, (90, 110, 220), 60)
    return img.convert("RGB")


def scene3():
    img = nebula_base(33, [(10, 20, 50), (20, 60, 110), (90, 40, 160),
                           (16, 24, 70)]).convert("RGBA")
    img = add_stars(img, 200, 303)
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = 540, 900
    img = glow_disc(img, cx, cy, 480, (80, 220, 255), 150)
    d = ImageDraw.Draw(img, "RGBA")
    for r, wdt, col in [(430, 10, (140, 230, 255, 255)),
                        (360, 5, (200, 240, 255, 255)),
                        (250, 8, (170, 120, 255, 255))]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=wdt)
    # radial rune ticks
    for k in range(24):
        ang = 2 * math.pi * k / 24
        r0, r1 = 380, 410 if k % 2 == 0 else 395
        x0, y0 = cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)
        x1, y1 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        d.line([(x0, y0), (x1, y1)], fill=(160, 220, 255, 255), width=5)
    # inner sigil: triangle + small runes
    tri = [(cx, cy - 190), (cx - 165, cy + 95), (cx + 165, cy + 95)]
    d.polygon(tri, outline=(190, 240, 255, 255), width=6)
    d.ellipse([cx - 90, cy - 90, cx + 90, cy + 90],
              outline=(220, 180, 255, 255), width=5)
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26],
              fill=(220, 240, 255, 255))
    # tiny glyph marks around the inner circle
    for k in range(8):
        ang = 2 * math.pi * k / 8 + 0.4
        x, y = cx + 150 * math.cos(ang), cy + 150 * math.sin(ang)
        d.line([(x - 12, y), (x + 12, y)], fill=(200, 230, 255, 255), width=4)
        d.line([(x, y - 12), (x, y + 12)], fill=(200, 230, 255, 255), width=4)
    return img.convert("RGB")


def scene4():
    img = nebula_base(44, [(30, 10, 60), (120, 50, 130), (60, 90, 160),
                           (20, 14, 55)]).convert("RGBA")
    img = add_stars(img, 300, 404)
    d = ImageDraw.Draw(img, "RGBA")
    # canyon walls: dark silhouettes left and right
    d.polygon([(0, 1920), (0, 700), (180, 950), (260, 1300), (220, 1920)],
              fill=(14, 8, 30, 255))
    d.polygon([(1080, 1920), (1080, 800), (920, 1000), (830, 1350),
               (880, 1920)], fill=(10, 6, 26, 255))
    # floating chrome shards
    rng = np.random.default_rng(505)
    for _ in range(9):
        x = int(rng.integers(300, 780))
        y = int(rng.integers(350, 1500))
        wdt = int(rng.integers(40, 130))
        hgt = int(rng.integers(90, 260))
        ang = rng.uniform(-0.6, 0.6)
        pts = [(-wdt / 2, -hgt / 2), (wdt / 2, -hgt / 2),
               (wdt / 2, hgt / 2), (-wdt / 2, hgt / 2)]
        ca, sa = math.cos(ang), math.sin(ang)
        rp = [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in pts]
        shade = int(rng.integers(120, 230))
        d.polygon(rp, fill=(shade, shade + 5, min(255, shade + 25), 255),
                  outline=(240, 245, 255, 255))
    img = glow_disc(img, 540, 500, 380, (200, 120, 255), 110)
    return img.convert("RGB")


def scene5():
    img = nebula_base(55, [(8, 8, 40), (40, 30, 110), (130, 70, 180),
                           (16, 12, 60)]).convert("RGBA")
    img = add_stars(img, 320, 606)
    cx, cy = 540, 620
    img = glow_disc(img, cx, cy, 420, (255, 240, 200), 170)
    d = ImageDraw.Draw(img, "RGBA")
    # light bridge: converging perspective lines to the star
    for x0 in (140, 340, 740, 940):
        d.line([(x0, 1920), (cx, cy)], fill=(200, 210, 255, 200), width=4)
    d.polygon([(300, 1920), (780, 1920), (cx + 40, cy), (cx - 40, cy)],
              fill=(90, 100, 170, 120))
    # bridge rungs
    for f in np.linspace(0.15, 0.95, 9):
        y = int(cy + (1920 - cy) * f)
        half = int(40 + (240 - 40) * f)
        d.line([(cx - half, y), (cx + half, y)],
               fill=(220, 225, 255, 220), width=4)
    # the bright star: cross + core
    d.line([(cx - 90, cy), (cx + 90, cy)], fill=(255, 250, 230, 255), width=5)
    d.line([(cx, cy - 90), (cx, cy + 90)], fill=(255, 250, 230, 255), width=5)
    d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42],
              fill=(255, 252, 240, 255))
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18],
              fill=(255, 255, 255, 255))
    # traveller walking the bridge, small, mid-distance
    draw_traveller(d, 540, 1560, 0.62, rim=(255, 230, 180))
    return img.convert("RGB")


def scene6():
    img = nebula_base(66, [(40, 14, 70), (170, 70, 130), (230, 140, 90),
                           (60, 24, 90)]).convert("RGBA")
    img = add_stars(img, 240, 707)
    img = glow_disc(img, 540, 1150, 700, (255, 170, 120), 130)
    d = ImageDraw.Draw(img, "RGBA")
    # dawn horizon glow band
    d.rectangle([0, 1180, W, 1320], fill=(255, 190, 130, 60))
    chrome_ring(d, 540, 700, 300, 300, 10)
    mist = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(mist)
    md.rectangle([0, 1520, W, H], fill=(50, 20, 60, 140))
    img.alpha_composite(mist.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img, "RGBA")
    draw_traveller(d, 540, 1580, 1.2, rim=(255, 200, 150))
    return img.convert("RGB")


SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]


def render_audio(path, duration=30.0, sr=44100):
    """Dreamy synth pad: slow-attack layered sine chords + high shimmer."""
    t = np.arange(int(duration * sr), dtype=np.float32) / sr
    # Cmaj9 -> Am9 -> Fmaj9 -> G, one chord per 7.5 s
    chords = [
        [130.81, 164.81, 196.00, 246.94, 293.66],  # C E G B D
        [110.00, 164.81, 196.00, 246.94, 261.63],  # A E G B C
        [87.31, 130.81, 174.61, 220.00, 261.63],   # F C F A C
        [98.00, 146.83, 196.00, 246.94, 293.66],   # G D G B D
    ]
    chord_len = duration / len(chords)
    sig = np.zeros_like(t)
    for ci, chord in enumerate(chords):
        start = int(ci * chord_len * sr)
        end = int(min((ci + 1) * chord_len, duration) * sr)
        seg = t[start:end]
        local = seg - seg[0]
        # slow attack (2.5 s) and gentle release into the next chord
        env = np.clip(local / 2.5, 0, 1) ** 1.5
        env *= np.clip((chord_len - local) / 1.2, 0, 1) ** 0.5 + 0.15
        env = np.clip(env, 0, 1)
        for fi, f in enumerate(chord):
            amp = 0.16 if fi < 3 else 0.10
            sig[start:end] += amp * env * np.sin(2 * np.pi * f * seg)
            # soft detuned shimmer an octave up
            sig[start:end] += 0.03 * env * np.sin(
                2 * np.pi * f * 2.003 * seg + 0.4 * fi)
    # high shimmer: slow beating sine cluster
    sig += 0.02 * np.sin(2 * np.pi * 1174.66 * t) * (0.5 + 0.5 * np.sin(
        2 * np.pi * 0.07 * t))
    sig += 0.015 * np.sin(2 * np.pi * 1760.0 * t + 1.0) * (0.5 + 0.5 * np.sin(
        2 * np.pi * 0.11 * t + 2.0))
    # overall fade in/out
    fade = np.ones_like(t)
    fade[: sr * 2] = np.linspace(0, 1, sr * 2)
    fade[-sr * 2:] = np.linspace(1, 0, sr * 2)
    sig = sig * fade
    sig = np.clip(sig, -0.95, 0.95)
    stereo = np.stack([sig, sig], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


def run(cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=OUT)


def main():
    frames = []
    for i, fn in enumerate(SCENES):
        p = os.path.join(OUT, f"scene-{i}.png")
        fn().save(p)
        frames.append(p)
        print("scene", i, "->", p)
    audio = os.path.join(OUT, "pad.wav")
    render_audio(audio)
    print("audio ->", audio)

    # Each segment 175 frames (5.833 s @30fps); 1 s (30 f) xfade each join:
    # total = 6*175 - 5*30 = 900 frames = 30.0 s.
    seg_inputs, filt = [], []
    for i, p in enumerate(frames):
        seg_inputs += ["-i", p]  # single still; zoompan emits d=175 frames
        filt.append(
            f"[{i}:v]scale=2160:3840,zoompan=z='min(zoom+0.00045,1.08)':"
            f"d=175:s=1080x1920:fps=30,format=yuv420p[v{i}]")
    chain = "[v0]"
    for i in range(1, 6):
        off = 4.833 + (i - 1) * 4.833
        filt.append(f"{chain}[v{i}]xfade=transition=fade:duration=1:"
                    f"offset={off:.3f}[x{i}]")
        chain = f"[x{i}]"
    filt.append(f"{chain}format=yuv420p[vout]")
    filtergraph = ";".join(filt)
    out = os.path.join(OUT, "video.mp4")
    run(["ffmpeg", "-v", "error", "-y", *seg_inputs, "-i", audio,
         "-filter_complex", filtergraph,
         "-map", "[vout]", "-map", "6:a",
         "-c:v", "libx264", "-crf", "27", "-preset", "medium",
         "-c:a", "aac", "-b:a", "128k", "-shortest", out])
    print("video ->", out)


if __name__ == "__main__":
    main()
