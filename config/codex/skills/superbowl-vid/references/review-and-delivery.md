# Review and delivery

Read this before a cut goes to anyone, the owner included. A maker who cannot watch motion or hear sound reviews
with frame sheets and the audio check, then says exactly what that review could not cover.

`<skill>` is this skill's folder.

## Look at every sheet

```
bash <skill>/scripts/rebuild.sh my-film                      # builds, checks, and writes out/check/sheet-*.jpg
bash <skill>/scripts/frame_sheets.sh --frame my-film/out/master.mp4 39.5 my-film/out/check/full-39.5.jpg
```

Open every sheet at full size, one beat at a time, and the overview (`sheet-all.jpg`) for the rhythm of the
cuts. `sheets.txt` says which frame each cell is. Pull a single frame at full size for every new thing a sheet
shows: a label, small print, anything face-shaped. A cell 360 pixels wide hides what a viewer will see on a
phone held in the hand. Look at the small copy too; it is the one people will actually watch.

Checking a few stills picked by guess was how a silent stretch and a wrong crop reached the owner. The sheets
cover every half second so that nothing is picked.

## The checklist

Picture:

- [ ] No face anywhere, in footage or in the product's own screens (avatars and photos included).
- [ ] No web address on screen, unless the owner asked for one. QR codes and links in a local copy point at the
      maker's own machine.
- [ ] Only made-up people and data in every product screen.
- [ ] Titles and ticks in Title Case; payoff lines and the hook in sentence case; one tagline.
- [ ] Nothing on screen contradicts a claim the film makes. Read every word of every product frame against the
      ticks and payoff lines. A screen that says "this only tells X" under a tick that says more must go.
- [ ] No small print. Anything that cannot be read in the second it is on screen comes out.
- [ ] Every title fits its bar, every tick its pill, no text clipped at the panel's edge, no line wrapped by
      accident, no empty panel.
- [ ] Each beat opens on a screen a stranger recognises before the camera moves in.
- [ ] Text sits evenly inside every box and button of the product. Measure the space above and below; if it is off,
      it is probably a fault in the product and other people have it too.
- [ ] Numbers, badges, names and times on the product's screens agree from one shot to the next.
- [ ] The hook's words appear once before the end card, and an approved end card is unchanged.
- [ ] Footage: no stray letters or logos, no extra or vanishing objects, no black bars, the subject clear of the
      panel.
- [ ] The film is exactly as long as promised, and the picture and sound are the same length.

Sound:

- [ ] The audio check raises no flag on the master and on the small copy.
- [ ] Every stem passed the gate as mixed; any beat without natural sound is written down.
- [ ] The notes list each NOTE from the audio check as a moment to listen to.

Truth:

- [ ] Everything the film shows the product doing is listed, each marked real or not yet real, with what would
      make it real. Ticks are the maker's graphics and claim things; the recording under them shows what
      actually happened. The owner decides whether a not-yet-real thing stays, and the list is their build list.

| Shown in the film | Real in the recording? | What would make it real |
|---|---|---|
| Dinner Moved | Yes: the plan's time changed and the screen shows it | |
| Oven Timer Reset | No: the product has no link to an oven | a connected-oven feature |
| Family Told | No: a note was saved, nobody was messaged | send the note to the household |

## Say what could not be checked

In the notes file and in the message that goes with the film, in plain words:

> Nobody who made or checked this cut could hear it. The sound was checked by machine: loudness, clipping,
> silences and a classifier that names the kind of sound in each second. That cannot tell whether the music
> fits or whether a sound suits its picture. Worth a listen: the first ten seconds, and the natural sound in
> beats two and six.

Lead the message with the film and its length, then this, then anything not yet real, then the spend against
the cap. Do not bury the hearing sentence under good news.

## Delivery

- **Master**: `out/master.mp4`, the film's full size, H.264 at high quality with AAC sound at 256 kb/s.
- **Small copy**: `out/small.mp4`, 720 wide, under the limit of wherever it is going (`SMALL_LIMIT_MB`, 7 by
  default). `rebuild.sh` raises the compression until it fits and runs the audio check on it too.
- **Notes**: `NOTES.md` in the project, from `assets/NOTES-template.md`: how to rebuild, each beat's start,
  where each sound came from, the real-or-not list, what was set aside and why, the spend, who checked what.
- **The master before** each rebuild is kept as `out/master.before.mp4`. Keep the copy the owner approved under
  its own name; never rebuild over it.

The cut goes to the owner first, privately. It goes to anyone else, or anywhere public, only when the owner
says so, and a hearing person has played it once.

## Putting the film on a website

Only when the owner says so. The master is too heavy for a page, and its colours are full range where video players
expect the standard one. Make a web copy from the master, never from the small copy:

```
ffmpeg -i out/master.mp4 -map 0:v -map 0:a -vf "scale=in_range=pc:out_range=tv,format=yuv420p" -color_range tv \
  -c:v libx264 -preset slow -profile:v high -crf 28 -maxrate 5000k -bufsize 10000k -g 48 -c:a copy -movflags +faststart web.mp4
ffmpeg -i out/master.mp4 -frames:v 1 -q:v 4 poster.jpg
```

Read the master's range first (`ffprobe -show_entries stream=color_range`); drop the `scale` when it is already `tv`. 54 seconds came
to 20 MB at 1080x1920. `-c:a copy` keeps the sound that was checked; compare its checksum with the master's.

- **A new file name for every film.** Browsers and the site's cache keep an old file under its old name. Leave the previous file in
  place, for pages that are already open.
- Change the cover (the film's first frame) and the length shown beside it. The box takes the film's own shape, 9 by 16.
- It plays only on a press, with sound.
- Play it on the live address in two browser engines at phone and computer width: right shape, sound on, plays to its end, no errors.
  The live file's checksum equals the web copy's.
- Give the owner the list of what the film shows and the product cannot do yet, once more. A viewer may try it.

## Getting the File to the Owner

A connector that takes the file inside its request has a small limit (Google Drive's took 6 MB and refused 9.3 MB). Do not
shrink the film to fit. Upload the full-quality master through the signed-in browser (Drive, New, File upload), then read
the file's details back: the size matches and it is private.
