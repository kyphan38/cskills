"""Render a 9:16 clip from an approved storyboard.md.

Usage:
  python3 render.py <storyboard.md> --check          validate only (files, times, open "?" cells)
  python3 render.py <storyboard.md> [--only 1,4]     render (all shots, or a few to test)

Writes next to the storyboard: <slug>.mp4 (full quality), <slug>_preview.mp4 (small, for the
phone) and review.jpg (one frame per shot) so Claude can check the cut before showing it.
"""
import os, shutil, sys
from PIL import Image, ImageDraw, ImageFont

from common import FPS, H, W, fail, run
from frames import frames_grid, frames_split3, knockout, labels_input, leak_png, still
from grade import GRAIN, LOOKS, shot_fix
from storyboard import TRANS, parse, validate


def render_shot(work, i, s, grade, mark, typed):
    """One segment, dur + tail long (tail = next shot's transition overlap)."""
    L = s["dur"] + s["tail"]
    out = f"{work}/seg_{i:02d}.mp4"
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    af = (f"aresample=48000,aformat=channel_layouts=stereo,atrim=0:{L},asetpts=PTS-STARTPTS,"
          f"afade=t=in:d=0.04,afade=t=out:st={max(L - 0.04, 0)}:d=0.04")
    fx = s["fx"]
    if not s["photo"]:
        fix = shot_fix(s, s["path"])
        g = f"{fix},{grade}" if fix else grade
        if "ramp" in fx:  # first half at half speed, second half at double speed
            src_len = 1.25 * L
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(s["start"]), "-t", str(src_len), "-i", s["path"]]
            vin = (f"[0:v]fps={FPS},{fit},split[ra][rb];"
                   f"[ra]trim=0:{0.25 * L:.3f},setpts=2*(PTS-STARTPTS)[r1];"
                   f"[rb]trim={0.25 * L:.3f}:{src_len:.3f},setpts=0.5*(PTS-STARTPTS)[r2];"
                   f"[r1][r2]concat=n=2:v=1:a=0,fps={FPS},{g}")
        else:
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(s["start"]), "-t", str(L), "-i", s["path"]]
            vin = f"[0:v]fps={FPS},{fit},{g}"
    elif "split3" in fx or "grid" in fx:
        pattern, sample = (frames_split3 if "split3" in fx else frames_grid)(work, i, s, L)
        fix = shot_fix(s, sample)
        g = f"{fix},{grade}" if fix else grade
        cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pattern]
        vin = f"[0:v]setsar=1,{g}"
    else:
        n = int(round(L * FPS))
        img = still(work, i, s["path"])
        fix = shot_fix(s, img)
        g = f"{fix},{grade}" if fix else grade
        if "pan" in fx:  # slow sideways move, alternating direction
            x = f"(iw-iw/zoom)*on/{n}" if i % 2 == 0 else f"(iw-iw/zoom)*(1-on/{n})"
            zp = f"zoompan=z=1.12:x='{x}':y='(ih-ih/zoom)/2'"
        else:  # alternate push-in / pull-out
            z = f"1+0.06*on/{n}" if i % 2 == 0 else f"1.06-0.06*on/{n}"
            zp = f"zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'"
        cmd = ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-t", str(L), "-i", img]
        vin = f"[0:v]{zp}:d=1:s={W}x{H}:fps={FPS},setsar=1,{g}"
    nxt = 1

    # sound: own clip audio, a borrowed clip (sound column), or silence
    if s["sound_path"]:
        cmd += ["-ss", str(s["sound_at"]), "-t", str(L), "-i", s["sound_path"]]
        ain, nxt = f"[{nxt}:a]", nxt + 1
    elif s["photo"]:
        cmd += ["-f", "lavfi", "-t", str(L), "-i", "anullsrc=r=48000:cl=stereo"]
        ain, nxt = f"[{nxt}:a]", nxt + 1
    else:
        ain = "[0:a]"

    if "leak" in fx:
        cmd += ["-loop", "1", "-t", str(L), "-i", leak_png(work)]
        vin += f"[lk0];[lk0][{nxt}:v]overlay=x='-1400+(W+1400)*t/{L:.3f}':y=250:format=auto"
        nxt += 1

    text = s.get("text", "")
    if text.lower().startswith("knockout:"):
        cmd += ["-loop", "1", "-t", str(L), "-i", knockout(work, i, text[9:])]
        fc = (f"{vin},split[a][b];[a]eq=brightness=-0.30:saturation=0.3,gblur=sigma=18[bg];"
              f"[{nxt}:v]format=gray,scale={W}:{H}[m];[b][m]alphamerge[fg];[bg][fg]overlay,format=yuv420p[v]")
    else:
        lab, seq = labels_input(work, i, s, mark, typed or "type" in fx)
        if lab:
            cmd += lab
            if seq:
                fc = f"{vin}[v0];[v0][{nxt}:v]overlay=eof_action=repeat,format=yuv420p[v]"
            else:  # static type fades in over 6 frames: cuts stay hard, type stays calm
                fc = (f"{vin}[v0];[{nxt}:v]format=rgba,fade=t=in:d=0.2:alpha=1[t];"
                      f"[v0][t]overlay,format=yuv420p[v]")
        else:
            fc = f"{vin},format=yuv420p[v]"
    fc += f";{ain}{af}[a]"
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(L), "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-c:a", "aac", "-b:a", "192k", out]
    run(cmd)
    return out


def whoosh(work):
    """A short airy swish for whip transitions, made from filtered pink noise (no download)."""
    p = f"{work}/whoosh.wav"
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.4:c=pink:r=48000:a=0.6",
         "-af", "highpass=f=600,lowpass=f=5000,afade=t=in:d=0.14,afade=t=out:st=0.16:d=0.24,"
                "volume=0.45,aformat=channel_layouts=stereo", p])
    return p


