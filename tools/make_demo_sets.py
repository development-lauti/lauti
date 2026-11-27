#!/usr/bin/env python3
"""Builds demo .lauti sets for the website screenshots.

Everything is original: covers are drawn here with PIL (no text, no logos),
audio is a few seconds of silence (ffmpeg) with the cover embedded, so the app
shows it like a real album cover.

Usage: make_demo_sets.py OUT_DIR
Writes OUT_DIR/{en,de}/<set>.lauti and OUT_DIR/covers/*.png.
"""
import json
import math
import random
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = 600  # cover size in px


def gradient(top, bottom):
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        t = y / (S - 1)
        d.line([(0, y), (S, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return img


def stars(d, n, seed, area=(0, 0, S, S * 0.6), color=(255, 248, 220)):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = area
    for _ in range(n):
        x, y, r = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(2, 6)
        d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def moon(d, cx, cy, r, sky):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 236, 170))
    d.ellipse([cx - r + r * 0.55, cy - r - r * 0.15, cx + r + r * 0.55, cy + r - r * 0.15], fill=sky)


def hills(d, base, color, amp=40, phase=0.0):
    pts = [(0, S)]
    for x in range(0, S + 1, 10):
        pts.append((x, base + amp * math.sin(x / 90 + phase)))
    pts.append((S, S))
    d.polygon(pts, fill=color)


def waves(d, base, color, amp=18, n=4, step=38):
    for i in range(n):
        y0 = base + i * step
        pts = [(0, S)] + [(x, y0 + amp * math.sin(x / 40 + i)) for x in range(0, S + 1, 6)] + [(S, S)]
        c = tuple(max(0, v - i * 18) for v in color)
        d.polygon(pts, fill=c)


def bear(d, cx, cy, r, fur=(150, 96, 60), snout=(222, 184, 140)):
    for ex in (-0.7, 0.7):
        d.ellipse([cx + ex * r - r * 0.35, cy - r * 0.95, cx + ex * r + r * 0.35, cy - r * 0.25], fill=fur)
    d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.9], fill=fur)
    d.ellipse([cx - r * 0.42, cy + r * 0.05, cx + r * 0.42, cy + r * 0.65], fill=snout)
    d.ellipse([cx - r * 0.12, cy + r * 0.12, cx + r * 0.12, cy + r * 0.3], fill=(50, 30, 20))
    for ex in (-0.38, 0.38):  # sleepy closed eyes
        d.arc([cx + ex * r - r * 0.16, cy - r * 0.25, cx + ex * r + r * 0.16, cy - r * 0.02], 20, 160, fill=(50, 30, 20), width=6)


def owl(d, cx, cy, r):
    body = (120, 90, 150)
    d.ellipse([cx - r, cy - r, cx + r, cy + r * 1.2], fill=body)
    d.polygon([(cx - r * 0.9, cy - r * 0.6), (cx - r * 0.6, cy - r * 1.2), (cx - r * 0.3, cy - r * 0.8)], fill=body)
    d.polygon([(cx + r * 0.9, cy - r * 0.6), (cx + r * 0.6, cy - r * 1.2), (cx + r * 0.3, cy - r * 0.8)], fill=body)
    for ex in (-0.42, 0.42):
        d.ellipse([cx + ex * r - r * 0.33, cy - r * 0.55, cx + ex * r + r * 0.33, cy + r * 0.1], fill=(250, 240, 210))
        d.ellipse([cx + ex * r - r * 0.12, cy - r * 0.34, cx + ex * r + r * 0.12, cy - r * 0.1], fill=(40, 30, 50))
    d.polygon([(cx - r * 0.12, cy + r * 0.1), (cx + r * 0.12, cy + r * 0.1), (cx, cy + r * 0.35)], fill=(245, 170, 60))
    d.ellipse([cx - r * 0.55, cy + r * 0.35, cx + r * 0.55, cy + r * 1.1], fill=(170, 140, 200))


def rocket(d, cx, cy, h):
    w = h * 0.32
    d.polygon([(cx - w, cy + h * 0.35), (cx - w * 1.9, cy + h * 0.6), (cx - w, cy + h * 0.05)], fill=(230, 70, 70))
    d.polygon([(cx + w, cy + h * 0.35), (cx + w * 1.9, cy + h * 0.6), (cx + w, cy + h * 0.05)], fill=(230, 70, 70))
    d.rounded_rectangle([cx - w, cy - h * 0.3, cx + w, cy + h * 0.5], radius=w * 0.6, fill=(240, 240, 245))
    d.polygon([(cx - w, cy - h * 0.2), (cx + w, cy - h * 0.2), (cx, cy - h * 0.7)], fill=(230, 70, 70))
    d.ellipse([cx - w * 0.5, cy - h * 0.08, cx + w * 0.5, cy + h * 0.15], fill=(90, 170, 230), outline=(60, 60, 80), width=6)
    d.polygon([(cx - w * 0.6, cy + h * 0.5), (cx + w * 0.6, cy + h * 0.5), (cx, cy + h * 0.85)], fill=(255, 190, 60))


