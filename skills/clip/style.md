# Style rules

Taste rules learned from the user's feedback. Read before planning. Add a
rule only when the user agrees it holds for next time.

## Story

- Time order, always. Never jump back (plane, then airport, then plane is wrong).
- One idea per shot. Two shots that show the same thing back to back
  (two travelators, two walk-behind shots) is a repeat: keep the best one.
- Every shot needs a reason. A shot of just walking, with nothing to look
  at, is cut.
- Landmarks: wide over tight. A shot so close that you cannot tell what it
  is (a waterfall filling the frame) is cut or swapped for a wide one.
- Small actions with hands or feet work well (tapping a card at a gate,
  stepping onto a travelator).
- Art, murals and signs that say where you are make good place shots.
- Not by default: the owner's face (selfies), food photos. Strangers are
  fine when they are not the subject.

## Shot roles

Each kept moment gets shots by role:

| role | what | shots |
|---|---|---|
| establish | wide: where are we | 1 |
| action | something happens | 0 to 1 |
| detail | texture, art, sign | 0 to 1 |
| breathe | one long calm shot (sunset, water) | 0 to 1 per video |

A main moment: 2 to 3 shots. A minor moment: 1 shot. Pure transit: 0 or 1.
Photos and clips mix freely; prefer a clip when something moves, a photo
when the clip is shaky.

## Pace

- Hook 1.25 s, normal shot 1.25 to 1.5 s, breathe 2 s, end card 3 s.
- Fast is fine, but the brain must keep up: a simple shot at least 1 s, a busy shot
  1.25 to 1.5 s, any label on screen at least 1.5 s. Shots of 0.5 s only in a burst of
  3 or 4 shots of the same subject.
- A day: 20 to 25 s, about 15 shots. A day with two very different halves can be two
  videos, each with its own look.
- Durations on a 0.25 s grid.

## Effects

- Use 4 or 5 effects per video, not all of them.
- Calm videos: dissolve between moments, pan, typed labels, one or two light leaks,
  split3 for a set of details.
- Lively videos: whip between moments, a burst, a speed ramp, a grid to open a new part,
  one flash after the hook.

## Look

- One look per video. Tone (day, dusk, night) changes with the time of day.
- `cool-deep` for modern cities, glass, concrete, night skylines.
- `humid-film` for old towns, markets, warm streets.
- `mono-noir` for running, rain, strong shapes.
- `moss` for gardens and parks on gray days.
- `neon-dusk` for evenings with lights (keeps neon rich).
- Not too dark: the first Singapore render was too dark on a phone.
- Calm color, never loud. Grain and a soft vignette, nothing more.

## Type

- Mono, small, white with a soft shadow. Time top left, place bottom left,
  a short mark top right (e.g. `D01`).
- Big type only twice: the knockout hook and the end card.
- End card: place name with coordinates (liked).
- Ask each time whether every shot gets time and place, or only the first
  shot of a moment.
- Keep type inside the TikTok safe area (the renderer does this).

## Sound

- Natural sound from the clips, no music by default. Photos borrow sound
  from a clip of the same moment.

## Templates

- `day-in-order` - Day N of a trip. Hook (knockout `DAY / NN` over the first
  step of the day), moments in time order, one breathe shot, end card with
  coordinates.
- `photo-dump` - 10 to 15 photos, 0.5 to 0.75 s each, one look, end card.
- `one-place` - one place in depth: wide, mid, detail, detail, wide.
- `run-log` - running clips, `mono-noir`, small stats as type (km, time,
  day count).
- `loop` - last shot matches the first, so the video loops without a seam.
