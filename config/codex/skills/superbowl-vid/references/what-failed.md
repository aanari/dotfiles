# What was tried and failed

Each of these cost a rejected cut, money or a wrong report on the way to the film that was approved. Read the
list before proposing an approach; most tempting shortcuts are on it.

## The film itself

| Tried | Why it failed | Do instead |
|---|---|---|
| Generated people with faces | They looked fake, and the owner saw it at once | Hands, backs, knees down, distance. No faces |
| A film of atmosphere with the product in one shot | "Abstract"; it did not show the product | The real product in every beat |
| Generating before the owner had read the script | Credits went on cuts whose story was then turned down | Script approved first, then spend |
| Short fragments joined with hard cuts in ffmpeg, the product pasted on top | "Really awful": no rhythm, soft 720p clips, the product small, no draft step | One composition, masters at final size, a large panel, a placeholder pass |
| Six seconds with one thing happening | "Too little happens in too many seconds" | Moment, product, payoff inside every six seconds |
| The product shown small beside the footage | The owner said it was not shown enough, then asked for it "larger" | A panel over the lower two thirds |
| A tight crop of one control, no title | "What am I looking at?" | A Title Case name for the action; open on a whole screen |
| An end-card slogan that answered nothing earlier in the film | The owner doubted it | One tagline: the hook, answered on the end card |
| The hook's question and answer said again near the end, as a turn-around | The owner heard a repeat: "it keeps repeating" | Say the hook once. The end card carries only its first line, with the new answer |
| Changing an end card the owner had already approved, to suit a new story | "The previous version was good" | An approved end card stays as it is; propose a change in the script, in words |
| Two recordings of one moment made at different times | A number on the product's screen changed between two shots a second apart | Record both in one run, or read every badge and count across the cut |
| A fault in the product's own screen filmed and delivered | The owner saw text sitting low in its box; it was a real fault, live | Fix the product, record again, and say it was the product |
| A list of ticks over one unchanged shot | It reads as a list of features | Each tick changes the scene behind it |
| A confirmation screen of five paragraphs in the panel | Unreadable in a second, and one sentence contradicted the ticks after it | Cut from the tap to the result |

## Sound

| Tried | Why it failed | Do instead |
|---|---|---|
| Each clip's own generated sound, clip after clip | Each had its own music; the song changed at every cut | One music bed; natural sound made separately |
| Writing "No music" in the footage prompt and trusting it | Five of seven clips came back with music | Generate silent; gate every sound |
| Paying for clips with sound, then replacing the sound | Twice the price for sound that was thrown away | `generate_audio: false` |
| Judging "is there music in this?" from a spectrum picture | Not reliable: quiet music and tonal natural sound look alike | The machine listener (`stem_gate.py`) |
| Gating only the raw stem | Trims, fades and gain moved a passing stem over the line | Gate each stem as mixed (`mix.sh --gate`) |
| A stem with near-silent seconds | Silence scored as music and failed the gate | Ask for a continuous background; trim to the clean seconds |
| A phone-speaker check that compared the folded-to-mono loudness with the stereo loudness | A healthy mix always reads a few LU lower folded, so it flagged everything | Compare what the fold keeps (L+R) with what it cancels (L-R) |
| Matching loudness to an earlier cut's average level | -21 LUFS: correct by the wrong measure, too quiet | Measure LUFS; aim for -17 to -13 |
| A sparse musical opening left as it came | The hook sat 7 dB under the rest of the film | `lift_db` on the bed's first seconds |
| A fade placed before a delayed sound began | A silent stretch in the middle of a cut that was sent | The audio check's level-per-second and silence lines |
| Every leap the music makes reported as a fault | Four false flags on a clean mix | Give the check the bed alone (`--bed`): those become notes |

## Checking and reporting

| Tried | Why it failed | Do instead |
|---|---|---|
| Judging a cut from a few stills picked by guess | Dead time after a cut and a confusing crop got through | Frame sheets of every beat, opened at full size |
| Reading a sheet's small cells only | Small print and text clipped at an edge do not show at that size | Pull each new thing as a full-size frame |
| Explaining a prompt from memory | The explanation was wrong; the request file said otherwise | Keep every request beside its clip and read it |
| Assuming clips needed upscaling | They were already at the film's size | `ffprobe` before proposing work |
| Sending a cut whose sound had only been measured for loudness | The owner found the sound "weird" | The whole audio check, and say plainly that nobody heard it |