def train(d, y):
    colors = [(220, 60, 60), (60, 140, 220), (250, 190, 50)]
    x = 60
    for i, c in enumerate(colors):
        w = 170 if i == 0 else 140
        d.rounded_rectangle([x, y - 110, x + w, y], radius=14, fill=c)
        if i == 0:
            d.rectangle([x + 20, y - 170, x + 70, y - 110], fill=c)
            d.rounded_rectangle([x + 95, y - 90, x + 150, y - 45], radius=8, fill=(230, 245, 255))
        else:
            d.rounded_rectangle([x + 22, y - 90, x + w - 22, y - 50], radius=8, fill=(230, 245, 255))
        for wx in (x + 35, x + w - 35):
            d.ellipse([wx - 24, y - 20, wx + 24, y + 28], fill=(50, 50, 60))
            d.ellipse([wx - 9, y - 5, wx + 9, y + 13], fill=(200, 200, 210))
        x += w + 12


def dino(d, x, y, s, c=(90, 170, 100)):
    d.ellipse([x, y, x + s * 1.6, y + s], fill=c)
    d.polygon([(x + s * 1.4, y + s * 0.3), (x + s * 1.9, y - s * 0.6), (x + s * 2.1, y - s * 0.55), (x + s * 1.7, y + s * 0.5)], fill=c)
    d.ellipse([x + s * 1.75, y - s * 0.85, x + s * 2.35, y - s * 0.4], fill=c)
    d.polygon([(x + s * 0.1, y + s * 0.5), (x - s * 0.9, y + s * 0.2), (x + s * 0.2, y + s * 0.8)], fill=c)
    for lx in (0.3, 1.1):
        d.rectangle([x + s * lx, y + s * 0.8, x + s * (lx + 0.22), y + s * 1.35], fill=c)
    d.ellipse([x + s * 2.05, y - s * 0.72, x + s * 2.15, y - s * 0.62], fill=(30, 30, 30))
    for i in range(5):
        px = x + s * (0.2 + i * 0.28)
        d.polygon([(px, y + s * 0.08), (px + s * 0.12, y - s * 0.22), (px + s * 0.24, y + s * 0.05)], fill=(240, 200, 60))


def planet(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 150, 80))
    d.ellipse([cx - r * 0.5, cy - r * 0.6, cx - r * 0.1, cy - r * 0.2], fill=(220, 120, 60))
    d.arc([cx - r * 1.7, cy - r * 0.45, cx + r * 1.7, cy + r * 0.45], 200, 340, fill=(250, 220, 150), width=12)
    d.arc([cx - r * 1.7, cy - r * 0.45, cx + r * 1.7, cy + r * 0.45], -10, 190, fill=(250, 220, 150), width=12)


def palm_island(d):
    d.ellipse([90, 400, 510, 520], fill=(240, 215, 150))
    d.line([(300, 450), (320, 250)], fill=(130, 90, 50), width=22)
    for ang in (-150, -110, -60, -20, 20):
        a = math.radians(ang)
        d.line([(320, 250), (320 + 130 * math.cos(a), 250 + 70 * math.sin(a) + 40)], fill=(60, 150, 80), width=20)


def drum(d, cx, cy, r):
    d.rectangle([cx - r, cy - r * 0.2, cx + r, cy + r * 0.9], fill=(200, 70, 50))
    d.ellipse([cx - r, cy + r * 0.6, cx + r, cy + r * 1.2], fill=(200, 70, 50))
    for i in range(7):
        x = cx - r + i * r / 3
        d.line([(x, cy), (x + r / 6, cy + r * 0.9)], fill=(250, 220, 150), width=6)
    d.ellipse([cx - r, cy - r * 0.5, cx + r, cy + r * 0.1], fill=(245, 230, 200), outline=(150, 50, 40), width=8)
    d.line([(cx - r * 0.2, cy - r * 0.3), (cx - r * 0.9, cy - r * 1.3)], fill=(120, 80, 40), width=12)
    d.line([(cx + r * 0.2, cy - r * 0.3), (cx + r * 0.9, cy - r * 1.3)], fill=(120, 80, 40), width=12)


