"""Scan trip folders: clip shake per 0.5s, capture times, GPS, and labeled contact sheets.

Usage: python3 scan.py <out_dir> <folder> [<folder> ...]

Writes to out_dir:
  scan.json            every file: kind, time, size, gps, and per-0.5s shake for clips
  clips_N.jpg          one row per clip, 10 frames across its length
  photos_N.jpg         40 upright photos per sheet, labeled with name and time
Nothing here sends data anywhere; it only reads local files.
"""
import io, json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageOps

VIDEO = (".mov", ".mp4", ".m4v")
PHOTO = (".heic", ".jpg", ".jpeg", ".png")
LABEL = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 16)


def probe_tags(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags",
                          "-of", "json", path], capture_output=True, text=True).stdout
    fmt = json.loads(out or "{}").get("format", {})
    tags = fmt.get("tags", {})
    return float(fmt.get("duration", 0)), tags.get("com.apple.quicktime.creationdate", ""), \
        tags.get("com.apple.quicktime.location.ISO6709", "")


def gray_frames(path, fps=10, w=96, h=170):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, h, w).astype(np.float32), fps


def shake(path):
    """move = mean frame shift, jit = how much the shift itself jumps (hand shake, not pans)."""
    fr, fps = gray_frames(path)
    shifts = [0.0] + [float(np.hypot(*cv2.phaseCorrelate(fr[i - 1], fr[i])[0])) for i in range(1, len(fr))]
    sharp = [float(cv2.Laplacian(f, cv2.CV_32F).var()) for f in fr]
    win, segs = fps // 2, []
    for s in range(0, len(fr) - win + 1, win):
        sh = np.array(shifts[s:s + win])
        segs.append({"t": s / fps, "move": round(float(sh.mean()), 2),
                     "jit": round(float(np.abs(np.diff(sh)).mean()), 2),
                     "sharp": round(float(np.mean(sharp[s:s + win])))})
    return segs


def load_raw(path, tmp):
    """Open any photo with its EXIF kept. HEIC goes through macOS sips first."""
    if path.lower().endswith(".heic"):
        subprocess.run(["sips", "-s", "format", "jpeg", "-Z", "1600", path, "--out", tmp],
                       capture_output=True, check=True)
        path = tmp
    im = Image.open(path)
    im.load()
    return im


def photo_meta(path, im_raw):
    exif = im_raw.getexif()
    t = (exif.get_ifd(0x8769).get(36867) or exif.get(306) or "")
    gps = exif.get_ifd(0x8825)
    loc = ""
    if gps and 2 in gps and 4 in gps:
        lat = sum(float(v) / 60 ** i for i, v in enumerate(gps[2])) * (-1 if gps.get(1) == "S" else 1)
        lon = sum(float(v) / 60 ** i for i, v in enumerate(gps[4])) * (-1 if gps.get(3) == "W" else 1)
        loc = f"{lat:+.5f}{lon:+.5f}"
    return t, loc


def frame_at(path, t, tw, th):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1", "-vf",
                        f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    return Image.open(io.BytesIO(p.stdout)) if p.stdout else None


