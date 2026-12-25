"""Images drawn with Pillow: labels, knockout mask, photo panels, light leak."""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

from common import FPS, H, W

BIG = "/System/Library/Fonts/HelveticaNeue.ttc"   # face 9 = Condensed Black, 10 = Medium
MONO = "/System/Library/Fonts/SFNSMono.ttf"


def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


def spaced(d, xy, text, f, fill, track, center=False):
    """Letter-spaced text (Pillow has no tracking)."""
    widths = [d.textlength(ch, font=f) for ch in text]
    x, y = xy
    if center:
        x -= (sum(widths) + track * (len(text) - 1)) / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=fill)
        x += w + track


def ease(x):
    """Ease-out cubic, 0..1 -> 0..1."""
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def draw_labels(s, mark, chars=None):
    """RGBA frame with the shot's labels. chars = how many characters of each typed label to show."""
    text = s.get("text", "")
    end = text.lower().startswith("end:")
    mono = font(MONO, 42)
    mono.set_variation_by_name("Medium")  # Light is too thin on a phone
    mid = font(BIG, 92, 10)
    cut = (lambda t: t[:chars]) if chars is not None else (lambda t: t)

    def draw(d, fill):
        # kept clear of the TikTok top bar, side buttons and caption area
        if s.get("time"):
            spaced(d, (72, 230), cut(s["time"]), mono, fill, 4)
        place = s.get("place", "")
        if place:
            # '^Place' moves the label up under the time when the bottom covers the subject
            top = place.startswith("^")
            spaced(d, (72, 300 if top else H - 540), cut(place.lstrip("^").strip().upper()), mono, fill, 6)
        if end:
            title, _, sub = text[4:].partition("/")
            title = title.strip().upper()
            size, track = 92, 22
            while size > 40 and sum(d.textlength(c, font=font(BIG, size, 10)) for c in title) \
                    + track * (len(title) - 1) > W - 160:  # long names shrink to fit
                size, track = size - 4, max(8, track - 1)
            spaced(d, (W / 2, 470 + (92 - size) / 2), title, font(BIG, size, 10), fill, track, True)
            if sub.strip():
                spaced(d, (W / 2, 610), cut(sub.strip()), mono, fill, 4, True)
        if mark:
            spaced(d, (W - 200 - 2 * 42, 230), mark, mono, fill, 4)

    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw(ImageDraw.Draw(txt), (255, 255, 255, 240))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw(ImageDraw.Draw(sh), (0, 0, 0, 120))  # soft shadow so type reads on clouds
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), txt)


def labels_input(work, i, s, mark, typed):
    """ffmpeg input args for the label layer, or None. Typed labels are an image sequence
    (one more character every 2 frames); the last frame is held by overlay eof_action=repeat."""
    text = s.get("text", "")
    if not (s.get("time") or s.get("place") or text.lower().startswith("end:")):
        return None, False
    if not typed:
        p = f"{work}/ov_{i:02d}.png"
        draw_labels(s, mark).save(p)
        return ["-loop", "1", "-t", str(s["dur"] + s["tail"]), "-i", p], False
    longest = max(len(s.get("time", "")), len(s.get("place", "")), len(text))
    n = min(longest + 1, 30)  # one character per frame: done in under half a second
    for k in range(n):
        draw_labels(s, mark, chars=k + 1).save(f"{work}/ov_{i:02d}_{k:03d}.png")
    return ["-framerate", str(FPS), "-i", f"{work}/ov_{i:02d}_%03d.png"], True


def knockout(work, i, words):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    lines = [w.strip() for w in words.split("/")]
    size = 560
    while size > 120 and max(d.textlength(x, font=font(BIG, size, 9)) for x in lines) > W - 80:
        size -= 20  # shrink until the widest line fits
    f = font(BIG, size, 9)
    y = H / 2 - size * len(lines) / 2 - 40
    for ln in lines:
        d.text(((W - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=255)
        y += size
    p = f"{work}/mask_{i:02d}.png"
    m.save(p)
    return p


def load_upright(work, src, tag):
    if src.lower().endswith(".heic"):
        tmp = f"{work}/{tag}_src.jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", src, "--out", tmp], capture_output=True, check=True)
        src = tmp
    return ImageOps.exif_transpose(Image.open(src)).convert("RGB")


def still(work, i, src):
    """Upright 9:16 cover crop at 2x, so the slow push stays sharp."""
    p = f"{work}/ph_{i:02d}.jpg"
    ImageOps.fit(load_upright(work, src, f"ph_{i:02d}"), (2 * W, 2 * H), Image.LANCZOS).save(p, quality=95)
    return p


