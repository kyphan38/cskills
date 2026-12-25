---
name: clip
description: Turn a folder of trip or running photos and clips (iPhone HEIC, JPG, MOV) into a short 9:16 TikTok video, storyboard first. Scans the folder, lists every moment, agrees the story, template and look with the user, writes a storyboard.md they can edit, and only then renders with ffmpeg (color look, slow photo push, type, natural sound) and self-reviews the frames. Use when the user gives a folder of photos or videos and asks for a clip, a TikTok, a travel or running video, or runs /clip.
argument-hint: scan <folder> [<folder>...] | plan <slug> | render <slug> [--only 1,4]
allowed-tools: Bash(python3 *), Bash(ffmpeg *), Bash(ffprobe *), Bash(sips *), Bash(mkdir *), Bash(ls *), Bash(cp *)
---

# clip

Arguments: `$ARGUMENTS`

Make short vertical videos from the user's own photos and clips. The user
approves; Claude does the work. Talk to the user in Vietnamese, short and
simple. Files, code and on-screen text stay English.

**Storyboard first.** Never render before the user has agreed the moments,
the template, the look and the storyboard. Rendering is the last step.

Read `style.md` (taste rules learned from feedback) before planning.

## Library

`~/Downloads/clips/<slug>/` per video (slug: short, lowercase, e.g.
`sg-day01`, `run-2025-11-14`):

- `scan/` - `scan.json`, `moments.md`, `clips_N.jpg`, `photos_N.jpg`
- `looks.jpg` - the look comparison
- `storyboard.md` - the plan the user edits
- `<slug>.mp4`, `<slug>_preview.mp4`, `review.jpg` - render output

`~/Downloads/clips/history.md` - one block per finished video: template,
look, hook, what the user liked and disliked. Read it when planning, so a new
video does not repeat the last one.

Scripts live in this skill's `scripts/` folder. They need `python3` with
Pillow, numpy and opencv, plus `ffmpeg` (no drawtext needed; type is drawn
with Pillow). macOS only (uses `sips` and system fonts).

## Steps

Do one step, show the result, wait for the user. Each step is one message.

### 1. `scan <folder>...`

1. Pick a slug, create the library folder.
2. `python3 scripts/scan.py ~/Downloads/clips/<slug>/scan <folder> [<folder>...]`
3. Read `moments.md` and the contact sheets. Do not open single files yet:
   the sheets are the cheap pass. Use `scan.json` shake numbers (`jit` high
   = hand shake) to find steady windows in clips.

### 2. Moments

Show the user a table of **every** moment found, in time order:

| # | time | place | what happens | clips / photos | best candidates | skip |

- `place`: from GPS if any, else your guess from the frames; write `?` when unsure.
- `what happens`: the action, in a few words ("tap card at MRT gate",
  "walk Haji Lane", "sunset at crossing").
