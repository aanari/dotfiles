#!/usr/bin/env python3
"""stem_gate.py <media file> [--role stem|bed] [--from SECONDS] [--len SECONDS] [--allow class,class] [--save FILE]

The gate a sound must pass before it goes into the mix, for a maker who cannot hear. It asks the Mac's sound
classifier (listen.swift) what each second holds and applies one of two rules:

  --role stem   (default) natural sound that will sit under the music. FAIL if any second reads as music
                (music 0.30 or more), or holds a voice or an instrument at 0.30 or more. Generated "natural" sound
                often arrives with a tune in it; two tunes at once is the fault this gate exists to stop.
  --role bed    the music itself. FAIL if any second does not read as music (under 0.30; the last 1.5 s may fade),
                or holds a voice at 0.20 or more (a hummed or sung line in an "instrumental").

--from / --len  test only that part of the file. Test the part you will use: a stem that fails as a whole often
                passes once it is trimmed to its clean seconds.
--allow         classes that are meant to be there, e.g. --allow clapping,bicycle_bell. Never allow music on a stem.
--save FILE     also write the per-second lines to FILE (keep them beside the cut as evidence).

Exit status: 0 PASS, 1 FAIL, 2 the listener did not run. Run it on each stem exactly as it goes into the mix
(mix.sh --gate does that): trims, fades and gain move the scores by about 0.1.

What it cannot do: it names kinds of sound, it does not say whether the sound suits the picture. Near-silent seconds
score erratically (a quiet room can read music 0.3); ask the sound model for a continuous background so no second of
a stem is close to silence. A last window shorter than one second is not analysed.
"""
import argparse
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = {"speech", "shout", "yell", "battle_cry", "children_shouting", "screaming", "whispering", "singing",
         "choir_singing", "yodeling", "rapping", "humming", "chatter", "babble"}
INSTRUMENT = {
    "plucked_string_instrument", "guitar", "electric_guitar", "bass_guitar", "acoustic_guitar",
    "steel_guitar_slide_guitar", "guitar_tapping", "guitar_strum", "banjo", "sitar", "mandolin", "zither", "ukulele",
    "keyboard_musical", "piano", "electric_piano", "organ", "electronic_organ", "hammond_organ", "synthesizer",
    "harpsichord", "percussion", "drum_kit", "drum", "snare_drum", "bass_drum", "timpani", "tabla", "cymbal", "hi_hat",
    "tambourine", "rattle_instrument", "gong", "mallet_percussion", "marimba_xylophone", "glockenspiel", "vibraphone",
    "steelpan", "orchestra", "brass_instrument", "french_horn", "trumpet", "trombone", "bowed_string_instrument",
    "violin_fiddle", "cello", "double_bass", "wind_instrument", "flute", "saxophone", "clarinet", "oboe", "bassoon",
    "harp", "harmonica", "accordion", "bagpipes", "didgeridoo", "shofar", "theremin", "singing_bowl", "disc_scratching",
    # bells and chimes are in the classifier's music family; allow one by name when the picture really has it
    "bell", "church_bell", "cowbell", "tuning_fork", "chime", "wind_chime",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("--role", choices=["stem", "bed"], default="stem")
    ap.add_argument("--from", dest="start", type=float, default=None)
    ap.add_argument("--len", dest="length", type=float, default=None)
    ap.add_argument("--allow", default="")
    ap.add_argument("--save")
    a = ap.parse_args()
    if not os.path.exists(a.media):
        print(f"no such file: {a.media}")
        return 2
    allow = {c for c in a.allow.split(",") if c}
    if a.role == "stem" and "music" in allow:
        print("music cannot be allowed on a stem: that is the one thing this gate is for")
        return 2

    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "in.wav")
        cmd = ["ffmpeg", "-v", "error", "-y"]
        if a.start is not None:
            cmd += ["-ss", str(a.start)]
        if a.length is not None:
            cmd += ["-t", str(a.length)]
        cmd += ["-i", a.media, "-vn", "-ac", "1", "-ar", "48000", wav]
        try:
            r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        except FileNotFoundError:
            print("ffmpeg is not installed")
            return 2
        if r.returncode != 0 or not os.path.exists(wav):
            print("could not read the sound: " + r.stderr.strip()[:200])
            return 2
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                                   stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip() or 0)
        try:
            r = subprocess.run(["swift", os.path.join(HERE, "listen.swift"), wav, "1.0"], stdin=subprocess.DEVNULL,
                               capture_output=True, text=True)
        except FileNotFoundError:
            print("LISTENER DID NOT RUN: swift is not installed (the listener needs macOS with the Swift tools)")
            return 2

    rows = []
    for line in r.stdout.splitlines():
        parts = line.split()
        try:
            t = float(parts[0])
        except (ValueError, IndexError):
            continue
        rows.append((t, {k: float(v) for k, v in (p.split("=") for p in parts[1:])}))
    if not rows:
        print("LISTENER DID NOT RUN: " + (r.stderr.strip()[:200] or "no output (is the sound shorter than one second?)"))
        return 2

    reasons, lines = [], []
    for t, c in rows:
        bad = []
        music = c.get("music", 0.0)
        if a.role == "stem":
            if music >= 0.30:
                bad.append(f"music {music:.2f}")
            bad += [f"{k} {v:.2f}" for k, v in c.items() if v >= 0.30 and k in (VOICE | INSTRUMENT) and k not in allow]
        else:
            if music < 0.30 and t < dur - 1.5:
                bad.append(f"music only {music:.2f}")
            bad += [f"{k} {v:.2f}" for k, v in c.items() if v >= 0.20 and k in VOICE and k not in allow]
        top = " ".join(f"{k}={v:.2f}" for k, v in list(c.items())[:4])
        lines.append(f"  {t:5.1f}s  {top:<72s} [music={music:.2f}]" + ("   <-- " + ", ".join(bad) if bad else ""))
        if bad:
            reasons.append(f"second {int(t)}: " + ", ".join(bad))

    head = f"{os.path.basename(a.media)} as {a.role}" + (f", from {a.start} s" if a.start is not None else "") + \
        (f" for {a.length} s" if a.length is not None else "") + f" ({dur:.2f} s, {len(rows)} second(s) analysed)"
    left = dur - len(rows)
    text = [head] + lines
    if left > 0.05:
        text.append(f"  the last {left:.2f} s is not analysed (a window shorter than one second is skipped)")
    worst = max(c.get("music", 0.0) for _, c in rows) if a.role == "stem" else min(c.get("music", 0.0) for _, c in rows)
    text.append(("PASS" if not reasons else "FAIL") + f"  ({'highest' if a.role == 'stem' else 'lowest'} music {worst:.2f})"
                + ("" if not reasons else ": " + "; ".join(reasons)))
    print("\n".join(text))
    if a.save:
        os.makedirs(os.path.dirname(os.path.abspath(a.save)), exist_ok=True)
        with open(a.save, "w") as f:
            f.write("\n".join(text) + "\n")
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
