# Real-life footage from a video model

Read this before writing a footage prompt or paying for a clip. Each clip is a few seconds of real life (a
kitchen, a lake, a doorway) that carries the feeling of a beat. It never shows the product.

`<skill>` is this skill's folder.

## Model and settings

The approved film used Veo 3.1 (reached through fal, model `fal-ai/veo3.1`). Any model that makes a photoreal,
single-take clip at the film's size will do; the rules below are about the request, not the vendor.

```json
{
  "prompt": "...",
  "aspect_ratio": "9:16",
  "duration": "6s",
  "resolution": "1080p",
  "generate_audio": false,
  "negative_prompt": "text, captions, subtitles, letters, numbers, signage, logos, watermark, faces, close-up of faces, cartoon, CGI look",
  "auto_fix": true
}
```

- **Final size from the start.** The film is 1080x1920, so each clip is made at 1080p tall. Nothing is upscaled.
  Earlier 720p clips looked soft next to the product's sharp screens. Before saying a clip "needs upscaling",
  read its size with `ffprobe`.
- **Length.** The model offered 4, 6 or 8 seconds. A 5.8-second beat takes a 6-second clip; the 8-second acting
  beat takes an 8-second one. Do not join two clips to fill a beat.
- **No sound.** `generate_audio: false` halves the price, and the model's sound cannot be trusted anyway (see
  below). The sound is made afterwards, from the picture (`references/sound.md`).
- **Price, when this was written:** $0.20 a second without sound, $0.40 with. So $1.20 for a 6-second clip,
  $1.60 for 8. Read the price on the model's own page before asking for a cap.
- **One at a time.** Start one generation, look at the result, then start the next. Save the request beside the
  clip (`plan.req.json` next to `plan.mp4`); when someone asks what a prompt said, read the file.

Reach the vendor however the owner already does (their signed-in page, or a key they have put in the
environment). Do not create keys or accounts for them.

## How the prompts were written

One paragraph, in this order. The Supperly "asking" beat:

> Vertical 9:16 cinematic live-action shot. Golden early-evening light in a calm kitchen. Seen from behind and
> above the shoulder, an adult in a plain cream sweater stands at a wooden counter. In the upper half of the
> frame their hands set down a wooden spoon, pick up a smartphone in a plain case and tilt it toward themselves,
> its screen turned away from the camera so only a soft glow lights their hands. Beyond, out of focus, a window
> onto a garden. The lower half of the frame is the counter top with a chopping board, two tomatoes and a
> folded cloth. The camera is locked off with a very slow push in. Photorealistic, shot on a cinema camera with
> a 50mm lens, shallow depth of field, warm natural color. No text, no letters, no numbers, no logos, no faces
> visible.

1. **Format and light**: "Vertical 9:16 cinematic live-action shot", then the time of day and the place.
2. **Who, without a face**: from behind, from above the shoulder, hands only, knees down, or at a distance. Say
   it in the prompt and again in the negative prompt. Generated faces looked fake in every test, and a
   believable stranger's face in an ad is a problem of its own.
3. **One action that takes the whole clip.** One continuous take; no cuts, no "then we see".
4. **Where things sit.** The product panel covers the lower two thirds of the frame for most of the beat, so the
   subject goes in the upper half and the lower half is calm (a table top, water, a floor).
5. **A phone only glows.** Its back is to the camera, "so only a soft glow lights their hands". A model asked to
   show a screen invents one, with invented words on it, in a film about a real product.
6. **Camera**: "locked off", or "locked off with a very slow push in". Handheld and whip moves fight the panel.
7. **Look**: "Photorealistic, shot on a cinema camera with a 50mm lens, shallow depth of field" and the colour.
8. **What must not appear**: "No text, no letters, no numbers, no logos, no faces visible." Nothing in the prompt
   names the product, the company or a real person.

If the clip is generated with sound, add "Audio: (the natural sounds). No music, no dialogue, no narration."
Know that the model adds music anyway: five of the seven clips made with sound came back with a tune in them, every one
of them over a prompt that said "No music". That is why
the sound is made separately and every sound goes through the listener.

## Stills first, and scenes that must hold together

- **Make the still before the clip.** An image model draws the frame for a few cents; look at it, correct it, then
  animate it from that frame. A wrong composition costs cents, not dollars.
- **A place seen twice** (a yard empty, then full) starts as one still edited into the other, and the clip goes from
  the first frame to the last frame. Two separate prompts give two different places.
- **A shot that must run long** can play forward and then back when nothing in it shows a direction (breeze, light,
  water). People walking cannot.
- **Look for people who fade in or out** near the first and last seconds, one by one: the model loses the ones at the edge.
- **Text-to-video can come back with black bars** at a tall size. Measure the frame's edges; starting from a still
  at the film's size avoids it.

## Looking at a clip

Make a sheet and open it at full size, then pull any doubtful frame alone:

```
bash <skill>/scripts/frame_sheets.sh clip.mp4 one-beat.json sheets/     # one-beat.json: [{"name":"plan","start":0,"end":6}]
bash <skill>/scripts/frame_sheets.sh --frame clip.mp4 2.4 sheets/plan-2.4.jpg
```

Reject or repair on any of these:

- a face, or anything face-shaped in the blur behind;
- letters, numbers, a logo, a sign, a watermark;
- a hand with the wrong number of fingers held still enough to count;
- an object that appears, vanishes or doubles (a third shoe turned up in the middle of one shot);
- black bars, or the subject sitting where the panel will cover it.

Repair before paying again:

| Fault | Repair in `film.json` |
|---|---|
| A glitch in the middle of the opening shot | `opening.cut`: play to one frame, resume after the glitch, and let the second line of text land on the cut |
| A bar or a stray sign at an edge | the beat's `fit`: scale 1.05 from the opposite edge |
| A slow start | the beat's `skip`: frames to drop at the head |

Re-roll when a face shows or the action is wrong, and change the prompt, not only the seed. Say what must be out
of the frame: the first take of someone asleep on a sofa showed their face; the retake said "the head and
upper body are outside the frame the whole time, so no head and no face is ever seen", added "head, hair,
sleeping face" to the negative prompt, and framed two feet in striped socks. Keep the rejected file, named as
rejected, and its line in the spend log.
