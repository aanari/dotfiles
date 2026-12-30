#!/bin/bash
# make_placeholders.sh <project dir>
#
# Makes a stand-in for every picture file film.json names and public/ does not hold yet, so the whole film can be
# rendered, timed and looked at before a cent is spent on footage:
#   footage (the opening's and each beat's)  a flat colour, a different one for each beat, 10 s
#   screen recordings                        a moving test pattern at the recording's own size, 30 s
#   stills, chips and the brand icon         one frame of the pattern or a flat colour
# It never replaces a file that is there. Put the real footage and recordings in public/ under the same names and
# render again. Placeholders are for timing only: nothing made with them goes to anyone.
set -euo pipefail
if [ $# -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 2; fi
P=$1; [ -f "$P/film.json" ] || { echo "no film.json in $P"; exit 2; }
mkdir -p "$P/public"
python3 -I - "$P/film.json" <<'PY' | while read -r kind file w h extra; do
import json, sys
film = json.load(open(sys.argv[1]))
W, H = film.get("width", 1080), film.get("height", 1920)
rec = film.get("recording", {"w": 1170, "h": 2480})
colors = ["0x35576b", "0x6b4f35", "0x2f6b4a", "0x6b3552", "0x4a4a78", "0x6b6635", "0x356b6b", "0x5a3a2a"]
seen = set()
def out(kind, name, w, h, extra=""):
    if name and name not in seen:
        seen.add(name); print(kind, name, w, h, extra)
if film.get("opening"): out("footage", film["opening"]["footage"], W, H, colors[-1])
for i, b in enumerate(film.get("beats", [])):
    out("footage", b["footage"], W, H, colors[i % (len(colors) - 1)])
    out("rec", b.get("rec"), rec["w"], rec["h"])
    for s in b.get("shots", []):
        out("rec", s.get("src"), rec["w"], rec["h"])
        out("still", s.get("img"), rec["w"], rec["h"])
    if b.get("chip"): out("flat", b["chip"]["src"], b["chip"]["w"], b["chip"]["h"], "0xdddddd")
out("flat", film.get("brand", {}).get("icon"), 512, 512, "0x888888")
PY
  [ -e "$P/public/$file" ] && continue
  case "$kind" in
    footage) ffmpeg -y -loglevel error -f lavfi -i "color=c=$extra:s=${w}x${h}:r=24:d=10" -c:v libx264 -crf 30 -pix_fmt yuv420p "$P/public/$file" </dev/null ;;
    rec)     ffmpeg -y -loglevel error -f lavfi -i "testsrc2=s=${w}x${h}:r=30:d=30" -c:v libx264 -crf 28 -pix_fmt yuv420p "$P/public/$file" </dev/null ;;
    still)   ffmpeg -y -loglevel error -f lavfi -i "testsrc2=s=${w}x${h}:r=1:d=1" -frames:v 1 "$P/public/$file" </dev/null ;;
    flat)    ffmpeg -y -loglevel error -f lavfi -i "color=c=$extra:s=${w}x${h}:d=1" -frames:v 1 "$P/public/$file" </dev/null ;;
  esac
  echo "placeholder: public/$file ($kind ${w}x${h})"
done
echo "done: every picture file film.json names is in $P/public"
