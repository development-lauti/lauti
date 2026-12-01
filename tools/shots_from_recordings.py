#!/usr/bin/env python3
"""Takes the website screenshots from the app's journey recordings.

The journey videos (../lauti, docs/VIDEOS.md) record the real app per
language into video/recordings/<journey>/<lang>/clip.mp4 (phone 2 of a
two-phone journey: clip_b.mp4), with marks.json giving each step's time in
seconds. Every shot below is one frame: a mark plus an offset.

Usage: tools/shots_from_recordings.py OUT_DIR [lang ...]
       [--recordings ../lauti/video/recordings]
Writes OUT_DIR/<lang>/<shot>.png; then run tools/make_storyboards.py OUT_DIR.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# shot: (journey, clip, mark, seconds after the mark)
SHOTS = {
    # kids_mode: a new user sets up two cards and starts Kids Mode
    "cards-empty": ("kids_mode", "clip", "empty", 1.0),
    "playlist": ("kids_mode", "clip", "back_a", -1.5),
    "password-saved": ("kids_mode", "clip", "code_saved", 1.5),
    "kiosk-on": ("kids_mode", "clip", "kiosk", 3.0),
    "kids-nfc": ("kids_mode", "clip", "kids_black", 3.0),
    # kids_controls: audio buttons, then the card list
    "panel-buttons": ("kids_controls", "clip", "set_volume", 2.5),
    "kids-buttons": ("kids_controls", "clip", "pause", 1.0),
    "panel-list": ("kids_controls", "clip", "pick_list", 2.0),
    "kids-list": ("kids_controls", "clip", "kids_list", 1.5),
    "kids-list-playing": ("kids_controls", "clip", "pick_second", 3.0),
    # own_audio: music server, then three sources on one card
    "music-server": ("own_audio", "clip", "keep_songs", 3.0),
    "add-media": ("own_audio", "clip", "pick_server", -0.2),
    "playlist-sources": ("own_audio", "clip", "reorder", 3.0),
    # several_phones: phone 1 (clip) and phone 2 (clip_b) on one timeline
    "couple-sheet": ("several_phones", "clip", "copy_code", -0.5),
    "join": ("several_phones", "clip_b", "paste", 2.0),
    "allow": ("several_phones", "clip", "allow", -0.5),
    "synced": ("several_phones", "clip_b", "synced", 2.0),
}


def mark_time(rec, journey, clip, lang, mark):
    marks_file = rec / journey / lang / ("marks_b.json" if clip == "clip_b" else "marks.json")
    marks = json.loads(marks_file.read_text())["marks"]
    if mark not in marks:
        sys.exit(f"{marks_file}: no mark {mark!r}; re-record {journey} ({lang})")
    return marks[mark]["t"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("langs", nargs="*", default=["en", "de", "es", "fr"])
    ap.add_argument("--recordings", default=str(ROOT.parent / "lauti" / "video" / "recordings"))
    args = ap.parse_args()
    rec = Path(args.recordings)
    for lang in args.langs:
        out = Path(args.out) / lang
        out.mkdir(parents=True, exist_ok=True)
        for name, (journey, clip, mark, offset) in SHOTS.items():
            video = rec / journey / lang / f"{clip}.mp4"
            if not video.exists():
                sys.exit(f"Missing {video}: LAUTI_VIDEO_LANG={lang} scripts/record_journey.sh {journey}")
            t = max(0.0, mark_time(rec, journey, clip, lang, mark) + offset)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video),
                            "-frames:v", "1", str(out / f"{name}.png")], check=True)
        print(f"{out}: {len(SHOTS)} shots")


if __name__ == "__main__":
    main()