- `best candidates`: 1 to 3 file numbers with a reason (steady, wide, light).
- `skip`: why the rest are out (blur, shake, duplicate, owner's face, screenshot).

Then ask: which moments to keep, and anything you could not name.

### 3. Concept

Propose, in one short message:
- a template from `style.md` and why it fits these moments,
- a hook (first 1 to 2 seconds),
- the shot count per kept moment (see Shot roles in `style.md`) and the
  target length,
- a look. Make `looks.jpg` with 3 or 4 frames from different moments:
  `python3 scripts/looks.py ~/Downloads/clips/<slug>/looks.jpg day <file@sec> ...`
  then send it with SendUserFile and recommend one.
- Ask whether every shot gets time and place, or only the first shot of
  each moment.

### 4. `plan <slug>` - storyboard

Write `storyboard.md` (format below). Fill `why` for every shot. Put `?` in
any cell you cannot fill (place names, text). Show it as a table in chat,
list the open `?` cells, and ask for changes. Edit the file on each answer.
Run `python3 scripts/render.py <storyboard> --check` before saying it is ready.

### 5. `render <slug>`

Only after the user says to render.

1. `python3 scripts/render.py ~/Downloads/clips/<slug>/storyboard.md`
   (`--only 1,4` renders a few shots to test a change).
2. Read `review.jpg`. Check: type over the subject, type in the TikTok safe
   area, faces the user did not want, two shots that look the same, a shot
   that breaks time order, a shot too dark or too bright next to its neighbors.
   Fix in the storyboard (`adjust`, `start`, swap file) and render again.
3. Send `<slug>_preview.mp4` with SendUserFile. Give the full file path for posting.
4. Say what you could not check (you see frames, you do not hear sound).

### 6. Learn

After the user's feedback on a render:
- append the video to `history.md` (template, look, hook, liked, disliked),
- if the feedback is a rule that will hold for next time, propose the line
  to add to `style.md`, and add it on yes. This skill lives in the public
  cskills repo: write rules, never names or personal details.

## storyboard.md format

```
# Singapore Day 01

- sources: ~/Downloads/trip_d1_a, ~/Downloads/trip_d1_b
- look: cool-deep
- mark: D01

| # | file | start | dur | tone | time | place | text | sound | adjust | why |
|---|------|-------|-----|------|------|-------|------|-------|--------|-----|
| 1 | IMG_1582.MOV | 0.3 | 1.25 | day | | | knockout: DAY / 01 | | | first step of the trip |
| 2 | IMG_1621.HEIC | - | 1.25 | day | 12:17 | Changi | | IMG_1615.MOV@5 | brighter | arrival hall |
| 9 | IMG_1870.mov | 5.5 | 3 | night | | | end: Singapore / 01°17'N 103°51'E | | | end card |
```

- `file`: name only; it is looked up in `sources`.
- `start`: seconds into a clip; `-` for a photo.
- `dur`: seconds, on a 0.25 grid (fits 120 BPM music added later in TikTok).
- `tone`: `day`, `dusk` or `night` (variant of the look).
- `time` / `place`: small type top left / bottom left; empty = none.
  `^Place` puts the place under the time instead (when the bottom covers the subject).
- `text`: `knockout: WORD / WORD` (clip shows inside big letters) or
  `end: TITLE / subline`; empty = none.
- `sound`: photos have no sound; borrow a nearby clip as `FILE@seconds`.
  Empty on a photo = silence; empty on a clip = its own sound.
- `adjust`: this shot's own correction, applied before the shared look.
  Sliders (Lightroom style, about -100..100; `exp` -1..1):
  `exp contrast hi sh temp tint sat`, e.g. `exp=+0.3 hi=-30 sh=+20 temp=-10`.
  Words also work: `brighter darker warmer cooler more-color less-color`.
  `raw` turns off the auto pass for this shot.
- `fx`: effects joined with `+`, e.g. `whip + burst`, `split3: A.jpg, B.jpg + leak`.
  Transitions into this shot (the shot before plays a bit longer, so cuts stay on the grid):
  `dissolve` (0.4 s fade), `whip` (0.25 s slide with a soft whoosh), `flash` (0.2 s white).
  Shot effects: `pan` (photo slides sideways instead of zooming), `type` (labels type in),
  `leak` (warm light passes over), `ramp` (clip slow, then fast), `burst` (marks a fast
  run of short shots; no render change), `split3: B, C` (three photos as stacked panels
  that slide in), `grid: 8 files` (nine photos pop in as a grid, then dive into this shot's file;
  give it 2 s).
- `why`: the reason the shot is there; the renderer ignores it.
- A `?` anywhere (except `why`) stops the render.

Header options: `- labels: type` makes every label type in. `- mark: D02` is the corner mark.

## Color: per shot, then one look

Two layers, like a colorist:
1. **Correct each shot** (automatic, then `adjust`): the renderer measures
   every shot and pulls a color cast halfway to neutral (not at night),
   stretches a flat shot toward full black and white, and pulls exposure
   halfway to the tone's target. Then Claude looks at each shot in
   `review.jpg` and writes sliders in `adjust` for what still looks off:
   blown sky (`hi=-30`), dark faces of buildings (`sh=+20`), green cast
   (`tint=+10`), a shot warmer than its neighbors (`temp=-15`).
2. **One look** for the whole video, so it feels like one story.

Always explain a slider in the chat in plain words ("hạ vùng sáng để thấy mây").

Looks: `cool-deep`, `humid-film`, `mono-noir`, `moss`, `neon-dusk` (defined in `scripts/grade.py`).

## Before rendering, confirm

Like a pro editor's pre-production list, settle these in the concept or storyboard step
(decide yourself when the user asks you to):
- sound: natural only, music added later in TikTok (cut on the 0.25 s grid), or a given song
  (measure its beats and cut on them),
- sound effects (only a soft whoosh on whips, made from noise, nothing downloaded),
- labels on every shot or only the first shot of a moment,
- clean clip windows: check start, middle and end frames of each window for blur, shake
  and people blocking the subject before writing `start`.
Specs need no question: 9:16, 1080x1920, 30 fps. iPhone footage is SDR (check
`color_transfer` is `bt709`), so no LUT and no proxies.
