#!/bin/bash
# rebuild.sh <project dir> [--picture-only] [--skip-render] [--no-gate]
#
# One command from the sources to a checked film. In the project folder it reads film.json (the film), src/ (the
# Remotion composition), public/ (footage and recordings) and sound/mix.plan (the sound), and writes into out/:
#   picture.mp4        the silent picture                 master.mp4      picture and mix joined
#   sound/mix.wav      the mix (and sound/stems/)         small.mp4       a copy under the upload limit
#   beats.json         where each beat starts             check/          frame sheets, the audio check's two reports
# The master before this run is kept as out/master.before.mp4, so a change can be compared and undone.
#
# --picture-only  render the picture and its frame sheets and stop: the draft pass before any sound exists
# --skip-render   keep out/picture.mp4 as it is (only the sound changed)
# --no-gate       do not put each stem through the machine listener (it needs macOS)
#
# Settings, from a file film.env in the project (plain NAME=value lines) or the environment:
#   COMPOSITION=Spot          the composition to render          ENTRY=src/index.tsx
#   SMALL_WIDTH=720           width of the small copy            SMALL_LIMIT_MB=7     its size limit
#   CONCURRENCY=4             render threads (keep it low on a shared machine)
#   REMOTION="node node_modules/@remotion/cli/remotion-cli.js"   how to call Remotion from the project
#   BROWSER=                  a Chrome headless shell for Remotion to use, when it should not download one
#   LUFS_LOW=-17 LUFS_HIGH=-13                                   the loudness window the audio check holds
#
# Exit status: 0 the film is built and the audio check raised no flag; 1 it raised a flag (read out/check/);
# 3 a stem failed the listener; anything else, a step failed and says which.
set -uo pipefail
if [ $# -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 2; fi
HERE=$(cd "$(dirname "$0")" && pwd)
cd "$1" || { echo "no such project: $1"; exit 2; }; shift
PICTURE_ONLY=0; SKIP_RENDER=0; GATE=--gate
for arg in "$@"; do case "$arg" in --picture-only) PICTURE_ONLY=1 ;; --skip-render) SKIP_RENDER=1 ;; --no-gate) GATE= ;; *) echo "unknown option $arg"; exit 2 ;; esac; done
[ -f film.json ] || { echo "no film.json in $(pwd)"; exit 2; }
if [ -f film.env ]; then set -a; . ./film.env; set +a; fi
COMPOSITION=${COMPOSITION:-Spot}; ENTRY=${ENTRY:-src/index.tsx}
SMALL_WIDTH=${SMALL_WIDTH:-720}; SMALL_LIMIT_MB=${SMALL_LIMIT_MB:-7}; CONCURRENCY=${CONCURRENCY:-4}
REMOTION=${REMOTION:-node node_modules/@remotion/cli/remotion-cli.js}; BROWSER=${BROWSER:-}
LUFS_LOW=${LUFS_LOW:--17}; LUFS_HIGH=${LUFS_HIGH:--13}
mkdir -p out/check

python3 -I "$HERE/beat_times.py" film.json --out out/beats.json || { echo "BEAT TIMES FAILED"; exit 4; }
LENGTH=$(python3 -I -c 'import json,sys; print(json.load(open("out/beats.json"))[-1]["end"])')

if [ $SKIP_RENDER -eq 0 ]; then
  $REMOTION render "$ENTRY" "$COMPOSITION" out/picture.mp4 --codec=h264 --crf=17 --muted --concurrency="$CONCURRENCY" \
    ${BROWSER:+--browser-executable="$BROWSER"} --log=error </dev/null || { echo "RENDER FAILED"; exit 5; }
fi
[ -f out/picture.mp4 ] || { echo "no out/picture.mp4: render first"; exit 5; }
GOT=$(ffprobe -v error -show_entries format=duration -of csv=p=0 out/picture.mp4 </dev/null)
echo "picture: $GOT s (film.json says $LENGTH s)"
bash "$HERE/frame_sheets.sh" out/picture.mp4 out/beats.json out/check >/dev/null || { echo "FRAME SHEETS FAILED"; exit 6; }
echo "frame sheets: out/check/sheet-*.jpg (look at every one at full size)"
if [ $PICTURE_ONLY -eq 1 ]; then echo "PICTURE DONE (no sound joined)"; exit 0; fi

[ -f sound/mix.plan ] || { echo "no sound/mix.plan: write one, or run with --picture-only"; exit 2; }
bash "$HERE/mix.sh" sound/mix.plan out/sound $GATE; status=$?
[ $status -eq 0 ] || { echo "MIX STOPPED (status $status)"; exit $status; }

[ -f out/master.mp4 ] && /bin/cp -f out/master.mp4 out/master.before.mp4
ffmpeg -v error -y -i out/picture.mp4 -i out/sound/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t "$LENGTH" \
  -movflags +faststart out/master.mp4 </dev/null || { echo "JOIN FAILED"; exit 7; }

# The small copy: raise the compression a step at a time until the file is under the limit.
LIMIT=$((SMALL_LIMIT_MB * 1000000)); crf=28
while :; do
  ffmpeg -v error -y -i out/master.mp4 -vf "scale=${SMALL_WIDTH}:-2" -c:v libx264 -crf $crf -preset slow -c:a aac -b:a 128k \
    -movflags +faststart out/small.mp4 </dev/null || { echo "SMALL COPY FAILED"; exit 8; }
  size=$(wc -c < out/small.mp4 | tr -d ' ')
  [ "$size" -le "$LIMIT" ] && break
  crf=$((crf + 2)); [ $crf -gt 36 ] && { echo "SMALL COPY is $size bytes at crf 36, over the $SMALL_LIMIT_MB MB limit: lower SMALL_WIDTH"; break; }
done
for f in out/master.mp4 out/small.mp4; do
  printf "%s: " "$f"; ffprobe -v error -select_streams v:0 -show_entries stream=width,height:format=duration,size -of csv=p=0 "$f" </dev/null | tr '\n' ' '; echo
done

flags=0
for pair in master:audio-check small:audio-check-small; do
  f=${pair%%:*}; report=out/check/${pair##*:}.txt
  python3 -I "$HERE/audio_check.py" "out/$f.mp4" --beats out/beats.json --bed out/sound/stems/bed.wav --out out/check \
    --target "$LUFS_LOW" "$LUFS_HIGH" </dev/null >| "$report" 2>&1 || flags=1
  echo "-- $f: $report"; /usr/bin/grep -E '^(1|2|3|4|6|7)\.|^NOTES|^FLAGS|^  - ' "$report" | cut -c1-200
done
bash "$HERE/frame_sheets.sh" out/master.mp4 out/beats.json out/check >/dev/null || { echo "FRAME SHEETS FAILED"; exit 6; }
echo "BUILD DONE: out/master.mp4, out/small.mp4, reports and sheets in out/check/"
exit $flags
