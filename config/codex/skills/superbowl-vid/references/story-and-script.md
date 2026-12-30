# Story, script and money

Read this before writing a script or asking for a budget. Every example uses Supperly, a made-up dinner-planning
app. Replace every word of it.

`<skill>` is this skill's folder.

## Before any money

Two approvals come first, in this order, and both are the owner's own words in the conversation:

1. **The story and the script.** Send the script as text (the template is `assets/script-template.md`): the hook,
   each beat with its real-life moment, its title, what the product does on screen and its payoff line, the end
   card, the length. Nothing is generated until the owner says yes to it. On the project this method comes from,
   several cuts were turned down for their story after credits had gone on them; the owner then asked to see
   every script before anything more was generated.
2. **Every paid generation, with a cap.** List the shots, the music and the sound with the price of each and the
   total, and ask for a cap ("seven clips, one piece of music, seven sounds: about $11; may I spend up to $15?").
   A yes covers that list and that cap, nothing after it. A re-roll counts against the cap.

While waiting for either yes, do the free work: lay the film out with placeholders and record the real screens.

Keep a spend log from the first cent, one line the moment a generation is started (not when it succeeds: a
rejected clip costs the same):

```
1.20 footage plan 1080p 6s no sound
1.60 footage late 1080p 8s no sound
1.60 footage late retake (first take rejected: a face showed)
0.60 music bed 47s instrumental
0.12 sound from picture: plan 6s
```

Total it with `awk '{s+=$1} END {printf "%.2f\n", s}' spend.txt` and put the total and the cap in every report.
Never buy credits, enter card details or create an API key for the owner. If an account asks for payment, stop
and say so.

Show a small thing before a large one: one finished beat (six seconds) proves the look for the price of one clip.

## The shape that worked

```
hook        a line everyone has said, and its flat answer, as large text over one real-life shot
beat x 4-6  real-life moment -> the action named in a title -> the REAL product doing it, large -> one payoff line
acting beat the product does several things from one sentence: the same, then ticks landing one by one
end card    the hook's first line again, the answer, the product's name
```

Supperly, 45 seconds:

| Part | On screen | Text |
|---|---|---|
| Hook | A hallway at six in the evening, a bag dropped by the door | “What’s for dinner?” / “…No idea.” |
| Beat | A full fridge seen from inside; the week's plan filling in the app | Planning the Week → "Seven dinners. One tap." |
| Beat | A supermarket trolley from behind; an item appearing on the shared list | Sharing the List → "Everyone adds. Nobody forgets." |
| Acting beat | Rain on a bus window; one sentence typed; three ticks | Telling It You're Late → Dinner Moved / Oven Timer Reset / Family Told → "One sentence. Dinner handled." |
| End card | Brand colour | “What’s for dinner?” / Sorted. / Supperly |

Why each part is there:

- **The hook is something the viewer has said out loud.** It needs no explaining and it sets up a question the
  product answers. It is text on screen, not a voice: nobody speaks anywhere in the film, because a generated
  voice needs a face and a maker who cannot hear cannot check it.
- **Real screens carry the product, generated footage carries the feeling.** Never draw or generate a product
  screen. A film that was all footage was rejected as "abstract"; a film that was all screens is a demo.
- **The title names the action** ("Sharing the List"), in Title Case, large over the moment and again on the
  panel's bar. Without it the owner asked "what am I looking at?" of a perfectly good screen.
- **The product is large.** The panel covers the lower two thirds of the frame. A product shown small was the
  most repeated complaint.
- **The payoff is one short sentence** in sentence case, four or five words, saying what the person gained.
- **One tagline.** The hook and its answer on the end card are the tagline. A second slogan weakens both.
- **The end card answers the hook** and holds a little longer than feels needed. No web address unless asked.

- **The hook is said once.** Do not bring its question and answer back before the end card, even turned around:
  it is heard as a repeat. Let the last scene run without words and leave the line to the card.

### The longer shape, with a story at the end

The owner's favourite cut runs 54 seconds. It is the 45-second shape with one change: the last acting beat became a small
story, about 17 seconds, in which the real world changes because of one sentence. In Supperly's terms:

| Bars | On screen | Text |
|---|---|---|
| 1-2 | Two neighbours at a gate, seen from behind | “We should have you over sometime.” |
| 1-2 | The sentence typed to the product at once, over the same gate, blurred | Planning a Dinner |
| 1 | An empty table in a garden; then the same frame with lights on | Found an Evening |
| 1-2 | A cloth goes down; people arrive, from behind | The Patels Invited / Two More Coming |
| 2 | The light changes; the product's own page shows the new time | Rain? Moved Inside |
| 1 | The full table | “Sometime” is Friday. |
| 1 | A quiet last moment, no words, then the end card | |

- **It starts with a line everyone has said and never acted on**, and the payoff turns that same word around. This is a second
  small hook inside the film; it is not the main hook said again.
- **Each tick changes the scene behind it.** The lights come on as the tick lands. A tick over an unchanged shot is a list.
- **One place, seen filling up.** Make the empty frame first and edit it into the full one, so that it is the same garden.
- **Leave the last moment without words.** Words there were heard as a repeat of the opening.
- Expect it to show the product doing things it cannot do yet. Ask the owner about each one before generating, again before the
  film goes anywhere public, and keep the list.

Choosing beats: list the most impressive, time-saving or joy-inducing things the product does and keep the ones
a stranger understands in three seconds. Looking something up is a weaker beat than the product doing something
for you; end on a beat where it acts. If that beat shows something the product cannot do yet, the owner must say
so is fine, and it goes on the list in `references/review-and-delivery.md`.

## Seconds

The film runs at 24 frames a second. These lengths are what the approved film used:

| Part | Frames | Seconds | Inside it |
|---|---|---|---|
| Hook | 98 | 4.08 | first line at frame 10, second at 60 |
| Beat | 140 | 5.83 | moment and title 0-26, product 26-104, payoff 104-140 |
| Acting beat | 192 | 8.00 | product 26-116, ticks from 122 nine frames apart, payoff at 160 |
| End card | 90 | 3.75 | first line at 8, answer at 28, name at 42 |

About one second of moment, a little over three of product, a second and a half of payoff. "Too little happens in
too many seconds" was a rejection: three things happen in every six seconds, and no shot of the product sits
still for longer than two.

**Cut to the beat of the music.** Once the bed is chosen, find its bar length (a 100 beats-a-minute piece has bars
of 2.4 s) and start every shot and every large word on a bar, to the nearest frame. Lengths then come in bars, not in
round seconds, and the end card lands on the last chord. Ask before growing the film past the agreed length.

The 54-second film is 1296 frames, cut to bars of 2.4 s: opening 4.8, three beats of 4.8, an acting beat of 7.2, the story from
26.4 to 46.8, one quiet bar, and an end card of two bars with the answer on the last chord. The new footage, stills, music and
sound for it cost $9.23 of a $10 cap; the corrections after the owner watched it cost nothing, because they were new
recordings, a new mix plan and a new render of footage already paid for.

How 45 seconds was reached: the first cut was five beats and an end card, about 30 seconds. The owner needed 45.
Adding the hook (4 s), one acting beat (8 s) and a slightly longer end card gave
98 + 5 x 140 + 192 + 90 = 1080 frames = 45.000 s exactly. Do the same sum for any length before generating:

```
python3 <skill>/scripts/beat_times.py film.json --target 45
```

It prints where each part starts and how many frames are over or short. Change beat lengths in `film.json` until
it says "exact".
