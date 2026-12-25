"""Compare every look on a few real frames, so the user picks color by eye.

Usage: python3 looks.py <out.jpg> <tone> <file[@seconds]> [<file[@seconds]> ...]
  tone: day, dusk or night (which variant of each look to show)
Columns: original, then one per look. Rows: the given files.
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
from grade import LOOKS  # noqa: E402

TW, TH = 360, 640


def frame(src, at, tmp):
    if src.lower().endswith((".mov", ".mp4", ".m4v")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", src, "-frames:v", "1", tmp], check=True)
        im = Image.open(tmp)
    else:
        if src.lower().endswith(".heic"):
            subprocess.run(["sips", "-s", "format", "jpeg", src, "--out", tmp], capture_output=True, check=True)
            src = tmp
        im = ImageOps.exif_transpose(Image.open(src))
    p = tmp + ".png"
    ImageOps.fit(im.convert("RGB"), (TW, TH)).save(p)
    return p


def main():
    out, tone, items = sys.argv[1], sys.argv[2], sys.argv[3:]
    tmp = out + ".tmp.jpg"
    names = ["original"] + list(LOOKS)
    sheet = Image.new("RGB", (len(names) * TW, len(items) * TH + 40), "black")
    d = ImageDraw.Draw(sheet)
    lab = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22)
    for c, n in enumerate(names):
        d.text((c * TW + 10, 8), n, fill="white", font=lab)
    for r, item in enumerate(items):
        src, _, at = item.partition("@")
        base = frame(os.path.expanduser(src), float(at or 1), tmp)
        for c, n in enumerate(names):
            p = base if n == "original" else f"{tmp}.{n}.png"
            if n != "original":
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base, "-vf", LOOKS[n][tone], p], check=True)
            sheet.paste(Image.open(p), (c * TW, 40 + r * TH))
    sheet.save(out, quality=85)
    for f in os.listdir(os.path.dirname(os.path.abspath(out))):
        if f.startswith(os.path.basename(tmp)):
            os.remove(os.path.join(os.path.dirname(os.path.abspath(out)), f))
    print("saved", out, file=sys.stderr)


if __name__ == "__main__":
    main()