def assemble(work, shots, segs, out, look):
    """Join segments: hard cuts by concat, transitions by xfade; audio cut hard on the grid,
    plus a whoosh at each whip; then grain, vignette, fade out and loudness."""
    total = sum(s["dur"] for s in shots)
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for p in segs:
        cmd += ["-i", p]
    fc, acc, t = [], "v0", 0.0
    for i in range(len(segs)):
        fc.append(f"[{i}:v]fps={FPS},settb=AVTB,format=yuv420p,setsar=1[v{i}]")
    for i in range(1, len(segs)):
        t += shots[i - 1]["dur"]
        tr = shots[i]["trans"]
        if tr:
            name, d = TRANS[tr]
            fc.append(f"[{acc}][v{i}]xfade=transition={name}:duration={d}:offset={t:.3f}[x{i}]")
        else:
            fc.append(f"[{acc}][v{i}]concat=n=2:v=1:a=0[x{i}]")
        acc = f"x{i}"
    fc.append(f"[{acc}]noise=alls={GRAIN[look]}:allf=t,vignette=PI/6,"
              f"fade=t=out:st={max(total - 0.6, 0):.3f}:d=0.6,format=yuv420p[vout]")
    for i, s in enumerate(shots):
        fc.append(f"[{i}:a]atrim=0:{s['dur']},asetpts=PTS-STARTPTS[a{i}]")
    fc.append("".join(f"[a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[ac]")
    whips, t = [], 0.0
    for i, s in enumerate(shots):
        if i and s["trans"] == "whip":
            whips.append(max(t - 0.12, 0))
        t += s["dur"]
    if whips:
        cmd += ["-i", whoosh(work)]
        k = len(segs)
        fc.append(f"[{k}:a]asplit={len(whips)}" + "".join(f"[w{j}]" for j in range(len(whips))) if len(whips) > 1
                  else f"[{k}:a]anull[w0]")
        for j, at in enumerate(whips):
            ms = int(at * 1000)
            fc.append(f"[w{j}]adelay={ms}|{ms}[wd{j}]")
        fc.append("[ac]" + "".join(f"[wd{j}]" for j in range(len(whips)))
                  + f"amix=inputs={len(whips) + 1}:normalize=0:duration=first[am]")
        last = "am"
    else:
        last = "ac"
    fc.append(f"[{last}]loudnorm=I=-18:TP=-2:LRA=9,afade=t=out:st={max(total - 0.8, 0):.3f}:d=0.8[aout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    run(cmd)
    return total


def main():
    args = sys.argv[1:]
    if not args:
        fail(__doc__)
    sb = os.path.abspath(os.path.expanduser(args[0]))
    meta, shots = parse(sb)
    _, look = validate(meta, shots)
    total = sum(s["dur"] for s in shots)
    print(f"{len(shots)} shots, {total:.2f}s, look {look}", file=sys.stderr)
    if "--check" in args:
        for s in shots:
            fx = " + ".join(s["fx"])
            print(f"  {s['#']:>2} {s['file']:<16} {s['dur']:>5}s  {s.get('time',''):<6} "
                  f"{s.get('place',''):<16} {fx}", file=sys.stderr)
        return

    only = None
    if "--only" in args:
        only = {x.strip() for x in args[args.index("--only") + 1].split(",")}
        shots = [s for s in shots if s["#"] in only]
    for i, s in enumerate(shots):
        nxt = shots[i + 1]["trans"] if i + 1 < len(shots) else None
        s["tail"] = TRANS[nxt][1] if nxt else 0.0

    base = os.path.dirname(sb)
    slug = os.path.basename(base) + ("_test" if only else "")
    work = f"{base}/.work"
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    grades = LOOKS[look]
    typed = meta.get("labels", "").lower() == "type"
    segs = []
    for i, s in enumerate(shots):
        segs.append(render_shot(work, i, s, f"{grades[s['tone']]},format=yuv420p", meta.get("mark", ""), typed))
        print(f"shot {s['#']} done", file=sys.stderr)

    out = f"{base}/{slug}.mp4"
    total = assemble(work, shots, segs, out, look)
    # small copy for the phone (chat uploads stop at 30 MB)
    run(["ffmpeg", "-v", "error", "-y", "-i", out, "-c:v", "libx264", "-preset", "slow", "-b:v", "6M",
         "-maxrate", "7M", "-bufsize", "14M", "-c:a", "copy", "-movflags", "+faststart",
         f"{base}/{slug}_preview.mp4"])

    # review sheet: one frame from the middle of each shot
    t, frames = 0.0, []
    for i, s in enumerate(shots):
        p = f"{work}/rv_{i:02d}.png"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t + s['dur'] * 0.6:.2f}", "-i", out,
             "-frames:v", "1", "-vf", "scale=270:480", p])
        frames.append(Image.open(p))
        t += s["dur"]
    cols = min(len(frames), 9)
    sheet = Image.new("RGB", (cols * 274, ((len(frames) + cols - 1) // cols) * 484), "black")
    d = ImageDraw.Draw(sheet)
    lab = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 18)
    for j, (im, s) in enumerate(zip(frames, shots)):
        x, y = (j % cols) * 274, (j // cols) * 484
        sheet.paste(im, (x + 2, y + 2))
        d.text((x + 8, y + 456), f"#{s['#']} {s['file'][4:8]}", fill="yellow", font=lab)
    sheet.save(f"{base}/review.jpg", quality=82)
    print(f"done {out} ({total:.2f}s)", file=sys.stderr)


if __name__ == "__main__":
    main()
