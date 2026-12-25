"""Color: the shared looks and the per-shot correction placed before them."""
import subprocess

from common import fail

CURVE_DAY = "curves=all='0/0.04 0.5/0.49 1/0.96'"
LOOKS = {
    # clean city: cool shadows, calm color, lifted blacks
    "cool-deep": {
        "day": "eq=saturation=0.66:contrast=1.06,colorbalance=rs=-0.05:gs=-0.01:bs=0.06:rh=0.03:bh=-0.03,"
               + CURVE_DAY,
        "dusk": "eq=saturation=0.80:contrast=1.05,colorbalance=rs=-0.03:bs=0.05:rh=0.05:bh=-0.04,"
                "curves=all='0/0.04 0.5/0.50 1/0.97'",
        "night": "eq=saturation=0.75:contrast=1.08,colorbalance=rs=-0.04:bs=0.05:rh=0.02,"
                 "curves=all='0/0.03 0.5/0.46 1/0.97'",
    },
    # warm, soft, a bit faded: tropical streets, old towns
    "humid-film": {t: "eq=saturation=0.72:contrast=1.03,colorbalance=rs=0.03:bs=-0.03:rm=0.04:bm=-0.05,"
                      "curves=all='0/0.07 0.5/0.50 1/0.92'" for t in ("day", "dusk", "night")},
    # black and white with punch: running, rain, night
    "mono-noir": {t: "hue=s=0,eq=contrast=1.18,curves=all='0/0.03 0.5/0.46 1/0.96'"
                  for t in ("day", "dusk", "night")},
    # gardens on gray days: greens pulled to calm moss, soft highlights so white skies do not glare
    "moss": {
        "day": "eq=saturation=0.74:contrast=1.04,colorbalance=rs=-0.02:gs=0.01:bs=0.03:rm=0.02:gm=-0.02:bm=-0.01"
               ":rh=0.04:gh=0.02:bh=-0.03,curves=all='0/0.05 0.5/0.50 0.85/0.80 1/0.90'",
        "dusk": "eq=saturation=0.78:contrast=1.04,colorbalance=bs=0.04:rh=0.05:bh=-0.03,"
                "curves=all='0/0.05 0.5/0.49 1/0.92'",
        "night": "eq=saturation=0.75:contrast=1.06,colorbalance=bs=0.05:rh=0.02,"
                 "curves=all='0/0.04 0.5/0.45 1/0.95'",
    },
    # evening with lights: blue-hour shadows, neon kept rich instead of muted
    "neon-dusk": {
        "day": "eq=saturation=0.70:contrast=1.06,colorbalance=rs=-0.05:bs=0.07:rh=0.03:bh=-0.02,"
               "curves=all='0/0.04 0.5/0.49 1/0.96'",
        "dusk": "eq=saturation=0.85:contrast=1.07,colorbalance=rs=-0.06:bs=0.08:rh=0.05:bh=-0.03,"
                "curves=all='0/0.04 0.5/0.48 1/0.97'",
        "night": "eq=saturation=1.0:contrast=1.10,colorbalance=rs=-0.04:bs=0.07:rh=0.03,"
                 "curves=all='0/0.03 0.5/0.45 1/0.98'",
    },
}
GRAIN = {"cool-deep": 5, "humid-film": 7, "mono-noir": 9, "moss": 6, "neon-dusk": 4}

# per-shot match: pull each shot halfway toward a target brightness for its tone,
# so one look sits evenly on shots that were shot brighter or darker
TARGET = {"day": 0.47, "dusk": 0.40, "night": 0.24}
ADJUST = {
    "brighter": "eq=brightness=0.05", "darker": "eq=brightness=-0.05",
    "warmer": "colorbalance=rm=0.04:bm=-0.04", "cooler": "colorbalance=rm=-0.04:bm=0.04",
    "more-color": "eq=saturation=1.15", "less-color": "eq=saturation=0.85",
}