def robot(d, cx, cy, s):
    d.line([(cx, cy - s * 1.1), (cx, cy - s * 0.75)], fill=(90, 90, 100), width=8)
    d.ellipse([cx - 16, cy - s * 1.1 - 16, cx + 16, cy - s * 1.1 + 16], fill=(240, 80, 80))
    d.rounded_rectangle([cx - s * 0.7, cy - s * 0.75, cx + s * 0.7, cy + s * 0.1], radius=24, fill=(170, 190, 210))
    for ex in (-0.3, 0.3):
        d.ellipse([cx + ex * s - 26, cy - s * 0.45 - 26, cx + ex * s + 26, cy - s * 0.45 + 26], fill=(60, 220, 230))
    d.rounded_rectangle([cx - s * 0.3, cy - s * 0.18, cx + s * 0.3, cy - s * 0.08], radius=6, fill=(70, 80, 100))
    d.rounded_rectangle([cx - s * 0.85, cy + s * 0.2, cx + s * 0.85, cy + s * 1.2], radius=30, fill=(150, 170, 195))
    d.ellipse([cx - 30, cy + s * 0.5, cx + 30, cy + s * 0.5 + 60], fill=(250, 200, 70))


def fish(d, cx, cy, s, c):
    d.ellipse([cx - s, cy - s * 0.55, cx + s, cy + s * 0.55], fill=c)
    d.polygon([(cx + s * 0.8, cy), (cx + s * 1.5, cy - s * 0.5), (cx + s * 1.5, cy + s * 0.5)], fill=c)
    d.ellipse([cx - s * 0.6, cy - s * 0.2, cx - s * 0.4, cy], fill=(30, 30, 40))


def sun(d, cx, cy, r):
    for i in range(12):
        a = math.radians(i * 30)
        d.line([(cx + r * 1.2 * math.cos(a), cy + r * 1.2 * math.sin(a)), (cx + r * 1.6 * math.cos(a), cy + r * 1.6 * math.sin(a))], fill=(255, 200, 60), width=12)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 210, 70))


def mic(d, cx, cy, s):
    d.rounded_rectangle([cx - s * 0.35, cy - s, cx + s * 0.35, cy + s * 0.2], radius=s * 0.35, fill=(240, 240, 245))
    d.arc([cx - s * 0.6, cy - s * 0.5, cx + s * 0.6, cy + s * 0.55], 0, 180, fill=(240, 240, 245), width=14)
    d.line([(cx, cy + s * 0.55), (cx, cy + s * 0.9)], fill=(240, 240, 245), width=14)
    d.line([(cx - s * 0.35, cy + s * 0.9), (cx + s * 0.35, cy + s * 0.9)], fill=(240, 240, 245), width=14)