def main():
    out, folders = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    files = sorted(os.path.join(f, n) for f in folders for n in os.listdir(f) if not n.startswith("."))
    clips = [f for f in files if f.lower().endswith(VIDEO)]
    photos = [f for f in files if f.lower().endswith(PHOTO)]
    report = {}

    for f in clips:
        dur, t, loc = probe_tags(f)
        report[os.path.basename(f)] = {"kind": "clip", "path": f, "dur": round(dur, 1), "time": t,
                                       "gps": loc, "segs": shake(f)}
        print("clip", os.path.basename(f), file=sys.stderr)

    TW, TH, COLS, ROWS = 135, 240, 10, 8
    for si in range(0, len(clips), ROWS):
        chunk = clips[si:si + ROWS]
        sheet = Image.new("RGB", (COLS * TW, len(chunk) * (TH + 18)), "black")
        d = ImageDraw.Draw(sheet)
        for r, f in enumerate(chunk):
            info = report[os.path.basename(f)]
            for c in range(COLS):
                t = 0.3 + max(info["dur"] - 0.6, 0) * c / (COLS - 1)
                im = frame_at(f, t, TW, TH)
                if im:
                    sheet.paste(im, (c * TW, r * (TH + 18) + 18))
                d.text((c * TW + 2, r * (TH + 18) + 1), f"{os.path.basename(f)[4:8]} {t:.0f}s",
                       fill="white", font=LABEL)
        sheet.save(f"{out}/clips_{si // ROWS + 1}.jpg", quality=80)

    PW, PH, PC, PER = 180, 320, 10, 40
    for si in range(0, len(photos), PER):
        chunk = photos[si:si + PER]
        sheet = Image.new("RGB", (PC * PW, ((len(chunk) + PC - 1) // PC) * PH), "black")
        d = ImageDraw.Draw(sheet)
        for j, f in enumerate(chunk):
            name = os.path.basename(f)
            raw = load_raw(f, f"{out}/.heic_tmp.jpg")
            t, loc = photo_meta(f, raw)
            im = ImageOps.exif_transpose(raw).convert("RGB")
            report[name] = {"kind": "photo", "path": f, "time": t, "gps": loc,
                            "orient": "H" if im.width > im.height else "V"}
            x, y = (j % PC) * PW, (j // PC) * PH
            th = ImageOps.contain(im, (PW - 4, PH - 22))
            sheet.paste(th, (x + (PW - th.width) // 2, y + 20))
            hhmm = t[11:16] if len(t) >= 16 else ""
            d.text((x + 4, y + 2), f"{name[4:8]} {hhmm}", fill="yellow", font=LABEL)
        sheet.save(f"{out}/photos_{si // PER + 1}.jpg", quality=80)
        print("photos sheet", si // PER + 1, file=sys.stderr)

    json.dump(report, open(f"{out}/scan.json", "w"), indent=1)
    write_moments(out, report)
    if os.path.exists(f"{out}/.heic_tmp.jpg"):
        os.remove(f"{out}/.heic_tmp.jpg")
    print(f"{len(clips)} clips, {len(photos)} photos -> {out}", file=sys.stderr)


def local_time(t):
    """'2025-09-16T12:14:10+0800' (clip) or '2025:09:16 12:17:00' (photo) -> '2025-09-16 12:14:10'.
    Both are the phone's local time, so they sort together without time zones."""
    t = t.strip()
    if len(t) < 19:
        return ""
    return t[:10].replace(":", "-") + " " + t[11:19]


def write_moments(out, report, gap_min=10):
    """Group files into moments: a new moment starts after a gap of more than gap_min minutes."""
    from datetime import datetime
    items = sorted((local_time(v["time"]), k, v) for k, v in report.items() if local_time(v["time"]))
    undated = [k for k, v in report.items() if not local_time(v["time"])]
    moments, last = [], None
    for t, name, v in items:
        dt = datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
        if last is None or (dt - last).total_seconds() > gap_min * 60:
            moments.append([])
        moments[-1].append((dt, name, v))
        last = dt
    lines = ["# Moments", "", f"New moment after a gap of more than {gap_min} minutes. "
             "Place is empty: fill it from the contact sheets.", "",
             "| # | from | to | place | clips | photos | files |", "|---|---|---|---|---|---|---|"]
    for i, m in enumerate(moments, 1):
        clips = [n for _, n, v in m if v["kind"] == "clip"]
        photos = [n for _, n, v in m if v["kind"] == "photo"]
        files = ", ".join(n[4:8] if n.startswith("IMG_") else n for _, n, _ in m)
        lines.append(f"| {i} | {m[0][0]:%H:%M} | {m[-1][0]:%H:%M} |  | {len(clips)} | {len(photos)} | {files} |")
    if undated:
        lines += ["", "No time: " + ", ".join(undated)]
    open(f"{out}/moments.md", "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
