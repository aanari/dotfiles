# Sound, for a maker who cannot hear

Read this before making or mixing any sound. The film this method comes from was made and checked by makers who
could not hear it. Everything here exists so that sound can be made and checked by measurement, and so that what
measurement cannot tell is said out loud.

Contents: the plan, the music bed, natural sound, the gate, the mix, loudness, the audio check, what none of it
can tell.

`<skill>` is this skill's folder.

## The plan

One piece of music runs under the whole film. Under the music, low, each beat has its own natural sound (water,
a door, footsteps). The picture is rendered silent; the sound is built separately by `mix.sh` and joined.

Why one piece: the first full cut kept each clip's own generated sound, and each clip had brought its own music.
The music changed at every cut. It was the first thing the owner noticed.

## The music bed

One instrumental piece, two seconds longer than the film, written to the film's own timeline. The approved film
used ElevenLabs Music v2.5 (through fal, `elevenlabs/music/v2.5`, about $0.60 for each minute or part of one):

```json
{
  "prompt": "Warm, uplifting instrumental bed for a 45-second family commercial. It opens gently and sparse for the first four seconds with soft felt piano alone. Then a light fingerpicked acoustic guitar and a soft steady pulse come in, with warm muted strings and light hand percussion joining around twelve seconds. It builds gradually in warmth and energy with gentle claps and a simple hopeful melody, reaches a bright, heartfelt lift around thirty-three seconds, then resolves on a soft sustained piano chord that rings out at the end. About 100 BPM, major key, cozy and optimistic, clean modern production, one continuous piece with no breaks. Instrumental only: no vocals, no choir, no humming, no spoken words.",
  "music_length_ms": 47000,
  "force_instrumental": true,
  "output_format": "mp3_48000_192"
}
```

The pattern: what it is for and how long; how it opens (sparse, under the hook); what joins and when, using the
film's own beat times; where the lift is (the acting beat); how it ends (a held chord that rings out under the
end card); tempo, key, mood; "one continuous piece with no breaks"; and no voice of any kind, said twice.

Then check it, because the piece will not land exactly where the prompt said:

```
python3 <skill>/scripts/stem_gate.py music.mp3 --role bed     # music in every second, no voice
python3 <skill>/scripts/audio_check.py music.mp3              # read line 5: the level of each second
```

The second command will raise flags (the raw piece has no fades and runs long). Ignore them here; only line 5
is wanted.

Find the second where the full arrangement comes in (the level steps up and stays up). In the mix plan, `delay`
slides the whole piece so that step lands on a cut. The approved film delayed it a third of a second so the
guitar entered as the second beat began.

## Natural sound, made from the picture

Each beat's sound is made by a video-to-sound model from the silent clip and a short prompt. The approved film
used Mirelo SFX 2.1 (through fal, `mirelo-ai/sfx2.1/video-to-audio`, about $0.02 a second, so cents a clip):

```json
{
  "video_url": "(the uploaded clip)",
  "text_prompt": "Only natural sound effects, recorded on location: continuous gentle birdsong and a light breeze through an open door for the whole clip; one soft thud of a laptop lid closing; then light footsteps on a wooden floor, fading away. No music of any kind, no instruments.",
  "negative_prompt": "music, melody, tune, rhythm track, beat, musical instruments, piano, keyboard, guitar, synthesizer, drums, horn, singing, humming, speech, talking, voices, narration",
  "duration": 6,
  "num_samples": 1
}
```

- Ask for **a continuous background "for the whole clip"** and then the events. A stem with near-silent seconds
  confuses the listener (silence can score as music), and a hole in the sound is audible under quiet music.
- Name the events in the order they happen in the picture.
- Say no music in the prompt and list instruments in the negative prompt. It still sometimes comes back with a
  tune, which is what the gate is for.
- If a clip was generated with its own sound, that sound is a candidate stem like any other: gate it.

Tap and click sounds were left out. Nobody making the film could hear whether they sounded cheap.

## The gate

Every natural sound passes a machine listener before it goes under the music. The listener is the Mac's own
sound classifier (`listen.swift`): for each second it names the kinds of sound it hears, with a confidence.

```
python3 <skill>/scripts/stem_gate.py sfx-plan.wav                      # the rule for natural sound
python3 <skill>/scripts/stem_gate.py sfx-late.wav --from 3 --len 3     # only the part that will be used
python3 <skill>/scripts/stem_gate.py music.mp3 --role bed              # the rule for the music
bash <skill>/scripts/mix.sh sound/mix.plan out/sound --gate            # every stem exactly as mixed, and the bed
```

| Role | It fails when any second... |
|---|---|
| `stem` | reads as music at 0.30 or more, or holds a voice or an instrument at 0.30 or more |
| `bed` | does not read as music (under 0.30), or holds a voice at 0.20 or more |

When a stem fails, in this order:

1. **Trim it to its clean seconds** (`from` and `len` in the mix plan) and gate that part. Most failures are one
   bad second, often the last, where the model swelled into a chord.