def frames_split3(work, i, s, length):
    """Three photos stacked as panels; they slide in one after another from alternate sides."""
    gap = 6
    ph = (H - 2 * gap) // 3
    srcs = [s["path"]] + s["fx"]["split3"]
    panels = [ImageOps.fit(load_upright(work, p, f"sp{i:02d}_{j}"), (W, ph), Image.LANCZOS)
              for j, p in enumerate(srcs)]
    d = f"{work}/fr_{i:02d}"
    os.makedirs(d, exist_ok=True)
    for k in range(int(round(length * FPS))):
        t = k / FPS
        fr = Image.new("RGB", (W, H), (12, 12, 12))
        for j, pn in enumerate(panels):
            e = ease((t - j * 0.12) / 0.4)
            x = int((-W if j % 2 == 0 else W) * (1 - e))
            fr.paste(pn, (x, j * (ph + gap)))
        fr.save(f"{d}/{k:03d}.jpg", quality=92)
    return f"{d}/%03d.jpg", f"{d}/{int(length * FPS) - 1:03d}.jpg"


def frames_grid(work, i, s, length):
    """Nine photos pop in as a 3x3 grid, then the camera dives into the center one (the shot's file)."""
    gap, sc = 8, 3  # the zoom phase uses a 3x grid so the center tile stays sharp
    tw, th = (W - 2 * gap) // 3, (H - 2 * gap) // 3
    srcs = s["fx"]["grid"][:4] + [s["path"]] + s["fx"]["grid"][4:]
    imgs = [load_upright(work, p, f"gr{i:02d}_{j}") for j, p in enumerate(srcs)]
    big = Image.new("RGB", (W * sc, H * sc), (12, 12, 12))
    for j, im in enumerate(imgs):
        r, c = divmod(j, 3)
        big.paste(ImageOps.fit(im, (tw * sc, th * sc), Image.LANCZOS),
                  (c * (tw + gap) * sc, r * (th + gap) * sc))
    small = big.resize((W, H), Image.LANCZOS)
    main = ImageOps.fit(imgs[4], (W, H), Image.LANCZOS)
    order = [4, 0, 8, 2, 6, 1, 7, 3, 5]  # center first, then corners, then edges
    d = f"{work}/fr_{i:02d}"
    os.makedirs(d, exist_ok=True)
    zmax = W / tw
    cx, cy = (tw + gap) + tw / 2, (th + gap) + th / 2  # center tile center (1x units)
    for k in range(int(round(length * FPS))):
        t = k / FPS
        if t < 0.6:  # pop in, staggered
            fr = Image.new("RGB", (W, H), (12, 12, 12))
            for rank, j in enumerate(order):
                e = ease((t - rank * 0.045) / 0.25)
                if e <= 0:
                    continue
                r, c = divmod(j, 3)
                tile = small.crop((c * (tw + gap), r * (th + gap), c * (tw + gap) + tw, r * (th + gap) + th))
                w2, h2 = max(1, int(tw * (0.85 + 0.15 * e))), max(1, int(th * (0.85 + 0.15 * e)))
                tile = tile.resize((w2, h2))
                mask = Image.new("L", (w2, h2), int(255 * e))
                fr.paste(tile, (c * (tw + gap) + (tw - w2) // 2, r * (th + gap) + (th - h2) // 2), mask)
        elif t < 1.1:  # dive into the center tile
            z = 1 + (zmax - 1) * ease((t - 0.6) / 0.5)
            cw, ch = W / z, H / z
            x0 = cx - cw / 2
            y0 = cy - ch / 2
            fr = big.crop((int(x0 * sc), int(y0 * sc), int((x0 + cw) * sc), int((y0 + ch) * sc))).resize((W, H))
        else:  # the full photo, slow push
            z = 1 + 0.04 * (t - 1.1) / max(length - 1.1, 0.1)
            cw, ch = W / z, H / z
            fr = main.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H))
        fr.save(f"{d}/{k:03d}.jpg", quality=92)
    return f"{d}/%03d.jpg", f"{d}/{int(length * FPS) - 1:03d}.jpg"


def leak_png(work):
    """Soft warm light blob, crossed over a shot with low opacity."""
    p = f"{work}/leak.png"
    if not os.path.exists(p):
        size = 1400
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for r in range(size // 2, 0, -8):
            a = int(110 * (1 - r / (size / 2)) ** 2)
            d.ellipse((size / 2 - r, size / 2 - r, size / 2 + r, size / 2 + r), fill=(255, 170, 90, a))
        im.filter(ImageFilter.GaussianBlur(40)).save(p)
    return p
