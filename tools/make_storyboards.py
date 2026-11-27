#!/usr/bin/env python3
"""Builds the landscape storyboards in site/assets/shots/{lang}/ from raw
1080x2340 screenshots (see WORKLIST.md, "Screenshots").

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
    "little-kids": (["kids-mode-panel", "kids-nfc", "kids-buttons"], "set-bedtime"),
    "lock": (["password-settings", "kids-default-lock"], "set-bedtime"),
    "older-kids": (["set-big-kids", "kids-list", "kids-list-playing"], "kids-list-playing"),
    "several-phones": (["set-menu", "couple-sheet", "sets-add"], "set-bedtime"),
    "own-audio": (["add-media", "playlist", "music-server"], "playlist"),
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
                if (w, h) != (1080, 2340):
                    sys.exit(f"{f} is {w}x{h}, expected 1080x2340 portrait")
            subprocess.run([sys.executable, str(COMPOSE), str(out / f"{name}.webp"), *map(str, files),
                            "--bg", str(src / f"{bg}.png")], check=True)


if __name__ == "__main__":
    main()
