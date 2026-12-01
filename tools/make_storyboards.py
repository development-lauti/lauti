#!/usr/bin/env python3
"""Builds the landscape storyboards in site/assets/shots/{lang}/ from
portrait phone screenshots, taken from the app's journey recordings by
tools/shots_from_recordings.py (see WORKLIST.md, "How to rebuild").

Usage: tools/make_storyboards.py SHOTS_DIR [lang ...]
SHOTS_DIR holds {lang}/<shot>.png. Languages without own shots use English.
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
COMPOSE = ROOT / "tools" / "compose_shots.py"

# storyboard: (shots left to right, background shot)
BOARDS = {
    "flow": (["cards-empty", "playlist", "kids-nfc"], "playlist"),
    "little-kids": (["panel-buttons", "kids-nfc", "kids-buttons"], "panel-buttons"),
    "lock": (["password-saved", "kiosk-on"], "kiosk-on"),
    "older-kids": (["panel-list", "kids-list", "kids-list-playing"], "kids-list-playing"),
    "several-phones": (["couple-sheet", "join", "allow", "synced"], "synced"),
    "own-audio": (["music-server", "add-media", "playlist-sources"], "playlist-sources"),
}


def main():
    shots = Path(sys.argv[1])
    langs = sys.argv[2:] or ["en", "de", "es", "fr"]
    for lang in langs:
        src = shots / lang if (shots / lang).is_dir() else shots / "en"
        out = ROOT / "site" / "assets" / "shots" / lang
        out.mkdir(parents=True, exist_ok=True)
        for name, (seq, bg) in BOARDS.items():
            files = [src / f"{s}.png" for s in seq]
            for f in files:
                w, h = Image.open(f).size
                if h < 2 * w:
                    sys.exit(f"{f} is {w}x{h}, expected a portrait phone screenshot")
            subprocess.run([sys.executable, str(COMPOSE), str(out / f"{name}.webp"), *map(str, files),
                            "--bg", str(src / f"{bg}.png")], check=True)


if __name__ == "__main__":
    main()
