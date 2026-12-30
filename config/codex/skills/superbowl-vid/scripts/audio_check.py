#!/usr/bin/env python3
"""audio_check.py <video or audio file> [--beats beats.json] [--bed music-alone.wav] [--out dir]
                  [--target LOW HIGH] [--peak DBTP]

An audio check for a finished cut, made for a reviewer who cannot hear. It measures what can be measured and asks a
machine listener (listen.swift, the Mac's built-in sound classifier) what kind of sound each second holds. It prints a
report, a list of NOTES and a list of FLAGS, and exits 1 when there is a flag.

No flag means "nothing measurable is wrong", not "it sounds good": taste (does the music fit, is the mix pleasant,
does a sound suit its picture) still needs a person's ears.

--beats   a JSON list of {"name": ..., "start": seconds, "end": seconds, "expect": "music" | "music+natural" |
          "natural" | "silence"}, so the per-second lines carry the beat's name and loudness is also given per beat.
          Music is only demanded where "expect" starts with "music". beat_times.py writes this file from film.json.
--bed     the music alone, as it goes into the mix (mix.sh writes stems/bed.wav). A jump in level that the music makes
          by itself (a struck chord, the quiet after it) is then listed as a NOTE to listen to, not as a FLAG.
--out     where the mono copy and the two pictures go. Default: a folder "audio-check" beside the file.
--target  the loudness window in LUFS. Default -17 -13 (social video sits near -14; a little under is fine).
--peak    the highest true peak allowed, in dBTP. Default -1.

Checks: sound and picture are the same length; overall loudness (LUFS), loudness range and true peak; clipping;
per-second level, with jumps and drop-outs; silences; fade at the head and the tail; what is lost when the two
channels are folded into one (a phone speaker is close to mono); the machine listener per second (music present
where it is expected, no voice anywhere); a spectrum picture and a wave picture to look at.

Needs ffmpeg and ffprobe. The machine listener needs macOS with the Swift tools; without them every other check still
runs and one flag says the listener did not.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Class names are the classifier's own (see references/sound.md for the whole list).
VOICE = ("speech", "shout", "yell", "battle_cry", "children_shouting", "screaming", "whispering", "singing",
         "choir_singing", "yodeling", "rapping", "humming", "chatter", "babble")


def run(cmd):
    try:
        return subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    except FileNotFoundError as e:
        return subprocess.CompletedProcess(cmd, 127, "", f"{e.filename} is not installed")


def probe(path, stream):
    r = run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries",
             "stream=codec_name,sample_rate,channels,duration,bit_rate:format=duration", "-of", "json", path])
    d = json.loads(r.stdout or "{}")
    s = d.get("streams", [])
    if not s:
        return None
    s[0].setdefault("duration", d.get("format", {}).get("duration", "0"))
    return s[0]


def loudness(path, extra=None):
    af = (extra + "," if extra else "") + "loudnorm=print_format=json"
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", af, "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    return {k: float(v) for k, v in json.loads(m.group(0)).items() if k.startswith("input_")} if m else {}


def per_second(path):
    """RMS and peak level of each second, in dB."""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
             "aresample=48000,asetnsamples=48000:p=0,astats=metadata=1:reset=1,"
             "ametadata=print:key=lavfi.astats.Overall.RMS_level,ametadata=print:key=lavfi.astats.Overall.Peak_level",
             "-f", "null", "-"])
    rms, peak = [], []
    for line in r.stderr.splitlines():
        m = re.search(r"Overall\.(RMS|Peak)_level=(-?[\d.]+|-inf)", line)
        if m:
            v = -120.0 if m.group(2) == "-inf" else float(m.group(2))
            (rms if m.group(1) == "RMS" else peak).append(v)
    return rms, peak


def window_rms(path, start, dur):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", path, "-vn", "-af",
             "astats=metadata=0", "-f", "null", "-"])
    m = re.findall(r"RMS level dB: (-?[\d.]+|-inf)", r.stderr)
    return -120.0 if not m or m[-1] == "-inf" else float(m[-1])


def overall_stats(path):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "astats=metadata=0", "-f", "null", "-"])
    tail = r.stderr[r.stderr.rfind("Overall"):] if "Overall" in r.stderr else r.stderr

    def grab(label):
        m = re.search(re.escape(label) + r": (-?[\d.]+|-inf|nan)", tail)
        return None if not m or m.group(1) in ("-inf", "nan") else float(m.group(1))
    return {"peak_db": grab("Peak level dB"), "flat_factor": grab("Flat factor"), "peak_count": grab("Peak count"),
            "dc_offset": grab("DC offset")}


def silences(path):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "silencedetect=noise=-50dB:d=0.3", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", r.stderr)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def listen(wav):
    r = run(["swift", os.path.join(HERE, "listen.swift"), wav, "1.0"])
    out = []
    for line in r.stdout.splitlines():
        parts = line.split()
        if not parts:
            continue
        try:
            t = float(parts[0])
        except ValueError:
            continue
        out.append((t, {k: float(v) for k, v in (p.split("=") for p in parts[1:])}))
    return out, r.stderr.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="the finished cut (or any file with sound)")
    ap.add_argument("--beats", help="JSON list of beats: name, start, end, expect")
    ap.add_argument("--bed", help="the music alone, as it goes into the mix")
    ap.add_argument("--out", help="folder for the mono copy and the pictures (default: audio-check beside the file)")
    ap.add_argument("--target", nargs=2, type=float, default=[-17.0, -13.0], metavar=("LOW", "HIGH"),
                    help="loudness window in LUFS (default -17 -13)")
    ap.add_argument("--peak", type=float, default=-1.0, help="highest true peak allowed in dBTP (default -1)")
    a_ = ap.parse_args()
    path = a_.path
    if not os.path.exists(path):
        print(f"no such file: {path}")
        return 2
    target, max_true_peak = tuple(a_.target), a_.peak
    beats = json.load(open(a_.beats)) if a_.beats else []
    out = a_.out or os.path.join(os.path.dirname(os.path.abspath(path)), "audio-check")
    os.makedirs(out, exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    flags = []
    # --bed <the music alone, as it goes into the mix>: a jump in level that the music makes by itself (a struck chord,
    # the quiet after it) is the music's phrasing, not a fault of the mix. Such jumps are listed as notes, not flags.
    bed_rms = per_second(a_.bed)[0] if a_.bed else []
    notes = []

    def beat_at(t):
        for b in beats:
            if b["start"] <= t < b["end"]:
                return b
        return None

    v, a = probe(path, "v:0"), probe(path, "a:0")
    print(f"FILE {path}")
    if not a:
        print("FLAG no sound stream at all")
        return 1
    vd, ad = float(v["duration"]) if v else 0.0, float(a["duration"])
    print(f"1. Streams: picture {vd:.2f} s, sound {ad:.2f} s, {a['codec_name']} {a['sample_rate']} Hz, {a['channels']} channel(s),"
          f" {int(a.get('bit_rate') or 0) // 1000} kb/s")
    if v and abs(vd - ad) > 0.12:
        flags.append(f"sound and picture differ in length by {ad - vd:+.2f} s")
    if int(a["channels"]) < 2:
        flags.append("sound is mono (fine on a phone, flat on headphones)")
    if int(a.get("bit_rate") or 0) and int(a["bit_rate"]) < 120000:
        flags.append(f"sound is encoded at only {int(a['bit_rate']) // 1000} kb/s")

    ln = loudness(path)
    print(f"2. Loudness: {ln.get('input_i')} LUFS overall, range {ln.get('input_lra')} LU, true peak {ln.get('input_tp')} dBTP")
    if ln:
        if not target[0] <= ln["input_i"] <= target[1]:
            flags.append(f"overall loudness {ln['input_i']} LUFS is outside {target[0]} to {target[1]}")
        if ln["input_tp"] > max_true_peak:
            flags.append(f"true peak {ln['input_tp']} dBTP is above {max_true_peak}: it can distort after upload")
    st = overall_stats(path)
    print(f"3. Clipping: sample peak {st['peak_db']} dB, flat factor {st['flat_factor']}, samples at the peak {st['peak_count']},"
          f" DC offset {st['dc_offset']}")
    if st["peak_db"] is not None and st["peak_db"] >= -0.1:
        flags.append("samples reach full scale: clipping is likely")
    if st["flat_factor"] and st["flat_factor"] > 0:
        flags.append(f"flat tops in the waveform (flat factor {st['flat_factor']}): clipping")

    if int(a["channels"]) >= 2:
        # A phone speaker is close to mono. Mid is what survives the fold (L+R), side is what cancels (L-R). Ordinary
        # stereo music keeps its side 6 dB or more under its mid; a side as loud as the mid means out-of-phase material.
        # (Do not compare the fold with the stereo file instead: a healthy mix always reads a few LU lower folded.)
        mid, side = loudness(path, "pan=mono|c0=0.5*c0+0.5*c1"), loudness(path, "pan=mono|c0=0.5*c0-0.5*c1")
        if mid and side:
            gap = mid["input_i"] - side["input_i"]
            print(f"4. Folded to one channel (phone speaker): what survives {mid['input_i']} LUFS, what cancels {side['input_i']} LUFS"
                  f" ({gap:.1f} LU apart)")
            if gap < 3.0:
                flags.append(f"the part that cancels on a phone speaker is only {gap:.1f} LU under the part that survives: out-of-phase sound")

    rms, peak = per_second(path)
    print("5. Level per second (RMS dB):")
    for i in range(0, len(rms), 10):
        print("   " + f"{i:>3d}s  " + " ".join(f"{x:6.1f}" for x in rms[i:i + 10]))
    body = rms[1:-1] if len(rms) > 4 else rms
    if body:
        med = sorted(body)[len(body) // 2]
        for i, x in enumerate(rms):
            if 0 < i < len(rms) - 1 and x < med - 18:
                b = beat_at(i)
                if not (b and b.get("expect") == "silence"):
                    flags.append(f"second {i} is {med - x:.0f} dB below the middle level ({x:.1f} dB): a drop-out or a hole in the bed")
        for i in range(2, len(rms) - 1):
            d = rms[i] - rms[i - 1]
            if abs(d) > 9:
                bd = bed_rms[i] - bed_rms[i - 1] if i < len(bed_rms) else 0
                if abs(bd) >= 6 and (bd > 0) == (d > 0):
                    notes.append(f"level moves {d:+.1f} dB between second {i - 1} and {i}; the music alone moves {bd:+.1f} dB there (its own phrasing)")
                else:
                    flags.append(f"level jumps {d:+.1f} dB between second {i - 1} and {i}")
    for b in beats:
        seg = rms[int(b["start"]):max(int(b["start"]) + 1, int(b["end"]))]
        if seg:
            print(f"   beat {b['name']:<10s} {b['start']:5.1f}-{b['end']:5.1f} s  mean {sum(seg) / len(seg):6.1f} dB, loudest second {max(seg):6.1f}")

    sil = [(s, e) for s, e in silences(path) if not (beat_at(s) and beat_at(s).get("expect") == "silence")]
    print(f"6. Silences of 0.3 s or more under -50 dB: {len(sil)}" + ("" if not sil else " at " + ", ".join(f"{s:.2f}" for s, _ in sil)))
    for s, e in sil:
        if s > 0.2 and (e is None or e < ad - 0.2):
            flags.append(f"silence inside the cut from {s:.2f} s" + (f" to {e:.2f} s" if e else ""))

    head, first = window_rms(path, 0, 0.08), window_rms(path, 0.5, 0.5)
    tail, before = window_rms(path, max(0, ad - 0.08), 0.08), window_rms(path, max(0, ad - 2.0), 1.0)
    print(f"7. Head and tail: first 80 ms {head:.1f} dB (then {first:.1f}), last 80 ms {tail:.1f} dB (a second earlier {before:.1f})")
    if head > first - 6 and head > -40:
        flags.append("no fade at the start: the sound begins at full level (a click is possible)")
    if tail > -45:
        flags.append(f"the sound is still at {tail:.1f} dB in the last 80 ms: it is cut off, not faded out")

    wav = os.path.join(out, base + ".wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "48000", wav])
    heard, err = listen(wav)
    print("8. Machine listener, per second (top classes; it names kinds of sound, it does not judge quality):")
    if err or not heard:
        flags.append("the machine listener did not run: " + (err[:160] or "no output"))
    no_music, voices = [], []
    for t, c in heard:
        b = beat_at(t)
        top = " ".join(f"{k}={v:.2f}" for k, v in list(c.items())[:5])
        print(f"   {t:5.1f}s {(b['name'] if b else ''):<10s} {top}")
        expect = (b or {}).get("expect", "music")
        if expect.startswith("music") and c.get("music", 0) < 0.30 and t < ad - 1.5:
            no_music.append(int(t))
        v_hit = [k for k in VOICE if c.get(k, 0) >= 0.30]
        if v_hit:
            voices.append((int(t), v_hit))
    if no_music:
        flags.append(f"the listener hears no clear music in second(s) {no_music}: the bed may drop out or be buried")
    for t, k in voices:
        flags.append(f"the listener hears a voice ({', '.join(k)}) in second {t}")

    png = os.path.join(out, base + "-spectrum.png")
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-lavfi",
         "showspectrumpic=s=1800x420:legend=0:scale=log:fscale=log:stop=10000", png])
    wave = os.path.join(out, base + "-wave.png")
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-lavfi", "showwavespic=s=1800x300:split_channels=1:colors=white|gray", wave])
    print(f"9. Pictures to look at: {png} and {wave}")

    if notes:
        print(f"\nNOTES (not faults, worth a listen): {len(notes)}")
        for n in notes:
            print("  - " + n)
    print(f"\nFLAGS: {len(flags)}")
    for f in flags:
        print("  - " + f)
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main())
