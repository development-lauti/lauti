#!/usr/bin/env python3
"""Composes portrait phone screenshots into one landscape storyboard image.

The background is the blurred, darkened first (or --bg) screenshot; each shot
sits in a simple rounded phone frame with a soft shadow, at its original
19.5:9 portrait aspect.

Usage: compose_shots.py OUT.webp SHOT1.png [SHOT2.png ...] [--bg SHOT.png]
       [--width 1600] [--ratio 2.0]
"""
import argparse

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance


def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def background(src, w, h):
    img = Image.open(src).convert("RGB")
    # cover-crop to w:h, then blur and darken
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((int(sw * scale) + 1, int(sh * scale) + 1))
    x, y = (img.width - w) // 2, (img.height - h) // 3
    img = img.crop((x, y, x + w, y + h))
    img = img.filter(ImageFilter.GaussianBlur(radius=w / 40))
    img = ImageEnhance.Brightness(img).enhance(0.55)
    return ImageEnhance.Color(img).enhance(1.3)


def phone(src, height):
    shot = Image.open(src).convert("RGB")
    sw = round(shot.width * height / shot.height)
    shot = shot.resize((sw, height), Image.LANCZOS)
    bezel = max(6, height // 70)
    radius = height // 18
    fw, fh = sw + 2 * bezel, height + 2 * bezel
    frame = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    body = Image.new("RGBA", (fw, fh), (24, 24, 28, 255))
    frame.paste(body, (0, 0), rounded_mask((fw, fh), radius + bezel))
    frame.paste(shot, (bezel, bezel), rounded_mask((sw, height), radius))
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("shots", nargs="+")
    ap.add_argument("--bg")
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--ratio", type=float, default=2.0, help="width / height")
    a = ap.parse_args()

    W = a.width
    H = round(W / a.ratio)
    canvas = background(a.bg or a.shots[0], W, H).convert("RGBA")
    ph = round(H * 0.86)
    phones = [phone(s, ph) for s in a.shots]
    gap = round(W * 0.035)
    total = sum(p.width for p in phones) + gap * (len(phones) - 1)
    x = (W - total) // 2
    y = (H - phones[0].height) // 2
    for p in phones:
        shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sm = rounded_mask(p.size, p.height // 16).point(lambda v: v * 0.55)
        shadow.paste((0, 0, 0, 255), (x + 6, y + 14), sm)
        shadow = shadow.filter(ImageFilter.GaussianBlur(16))
        canvas = Image.alpha_composite(canvas, shadow)
        canvas.paste(p, (x, y), p)
        x += p.width + gap
    canvas.convert("RGB").save(a.out, quality=82, method=6)
    print(a.out, canvas.size)


if __name__ == "__main__":
    main()