def cover(kind):
    if kind == "moonbear":
        sky = (40, 50, 110)
        img = gradient(sky, (90, 80, 160)); d = ImageDraw.Draw(img)
        stars(d, 40, 1); moon(d, 440, 140, 80, sky); hills(d, 470, (50, 70, 120)); bear(d, 260, 380, 120)
    elif kind == "sleepysea":
        sky = (30, 60, 110)
        img = gradient(sky, (70, 120, 170)); d = ImageDraw.Draw(img)
        stars(d, 30, 2); moon(d, 150, 150, 70, sky); waves(d, 340, (40, 110, 170), n=6, step=45)
    elif kind == "starry":
        img = gradient((20, 20, 60), (70, 40, 120)); d = ImageDraw.Draw(img)
        stars(d, 120, 3, area=(0, 0, S, S)); hills(d, 500, (30, 30, 70), amp=25)
    elif kind == "owl":
        sky = (60, 40, 100)
        img = gradient(sky, (120, 80, 140)); d = ImageDraw.Draw(img)
        stars(d, 30, 4); d.rectangle([0, 470, S, 500], fill=(90, 60, 40)); owl(d, 300, 330, 130)
    elif kind == "rocket":
        img = gradient((15, 25, 70), (60, 40, 120)); d = ImageDraw.Draw(img)
        stars(d, 80, 5, area=(0, 0, S, S)); rocket(d, 300, 290, 330)
    elif kind == "train":
        img = gradient((140, 200, 240), (230, 245, 255)); d = ImageDraw.Draw(img)
        sun(d, 470, 120, 50); hills(d, 420, (110, 190, 110), amp=30)
        d.rectangle([0, 470, S, 490], fill=(120, 100, 80)); train(d, 470)
    elif kind == "dino":
        img = gradient((250, 220, 150), (240, 170, 110)); d = ImageDraw.Draw(img)
        sun(d, 460, 130, 55); hills(d, 470, (200, 140, 90), amp=20); dino(d, 140, 330, 130)
    elif kind == "planet":
        img = gradient((10, 15, 50), (40, 20, 80)); d = ImageDraw.Draw(img)
        stars(d, 100, 6, area=(0, 0, S, S)); planet(d, 300, 300, 130)
    elif kind == "jungle":
        img = gradient((60, 140, 80), (30, 90, 50)); d = ImageDraw.Draw(img)
        rnd = random.Random(7)
        for _ in range(25):
            x, y = rnd.uniform(0, S), rnd.uniform(0, S)
            d.ellipse([x - 60, y - 25, x + 60, y + 25], fill=(40 + rnd.randint(0, 40), 120 + rnd.randint(0, 60), 60))
        drum(d, 300, 330, 140)
    elif kind == "island":
        img = gradient((120, 200, 240), (200, 235, 250)); d = ImageDraw.Draw(img)
        sun(d, 120, 110, 45); waves(d, 450, (40, 140, 190), n=3, step=40); palm_island(d)
        d.ellipse([400, 300, 440, 340], fill=(230, 80, 60))
    elif kind == "robot":
        img = gradient((240, 220, 160), (230, 180, 120)); d = ImageDraw.Draw(img)
        for i in range(0, S, 60):
            d.line([(i, 0), (i, S)], fill=(225, 200, 140), width=3)
        robot(d, 300, 290, 170)
    elif kind == "ocean":
        img = gradient((40, 140, 200), (10, 50, 110)); d = ImageDraw.Draw(img)
        fish(d, 220, 220, 80, (250, 150, 60)); fish(d, 400, 360, 60, (250, 220, 80)); fish(d, 200, 450, 50, (240, 110, 150))
        rnd = random.Random(8)
        for _ in range(14):
            x, y, r = rnd.uniform(0, S), rnd.uniform(0, S), rnd.uniform(5, 14)
            d.ellipse([x - r, y - r, x + r, y + r], outline=(200, 240, 255), width=3)
    elif kind == "mic":
        img = gradient((230, 90, 110), (150, 60, 140)); d = ImageDraw.Draw(img)
        mic(d, 300, 300, 170)
    else:
        raise ValueError(kind)
    return img.filter(ImageFilter.SMOOTH)


# Sets: (file name, set title, kidsModeControls, maxVolume, cards)
# card: (cover kind, playlist name, [track titles], sort) ; cover None + "record" = Recorder card
SETS = {
    "en": [
        ("bedtime", "Bedtime", "none", 0.4, [
            ("moonbear", "Moon Bear Lullabies", ["Sleepy Bear", "Honey Dreams", "Night Night"], "inOrder"),
            ("sleepysea", "The Sleepy Sea", ["Little Boat", "Moonlit Waves"], "inOrder"),
            ("starry", "Starry Night Stories", ["The Wishing Star", "Comet Tale", "Sky Lantern"], "shuffle"),
            ("owl", "Owl Says Goodnight", ["Goodnight, Forest"], "inOrder"),
        ]),
        ("car-trips", "Car trips", "buttons", 0.6, [
            ("rocket", "Rocket Ride", ["Countdown", "Moon Landing"], "inOrder"),
            ("train", "Train Songs", ["All Aboard", "Over the Bridge", "Tunnel Echo"], "shuffle"),
            ("dino", "Dino Detectives", ["The Missing Egg", "Footprints"], "inOrder"),
        ]),
        ("big-kids", "Big kids", "list", 0.7, [
            ("planet", "Space Explorers", ["Ring World", "Red Planet", "Star Map"], "inOrder"),
            ("jungle", "Jungle Drums", ["Rain Rhythm", "Parrot Party"], "shuffle"),
            ("island", "Mystery Island", ["The Map", "The Cave", "The Treasure"], "inOrder"),
            ("robot", "Robot Workshop", ["Bolt and Gear"], "inOrder"),
            ("ocean", "Ocean Facts", ["Deep Blue", "Coral City"], "inOrder"),
            (None, "Message from Grandma", [], "record"),
        ]),
    ],
    "de": [
        ("bedtime", "Gute Nacht", "none", 0.4, [
            ("moonbear", "Mondbär-Schlaflieder", ["Müder Bär", "Honigträume", "Gute Nacht"], "inOrder"),
            ("sleepysea", "Das müde Meer", ["Kleines Boot", "Mondwellen"], "inOrder"),
            ("starry", "Sternennacht-Geschichten", ["Der Wunschstern", "Kometenmärchen", "Himmelslaterne"], "shuffle"),
            ("owl", "Die Eule sagt Gute Nacht", ["Gute Nacht, Wald"], "inOrder"),
        ]),
        ("car-trips", "Autofahrt", "buttons", 0.6, [
            ("rocket", "Raketenflug", ["Countdown", "Mondlandung"], "inOrder"),
            ("train", "Eisenbahnlieder", ["Alle einsteigen", "Über die Brücke", "Tunnelecho"], "shuffle"),
            ("dino", "Dino-Detektive", ["Das verschwundene Ei", "Fußspuren"], "inOrder"),
        ]),
        ("big-kids", "Große Kinder", "list", 0.7, [
            ("planet", "Weltraumforscher", ["Ringplanet", "Roter Planet", "Sternkarte"], "inOrder"),
            ("jungle", "Dschungeltrommeln", ["Regenrhythmus", "Papageienparty"], "shuffle"),
            ("island", "Die geheimnisvolle Insel", ["Die Karte", "Die Höhle", "Der Schatz"], "inOrder"),
            ("robot", "Roboterwerkstatt", ["Bolzen und Zahnrad"], "inOrder"),
            ("ocean", "Meereswissen", ["Tiefblau", "Korallenstadt"], "inOrder"),
            (None, "Nachricht von Oma", [], "record"),
        ]),
    ],
}


