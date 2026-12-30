#!/bin/bash
# mix.sh <mix.plan> <out dir> [--gate]
#
# Builds the sound track of the film (48 kHz stereo, exactly as long as the plan says): one music bed under
# everything, each beat's natural sound low under it.
#   <out dir>/stems/<name>.wav   each natural sound exactly as it goes into the mix
#   <out dir>/stems/bed.wav      the music alone, as it goes into the mix (give it to audio_check.py as --bed)
#   <out dir>/mix.wav            the finished track, to join to the silent picture
# --gate runs stem_gate.py on every stem and on the bed and stops with status 3 if one fails.
#
# The plan is a plain text file; paths in it are relative to the plan's own folder and hold no spaces.
#   length   45.0
#   bed      music.mp3  gain=-3.5  delay=0.333  fade_in=0.5  fade_out=1.1  lift_db=6  lift_until=8.6
#   out_gain 4.5
#   #        name     source           from   len    in    out   gain  at      [allow=class,class]
#   stem     1-open   ../open.mp4      0      2.4    0.04  0.27  6     0
#   stem     2-plan   sfx-plan.wav     0      5.83   0.12  0.40  -2    4.083
# stem columns: from = where the stem starts in its source, len = how much is used, in / out = fade lengths,
# gain in dB, at = where it starts in the film, all in seconds. allow= is passed to the gate for that stem.
# bed: gain in dB; delay moves the whole piece later so a change in the music lands on a cut; lift_db raises a
# sparse opening for its first lift_until seconds and eases back to nothing over the next second.
# out_gain lifts the finished mix toward the loudness target; a limiter after it holds the peaks.
#
# Each stem is high-passed at 60 Hz and limited to -12 dBFS, so no natural sound can jump out over the music.
set -euo pipefail
if [ $# -lt 2 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 2; fi
PLAN=$1; OUT=$2; GATE=${3:-}
[ -f "$PLAN" ] || { echo "no such plan: $PLAN"; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd); BASE=$(cd "$(dirname "$PLAN")" && pwd)
mkdir -p "$OUT/stems"; O=$(cd "$OUT/stems" && pwd); MIX="$(cd "$OUT" && pwd)/mix.wav"

LENGTH=""; OUT_GAIN=0
BED=""; BED_GAIN=0; BED_DELAY=0; BED_IN=0.5; BED_OUT=1.0; LIFT_DB=0; LIFT_UNTIL=0
N=0
path() { case "$1" in /*) echo "$1";; *) echo "$BASE/$1";; esac; }
calc() { awk "BEGIN{printf \"%s\", $1}"; }
while read -r kind a b c d e f g h i || [ -n "${kind:-}" ]; do
  case "${kind:-}" in
    ''|'#'*) ;;
    length) LENGTH=$a ;;
    out_gain) OUT_GAIN=$a ;;
    bed) BED=$(path "$a")
      for kv in ${b:-} ${c:-} ${d:-} ${e:-} ${f:-} ${g:-} ${h:-} ${i:-}; do
        case "$kv" in
          gain=*) BED_GAIN=${kv#*=} ;; delay=*) BED_DELAY=${kv#*=} ;; fade_in=*) BED_IN=${kv#*=} ;;
          fade_out=*) BED_OUT=${kv#*=} ;; lift_db=*) LIFT_DB=${kv#*=} ;; lift_until=*) LIFT_UNTIL=${kv#*=} ;;
          '#'*) break ;; *) echo "bed: unknown setting $kv"; exit 2 ;;
        esac
      done ;;
    stem) [ -n "${h:-}" ] || { echo "stem $a: needs name source from len in out gain at"; exit 2; }
      eval "S_NAME_$N=\$a; S_SRC_$N=\$(path \"\$b\"); S_FROM_$N=\$c; S_LEN_$N=\$d; S_IN_$N=\$e; S_OUT_$N=\$f; S_GAIN_$N=\$g; S_AT_$N=\$h"
      i1=${i:-}; i1=${i1%% *}   # the first word after "at": allow=..., or the start of a comment
      case "$i1" in allow=*) eval "S_ALLOW_$N=\${i1#allow=}" ;; *) eval "S_ALLOW_$N=" ;; esac
      N=$((N + 1)) ;;
    *) echo "plan: unknown line starting with '$kind'"; exit 2 ;;
  esac
done < "$PLAN"
[ -n "$LENGTH" ] || { echo "plan: no length line"; exit 2; }
[ -n "$BED" ] || { echo "plan: no bed line"; exit 2; }
[ -f "$BED" ] || { echo "bed not found: $BED"; exit 2; }

FMT="aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
LIM="alimiter=limit=0.25:attack=2:release=60:level=0"   # no natural sound peaks above -12 dBFS
LIFT="volume=volume='pow(10,(${LIFT_DB}*(1-clip((t-${LIFT_UNTIL})/1.0,0,1)))/20)':eval=frame"
BED_CHAIN="$FMT,afade=t=in:d=${BED_IN},volume=${BED_GAIN}dB,$LIFT,adelay=$(calc "int($BED_DELAY*1000+0.5)"):all=1,afade=t=out:st=$(calc "$LENGTH-$BED_OUT"):d=${BED_OUT}"

INPUTS=(-i "$BED"); GRAPH="[0:a]$BED_CHAIN[bed];"; LABELS="[bed]"
n=0
while [ $n -lt $N ]; do
  eval "name=\$S_NAME_$n; src=\$S_SRC_$n; from=\$S_FROM_$n; len=\$S_LEN_$n; fin=\$S_IN_$n; fout=\$S_OUT_$n; gain=\$S_GAIN_$n; at=\$S_AT_$n"
  [ -f "$src" ] || { echo "stem $name: source not found: $src"; exit 2; }
  ffmpeg -y -loglevel error -ss "$from" -t "$len" -i "$src" -vn \
    -af "$FMT,afade=t=in:d=$fin,afade=t=out:st=$(calc "$len-$fout"):d=$fout,highpass=f=60,volume=${gain}dB,$LIM" \
    -c:a pcm_s24le "$O/$name.wav" </dev/null
  INPUTS+=(-i "$O/$name.wav")
  GRAPH="$GRAPH[$((n + 1)):a]adelay=$(calc "int($at*1000+0.5)"):all=1[s$n];"; LABELS="$LABELS[s$n]"
  n=$((n + 1))
done
GRAPH="$GRAPH${LABELS}amix=inputs=$((N + 1)):normalize=0:duration=longest,alimiter=limit=0.7:attack=3:release=80:level=0,volume=${OUT_GAIN}dB,alimiter=limit=0.8:attack=4:release=60:level=0,atrim=0:${LENGTH},apad=whole_dur=${LENGTH}[out]"
ffmpeg -y -loglevel error "${INPUTS[@]}" -filter_complex "$GRAPH" -map "[out]" -c:a pcm_s24le "$MIX" </dev/null
ffmpeg -y -loglevel error -i "$BED" -af "$BED_CHAIN,atrim=0:${LENGTH},apad=whole_dur=${LENGTH}" -c:a pcm_s24le "$O/bed.wav" </dev/null
echo "mix written: $MIX ($N stem(s) under the bed, $LENGTH s)"

if [ "$GATE" = "--gate" ]; then
  fail=0; mkdir -p "$OUT/listen"
  gate() { # gate <name> <role> [allow]
    local file="$OUT/listen/$1.txt"; /bin/rm -f "$file"
    python3 -I "$HERE/stem_gate.py" "$O/$1.wav" --role "$2" ${3:+--allow "$3"} --save "$file" >/dev/null || fail=1
    if [ -f "$file" ]; then echo "gate $1: $(tail -1 "$file")"; else echo "gate $1: the listener did not run"; fail=1; fi
  }
  n=0
  while [ $n -lt $N ]; do
    eval "name=\$S_NAME_$n; allow=\$S_ALLOW_$n"
    gate "$name" stem "$allow"
    n=$((n + 1))
  done
  gate bed bed
  [ $fail -eq 0 ] || { echo "GATE FAILED: trim the stem to its clean seconds, make it again, or drop it (bed only for that beat)"; exit 3; }
fi