def sample_rgb(path, at=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{at:.2f}"] if at is not None else []) + \
          ["-i", path, "-frames:v", "1", "-vf", "scale=96:170,format=rgb24", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw:
        return None
    px = [raw[i:i + 3] for i in range(0, len(raw), 3)]
    return [[p[c] / 255 for p in px] for c in range(3)]


def auto_correct(s, rgb):
    """Per-shot correction, like a colorist's first pass, before the shared look:
    1. white balance: pull a color cast halfway to neutral (day and dusk only; night lights
       are meant to be colored),
    2. levels: stretch a flat shot so its darkest 1% and brightest 1% reach near black/white,
    3. exposure: pull the shot halfway toward the target brightness for its tone."""
    parts = []
    r, g, b = (sum(c) / len(c) for c in rgb)
    if s["tone"] != "night":
        gray = (r + g + b) / 3
        gains = [max(0.92, min(1.08, 1 + (gray / max(v, 1e-3) - 1) * 0.5)) for v in (r, g, b)]
        if max(abs(x - 1) for x in gains) > 0.01:
            parts.append("colorchannelmixer=rr={:.3f}:gg={:.3f}:bb={:.3f}".format(*gains))
    luma = sorted(0.299 * a + 0.587 * c + 0.114 * d for a, c, d in zip(*rgb))
    lo, hi = luma[len(luma) // 100], luma[-len(luma) // 100 - 1]
    lo_in, hi_in = max(0.0, lo * 0.5), min(1.0, 1 - (1 - hi) * 0.5)  # half-way stretch
    if lo_in > 0.02 or hi_in < 0.97:
        parts.append(f"colorlevels=rimin={lo_in:.3f}:gimin={lo_in:.3f}:bimin={lo_in:.3f}"
                     f":rimax={hi_in:.3f}:gimax={hi_in:.3f}:bimax={hi_in:.3f}")
    mean = sum(luma) / len(luma)
    e = max(-0.06, min(0.06, (TARGET[s["tone"]] - mean) * 0.5))
    if abs(e) > 0.01:
        parts.append(f"eq=brightness={e:.3f}")
    return parts


# manual sliders, Lightroom style, values roughly -100..100 (exp: -1..1)
SLIDERS = {
    "exp": lambda v: f"eq=brightness={v * 0.12:.3f}",
    "contrast": lambda v: f"eq=contrast={1 + v / 200:.3f}",
    "hi": lambda v: f"curves=all='0/0 0.75/{0.75 + v / 500:.3f} 1/{1 + min(v, 0) / 400:.3f}'",
    "sh": lambda v: f"curves=all='0/{max(v, 0) / 600:.3f} 0.25/{0.25 + v / 500:.3f} 1/1'",
    "temp": lambda v: f"colorbalance=rm={v / 600:.3f}:bm={-v / 600:.3f}:rs={v / 900:.3f}:bs={-v / 900:.3f}",
    "tint": lambda v: f"colorbalance=gm={-v / 600:.3f}",
    "sat": lambda v: f"eq=saturation={1 + v / 100:.3f}",
}


def shot_fix(s, sample):
    """Filters placed before the shared look: auto correction, then the shot's own adjust."""
    parts = []
    adjust = s.get("adjust", "").replace(",", " ").split()
    if "raw" not in adjust:  # 'raw' turns the auto pass off for this shot
        rgb = sample_rgb(sample, None if s["photo"] else s["start"] + s["dur"] / 2)
        if rgb:
            parts += auto_correct(s, rgb)
    for word in adjust:
        if word == "raw":
            continue
        if "=" in word:
            k, _, v = word.partition("=")
            if k not in SLIDERS:
                fail(f"shot {s['#']}: unknown slider '{k}'; use {', '.join(SLIDERS)}")
            parts.append(SLIDERS[k](float(v)))
        elif word in ADJUST:
            parts.append(ADJUST[word])
        else:
            fail(f"shot {s['#']}: unknown adjust '{word}'; use {', '.join(ADJUST)} or k=v sliders")
    return ",".join(parts)
