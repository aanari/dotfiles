---
name: superbowl-vid
description: Make a short cinematic product ad (a "Super Bowl style" spot, sizzle reel, launch, promo or hype video of about 30 to 60 seconds) from AI-generated real-life footage with the real product's own screens laid large over it in Remotion, one music bed, and machine checks of every frame and every second of sound for a maker who cannot watch or hear. Use this whenever the user asks for a product commercial, ad, spot, sizzle, teaser or launch video, says "superbowl" or "superbowl_vid", wants an app shown off in a short film, or wants a cut's sound or picture checked before it is sent, even if they only say "make a video about the app". Covers the script and spend approvals, footage prompts, screen recording, the composition, the mix, the audio check, the review checklist and delivery, and lists what was tried and failed.
---

# Make a short cinematic product ad

One film of 30 to 60 seconds. Real-life footage from a video model carries the feeling. The real product's own
screens, laid large over that footage, carry the product. One piece of music runs under all of it. The method
was built by a maker who can neither watch motion nor hear sound, so every step ends in something a machine can
check, and what no machine can judge is said out loud.

`<skill>` is this file's folder. Every script takes its paths as arguments and prints its usage with `--help`.

## Two gates before any money

1. **The script is approved first.** Send the story as text (`assets/script-template.md`) and wait for the
   owner's yes. Generate nothing before it.
2. **Every paid generation has a yes and a cap.** Price the list, ask for a cap, log each spend as it starts.
   Never buy credits, create keys or enter card details for the owner.

## The steps

1. **Write the script**: a hook everyone has said, four to six beats, an end card that answers the hook. A beat
   is a real-life moment, a Title Case name for the action, the real product doing it, one payoff line.
   → `references/story-and-script.md` (the 45-second shape, the 54-second one with a story at the end, the spend log)
2. **Lay it out for free.** Copy `assets/remotion/`, `npm install`, write the film into `film.json`, then
   `bash <skill>/scripts/make_placeholders.sh .` and `bash <skill>/scripts/rebuild.sh . --picture-only`.
   Settle length, titles and timing before any footage exists. → `references/real-screens.md`
3. **Record the real product** from a local copy with made-up data, at a phone's size, with
   `node <skill>/scripts/record_screen.mjs`. Its tap times go into `film.json`. → `references/real-screens.md`
4. **Generate the footage** one clip at a time, at the film's final size, without sound, and look at each clip
   on a frame sheet before the next. → `references/footage.md`
5. **Make the sound**: one instrumental bed, natural sound made from each clip's picture, every sound through
   the machine listener (`stem_gate.py`), then `sound/mix.plan`. → `references/sound.md`
6. **Build and check**: `bash <skill>/scripts/rebuild.sh .` renders, mixes, joins, makes the small copy, runs
   the audio check and writes frame sheets. Fix every FLAG; report every NOTE. → `references/sound.md`
7. **Review before anyone sees it**: every sheet at full size, then the checklist.
   → `references/review-and-delivery.md`
8. **Deliver** the master, the small copy and `NOTES.md` to the owner, privately. A web copy and cover only
   when the owner says the film may go public.
   → `references/review-and-delivery.md`

## What holds from start to finish

- **No faces.** Hands, backs, distance.
- **Real screens only**, never stretched, never invented. A phone in the footage only glows.
- **The product is large and the action has a name.** Small print comes out.
- **One tagline**: the hook, answered on the end card. No web address unless asked.
- **Nothing on screen contradicts a claim.** Anything shown that the product cannot do yet is listed for the
  owner, who decides.
- **Say plainly that nobody who made it could hear it**, what the machine checked and what it cannot tell.
- **Nothing goes to anyone but the owner** until the owner says so.

Before proposing a shortcut, read `references/what-failed.md`. Most shortcuts are on it.

## Scripts

- `beat_times.py`: where each part starts and how long the film is.
- `make_placeholders.sh`: stand-ins for every picture file.
- `record_screen.mjs`: the real product at phone size, every tap logged.
- `stem_gate.py` with `listen.swift`: the rule a sound must pass (macOS).
- `mix.sh`: the sound track from a plan; `--gate` tests each stem as mixed.
- `audio_check.py`: loudness, clipping, holes, phone speaker, listener.
- `frame_sheets.sh`: sheets for each beat; single frames at full size.
- `rebuild.sh`: all of it in one command.

Needs `ffmpeg`, `python3` and `node`. Remotion and Playwright live in the film's own folder.
