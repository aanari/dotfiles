# The real product on screen

Read this before recording a screen or editing `film.json`. Every product pixel in the film is a recording of
the real product. Nothing is redrawn, mocked up or generated, and nothing is stretched.

`<skill>` is this skill's folder.

## Recording

Record a local copy of the product, filled with made-up data, at a real phone's size.

- **Local copy, made-up data.** Made-up people, made-up numbers that look lived-in (a list with twelve items,
  not two). Never a real customer's record: whatever is on screen ends up in a public film.
- **Only what the real product does**, unless the owner has said a beat may show something that is coming. A
  local copy often has features switched on that customers do not have yet. Write down each such thing.
- **A real phone's size, three times sharp.** 390x844 screen points at scale 3 gives 1170x2532 pixels, which is
  what a current phone draws. The film never scales the recording up by more than a hair, so the product's own
  type stays crisp at any zoom.
- **If the product has an assistant, run the real one** and record what it really answers. Save its words and
  what it actually did beside the recording; the review step needs them.

```
cd my-film                      # the film project; it needs playwright (npm i -D playwright)
node <skill>/scripts/record_screen.mjs --steps steps/list.json --name app-list
```

`steps/list.json` is a short list: open the page, sign in as the made-up user, `{"start": true}`, then taps,
typing and waits. The header of `record_screen.mjs` lists every step. It writes `public/app-list.mp4`,
`public/app-list-last.png` and `public/app-list.json`, which holds the time and position of every tap in the
recording's own pixels. Those numbers go straight into `film.json`.

Record each beat's action as its own clip, a little slowly, with a pause after each tap. Record again rather
than fix a recording in the edit. If the recorder reports frames a third of the expected width, the browser
ignored the scale and the clip is too soft to use.

The film this method comes from recorded a web build at phone size. A native app can be recorded from a
simulator at its pixel size instead, with the taps timed by hand; that route was not used and is untested here.

## The composition

`assets/remotion/` is a working Remotion project with nothing product-specific in its code. Copy it, then:

```
npm install                                             # Remotion is free for small teams; larger companies need its licence
bash <skill>/scripts/make_placeholders.sh .             # stand-ins for every file film.json names
bash <skill>/scripts/rebuild.sh . --picture-only        # the whole film, silent, with frame sheets
```

Do this before any footage exists: timing, titles, line breaks and the length are all settled for free.

`src/Spot.tsx` draws everything from `film.json`. Compositions: `Spot` (the film), `Beat-<id>` (one beat alone),
`Open`, `End`. A beat is drawn as layers, back to front: the footage; scrims; the title; the panel (a bar with
the title, and under it a window onto the recording, moved by a camera); tap marks and pulses; ticks; the payoff
line; an optional chip.

The numbers in `Spot.tsx` (panel 1000 wide and 1238 tall, 40 from the edges; title 126 px; payoff 104 px; tick
pills 780 x 116) are the ones the owner approved after asking for the product to be "larger". They are tuned for
1080x1920; change them together if the film is another shape. The font is a system one; set the brand's.

## `film.json`

| Field | Meaning |
|---|---|
| `fps`, `width`, `height` | 24, 1080, 1920 |
| `brand` | `name`, `color` (panel bar, ticks, end card), `icon` (a file in `public/`) |
| `recording` | `w`, `h`: the pixel size of the screen recordings |
| `opening` | `frames`, `footage`, `lines` (each `at` a frame, `text`), optional `cut` (`at`, `resumeFrom`) to jump over part of the shot |
| `end` | `frames`, `lines` (the first one `dim`), `nameAt` |
| `beats[]` | one entry for each beat, in order |

A beat:

| Field | Meaning |
|---|---|
| `id` | letters, digits, hyphens; names the composition `Beat-<id>` and the beat in every report |
| `frames` | the beat's length |
| `footage`, `skip`, `fit` | the real-life clip; frames to drop at its head; a scale and origin to crop an edge |
| `title` | the action, Title Case, one or two lines |
| `rec` | the recording the shots read from (a shot may name its own with `src`) |
| `panelIn`, `panelOut` | frames the panel rises and leaves |
| `shots[]` | `from`, `to` in beat frames, and either `rec` (seconds into the recording where the shot starts) or `img` (a still) |
| `keys[]` | camera keyframes: `f`, and `cx`, `cy`, `z` (what the centre of the window looks at, in recording pixels, and the zoom) |
| `taps[]` | `at`, `x`, `y`: a finger mark |
| `pulses[]` | `at`, `x`, `y`, `w`, `h`: an outline around something that changed by itself |
| `ticks[]`, `payoffAt` | results that land one by one after the panel leaves, and when the payoff follows them |
| `payoff` | one sentence, one or two lines |
| `chip` | a small real crop of the product (`src`, `w`, `h`) shown under the payoff |
| `sound` | what the audio check expects here: `music+natural` (default), `music`, `natural`, `silence` |

Setting a beat from a recording's `.json`:

- A shot starts a few frames before its tap. If the tap is at `t` seconds in the recording and the shot's `rec`
  is `r`, the tap mark's `at` is `shot.from + (t - r) x 24`. Copy `x` and `y` as they are.
- The last shot runs to `panelOut + 8`, because the panel is still on screen while it slides away.
- End on a still (`img`: the recording's `-last.png`, or a frame pulled from it) so the final state holds.
- The camera moves between keys with an ease. Two keys one frame apart make a cut: use one at every change of
  shot. Keep `z` between 0.86 and 1.0.

## What went wrong in panels, and the fix

- **Text clipped at the panel's left edge** at `z` 0.95: a wide screen needs 0.86 to 0.88. Look at the sheet.
- **An empty white panel for a second** after a tap, while the product was working: add a short shot of the
  product's own "working" state so something is always happening.
- **A tight crop of one control with no context** confused the owner. Open each beat on a screen a stranger can
  recognise, then move the camera in.
- **A confirmation screen of five paragraphs** cannot be read in the second it is on screen, and one of its
  sentences contradicted the ticks that followed. Small print comes out of the film: cut from the tap straight
  to the result.
- **A title too long for the bar**: the bar shrinks its type past 27 characters. Much longer than that may run
  off the bar: look at the sheet, and shorten the title rather than the type.
- **A tick too long for its pill**: 16 characters fit with room and about 20 is the limit. Title Case, a thing
  and what happened to it ("Oven Timer Reset").
- **Text low in its box, or squashed**: that was the product, not the crop. Fix it in the product and record again.
- **The camera moves when a box grows**: check that the tap circle still sits on the button after the layout changes.
