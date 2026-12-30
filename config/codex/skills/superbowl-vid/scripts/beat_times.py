#!/usr/bin/env python3
"""beat_times.py <film.json> [--out beats.json] [--target SECONDS]

Reads the film description the composition renders from and prints where every part starts and how long the film
is, so the length is known before anything is rendered or paid for. With --out it also writes the beat list that
audio_check.py (--beats) and frame_sheets.sh read, so the checks can never drift from the picture.

A part's "sound" in film.json says what the audio check should expect there: "music+natural" (the default for the
opening and the beats), "music" (the default for the end card), "natural" or "silence".
--target prints how many frames are left over or missing against a length in seconds (45, say).
"""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film")
    ap.add_argument("--out")
    ap.add_argument("--target", type=float)
    a = ap.parse_args()
    film = json.load(open(a.film))
    fps = film.get("fps", 24)
    parts = []
    if film.get("opening"):
        parts.append(("open", film["opening"]["frames"], film["opening"].get("sound", "music+natural"), "opening"))
    for b in film.get("beats", []):
        parts.append((b["id"], b["frames"], b.get("sound", "music+natural"), " ".join(b.get("title", []))))
    if film.get("end"):
        parts.append(("end", film["end"]["frames"], film["end"].get("sound", "music"), "end card"))

    out, frame = [], 0
    print(f"{'start':>8s} {'frame':>6s} {'frames':>6s} {'secs':>5s}  part")
    for name, frames, expect, label in parts:
        start, end = frame / fps, (frame + frames) / fps
        print(f"{start:7.3f}s {frame:6d} {frames:6d} {frames / fps:5.2f}  {name:<10s} {label}")
        out.append({"name": name, "start": round(start, 3), "end": round(end, 3), "expect": expect,
                    "first_frame": frame, "frames": frames})
        frame += frames
    print(f"total: {frame} frames at {fps} a second = {frame / fps:.3f} s")
    if a.target is not None:
        want = round(a.target * fps)
        d = frame - want
        print(f"target {a.target:g} s = {want} frames: " + ("exact" if d == 0 else f"{abs(d)} frame(s) {'over' if d > 0 else 'short'}"))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print(f"written: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