2. **Make it once more** with a firmer prompt and the longer negative prompt above.
3. **Drop it.** That beat plays with the music alone, and the notes say so.

What to know about the listener:

- It names kinds of sound. It does not know whether the sound suits the picture. It called a laptop lid a "door
  slam" and a glass on a table "coin dropping"; both stems passed, and nobody could say whether they fit.
- Quiet seconds score erratically, and trims, fades and gain move a score by about 0.1. Gate each stem as it is
  mixed (`mix.sh --gate`), not only the raw file.
- A last window shorter than one second is not analysed.
- Voices it knows: speech, shout, yell, whispering, singing, choir_singing, humming, rapping, chatter, babble and
  a few more. Laughter, cheering and applause are not voices to it. Instruments: every guitar, keyboard, drum,
  brass, string and wind class, and bells and chimes; `--allow wind_chime` lets a named one through when the
  picture really has it.
- A spectrum picture does not do this job. Music and natural sound were told apart wrongly by eye more than once.

## The mix

`sound/mix.plan` (an example is in `assets/remotion/sound/`) lists the bed and each stem: its source, the part
used, its fades, its gain and where it starts in the film. `mix.sh` then:

1. cuts each stem, fades it in and out, removes rumble under 60 Hz, sets its gain and limits it to -12 dBFS, so
   no natural sound can jump out over the music;
2. fades the bed in over half a second, sets its gain, lifts a sparse opening, delays it, fades it out under the
   end card;
3. sums everything without normalising, limits the sum, raises it by `out_gain`, limits again, and trims or pads
   to the film's exact length.

Numbers that worked: bed -3.5 dB; stem gains between -13 and +6 dB, because the model's own levels vary that
much; stem fades 0.1 s in and 0.4 s out; `out_gain` 4.5. Measured afterwards (RMS of the stem against the music
in the same seconds): continuous sound such as water or a room sat 6 to 9 dB under the music, the opening 3 dB
under because the music is sparse there, and a stem that is a few events in a quiet room read 16 to 18 dB under.
Set a first gain from those, then read the per-beat lines of the audio check.

**Lift a sparse opening.** The piece opened with four soft piano chords. The first ten seconds measured 7 dB
under the rest of the film, so the hook felt like a different, quieter film. `lift_db=6 lift_until=8.6` raises
those seconds and eases back to nothing over the next one.

## Loudness

Aim for -17 to -13 LUFS overall with the true peak under -1 dBTP. Phones and social players sit near -14.

The first mix was matched to an earlier cut by its average level and came out at -21 LUFS: correct by the wrong
measure, and plainly too quiet. `out_gain` and the last limiter brought it to -16.4 LUFS at -1.7 dBTP. Change
`out_gain` and run the check again until line 2 reads inside the window.

## The audio check

```
python3 <skill>/scripts/audio_check.py out/master.mp4 --beats out/beats.json --bed out/sound/stems/bed.wav
```

`rebuild.sh` runs it on the master and on the small copy. What each numbered line means:

| Line | What it measures | A flag means |
|---|---|---|
| 1 Streams | picture and sound length, channels, bit rate | they differ by more than 0.12 s; mono; under 120 kb/s |
| 2 Loudness | LUFS overall, loudness range, true peak | outside the window; peak over -1 dBTP |
| 3 Clipping | sample peak and flat tops in the wave | samples at full scale |
| 4 Folded to one channel | what a phone speaker keeps against what it cancels | the cancelling part is within 3 LU of the kept part: out-of-phase sound that vanishes on a phone |
| 5 Level per second | RMS of each second, and the mean of each beat | a second 18 dB under the middle (a hole); a jump of more than 9 dB between seconds |
| 6 Silences | 0.3 s or more under -50 dB | silence inside the film |
| 7 Head and tail | the first and last 80 ms | no fade in (a click); sound cut off at the end |
| 8 Machine listener | the top classes of each second | no clear music where the beat expects it; a voice anywhere |
| 9 Pictures | a spectrum and a wave picture | (to look at; never a verdict) |

- **`--beats`** names each second's beat and tells the check what to expect there. A beat marked `silence` may be
  silent; one marked `natural` need not hold music. `rebuild.sh` writes the file from `film.json`.
- **`--bed`** is the music alone as mixed. Without it, every place the music itself leaps (a struck chord and the
  quiet after it) is reported as a jump: four flags on the approved film. With it, a jump the music makes by
  itself becomes a NOTE.
- **A FLAG** is a measurable fault. Fix it and run again; do not send a film with a flag.
- **A NOTE** is not a fault. It marks a moment for a hearing person to listen to. Put the notes in the report.
- **No flags** means nothing measurable is wrong. It does not mean the film sounds good.

## What none of this can tell

Whether the music suits the film. Whether a sound suits its picture, or lands on the action it belongs to (the
checks see whole seconds). Whether the mix is pleasant. Whether a quiet stem is audible at all under the music.

So: say plainly, in the notes and in the message that goes with the film, that nobody who made it could hear it,
what was checked by machine, and which moments are worth a listen. Ask a hearing person to play it once before
it goes anywhere public.