def mp3(path, title, album, cover_png, seconds=8):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "lavfi", "-t", str(seconds), "-i", "anullsrc=r=44100:cl=mono",
         "-i", str(cover_png),
         "-map", "0:a", "-map", "1:v", "-c:a", "libmp3lame", "-b:a", "32k",
         "-c:v", "mjpeg", "-disposition:v", "attached_pic", "-id3v2_version", "3",
         "-metadata", f"title={title}", "-metadata", f"album={album}", "-metadata", "artist=Lauti demo",
         "-metadata:s:v", "comment=Cover (front)",
         str(path)],
        check=True)


def main(out):
    out = Path(out)
    covers = out / "covers"
    covers.mkdir(parents=True, exist_ok=True)
    kinds = {c[0] for sets in SETS.values() for s in sets for c in s[4] if c[0]}
    for k in sorted(kinds):
        cover(k).save(covers / f"{k}.png")
    for lang, sets in SETS.items():
        (out / lang).mkdir(exist_ok=True)
        uid = 0x04A1_0000 + (0 if lang == "en" else 0x100)
        for slug, title, controls, vol, cards in sets:
            tmp = out / "tmp" / lang / slug
            tmp.mkdir(parents=True, exist_ok=True)
            manifest = {"version": 1, "setId": title, "isAudioControlEnabled": controls != "none",
                        "kidsModeControls": controls, "maxVolume": vol, "cards": []}
            files = []
            mid = 1
            for ci, (kind, name, tracks, sort) in enumerate(cards):
                uid += 1
                card_id = ":".join(f"{b:02x}" for b in (uid.to_bytes(4, "big") + bytes([0x5c, 0x80, ci])))
                media = []
                if sort == "record":
                    media.append({"position": 0, "type": "record", "name": "rec", "durationInSeconds": 0.0,
                                  "rssOption": "none", "url": ""})
                    sort = "inOrder"
                for ti, t in enumerate(tracks):
                    fn = f"{lang}-{slug}-{mid:03d}.mp3"  # unique: the importer flattens names into one folder
                    mp3(tmp / fn, t, name, covers / f"{kind}.png")
                    zp = f"audio/{mid}_{fn}"
                    files.append((tmp / fn, zp))
                    media.append({"position": ti, "type": "local", "name": t, "durationInSeconds": 8.0,
                                  "rssOption": "none", "filename": zp})
                    mid += 1
                manifest["cards"].append({
                    "cardId": card_id, "isVirtual": False,
                    "lastAttached": f"2026-11-{20 + ci:02d}T19:{10 + ci:02d}:00.000",
                    "attachCounter": [12, 7, 23, 3, 9, 15][ci % 6],
                    "playlist": {"name": name, "sort": sort, "media": media}})
            with zipfile.ZipFile(out / lang / f"{slug}.lauti", "w", zipfile.ZIP_DEFLATED) as z:
                for src, zp in files:
                    z.write(src, zp)
                z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
            print(out / lang / f"{slug}.lauti")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "demo")
