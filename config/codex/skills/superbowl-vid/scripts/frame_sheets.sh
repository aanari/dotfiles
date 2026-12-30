#!/bin/bash
# frame_sheets.sh <video> <beats.json> <out dir> [seconds between frames, default 0.6]
# frame_sheets.sh --frame <video> <seconds> <out.jpg>
#
# The picture check for a maker who cannot watch motion: rows of frames to open and look at, at full size.
#   <out dir>/sheet-<nn>-<beat>.jpg   one sheet for each beat, a frame about every 0.6 s, 360 px wide, ten to a row
#   <out dir>/sheet-all.jpg           the whole film, a frame every 1.5 s, to see the rhythm of the cuts
#   <out dir>/sheets.txt              which frame number and time each cell of each sheet is
# beats.json is the list beat_times.py writes (name, start, end in seconds).
# --frame pulls one frame at its full size: use it for every new thing a sheet shows (a label, a face-sized
# shape, small print), because a 360 px cell hides what a viewer will see.
set -euo pipefail
if [ $# -lt 3 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 2; fi
if [ "$1" = "--frame" ]; then
  [ $# -eq 4 ] || { echo "usage: frame_sheets.sh --frame <video> <seconds> <out.jpg>"; exit 2; }
  mkdir -p "$(dirname "$4")"
  ffmpeg -y -loglevel error -ss "$3" -i "$2" -frames:v 1 -q:v 2 "$4" </dev/null && echo "frame at $3 s: $4"
  exit $?
fi
IN=$1; BEATS=$2; OUT=$3; STEP=${4:-0.6}
[ -f "$IN" ] || { echo "no such video: $IN"; exit 2; }
[ -f "$BEATS" ] || { echo "no such beat list: $BEATS"; exit 2; }
mkdir -p "$OUT"
RATE=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$IN" </dev/null)
COUNT=$(ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=nb_read_packets -of csv=p=0 "$IN" </dev/null)
: >| "$OUT/sheets.txt"
# one line for each sheet: <file name> <frame numbers...>
python3 -I - "$BEATS" "$RATE" "$COUNT" "$STEP" <<'PY' | while read -r name frames; do
import json, sys
beats = json.load(open(sys.argv[1]))
num, den = (sys.argv[2].split("/") + ["1"])[:2]
fps, total, step = float(num) / float(den), int(sys.argv[3]), float(sys.argv[4])
for i, b in enumerate(beats, 1):
    first, last = round(b["start"] * fps), min(total, round(b["end"] * fps)) - 1
    n = max(6, min(30, round((last - first) / fps / step)))
    cells = sorted({min(last, first + round((last - first) * k / (n - 1))) for k in range(n)})
    print(f"sheet-{i:02d}-{b['name']}", *cells)
PY
  set -- $frames; sel=""; for f in "$@"; do sel="${sel}eq(n\,$f)+"; done; sel=${sel%+}
  rows=$(( ($# + 9) / 10 )); cols=$(( $# < 10 ? $# : 10 ))
  ffmpeg -y -loglevel error -i "$IN" -vf "select='$sel',scale=360:-2,tile=${cols}x${rows}" -frames:v 1 -q:v 3 "$OUT/$name.jpg" </dev/null
  echo "$name.jpg  ${cols} to a row  frames: $frames" | tee -a "$OUT/sheets.txt"
done
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN" </dev/null)
CELLS=$(awk "BEGIN{printf \"%d\", $DUR/1.5 + 0.999}"); ROWS=$(( (CELLS + 14) / 15 ))
ffmpeg -y -loglevel error -i "$IN" -vf "fps=1/1.5,scale=180:-2,tile=15x${ROWS}" -frames:v 1 -q:v 3 "$OUT/sheet-all.jpg" </dev/null
echo "sheet-all.jpg  15 to a row  one frame every 1.5 s" | tee -a "$OUT/sheets.txt"
