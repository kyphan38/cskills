"""Read storyboard.md and check it: files, times, tones, effects."""
import os, re

from common import fail
from grade import LOOKS

# transitions into a shot: (xfade name, seconds). The shot before plays this much longer,
# so cut points stay on the storyboard grid.
TRANS = {"dissolve": ("fade", 0.4), "whip": ("smoothleft", 0.25), "flash": ("fadewhite", 0.2)}
SHOT_FX = {"pan", "type", "leak", "split3", "grid", "ramp", "burst"}


def parse(path):
    meta, shots = {}, []
    header = None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        m = re.match(r"^- (\w+):\s*(.*)$", line)
        if m and header is None:
            meta[m.group(1).lower()] = m.group(2).strip()
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        shots.append(dict(zip(header, cells)))
    if not shots:
        fail("no shot table found")
    return meta, shots


def find(name, sources):
    for s in sources:
        p = os.path.join(s, name)
        if os.path.exists(p):
            return p
    fail(f"file not found in sources: {name}")


def validate(meta, shots):
    sources = [os.path.expanduser(s.strip()) for s in meta.get("sources", "").split(",") if s.strip()]
    if not sources:
        fail("missing '- sources:' line")
    look = meta.get("look", "cool-deep")
    if look not in LOOKS:
        fail(f"unknown look {look}; use one of {', '.join(LOOKS)}")
    for s in shots:
        n = s.get("#", "?")
        if any("?" in v for k, v in s.items() if k != "why"):
            fail(f"shot {n} still has an open '?' cell")
        s["path"] = find(s["file"], sources)
        s["photo"] = not s["file"].lower().endswith((".mov", ".mp4", ".m4v"))
        s["dur"] = float(s["dur"])
        s["start"] = 0.0 if s["photo"] or not s.get("start") or s["start"] == "-" else float(s["start"])
        s["tone"] = s.get("tone") or "day"
        if s["tone"] not in LOOKS[look]:
            fail(f"shot {n}: tone must be day, dusk or night")
        snd = s.get("sound", "")
        s["sound_path"], s["sound_at"] = None, 0.0
        if snd and snd != "-":
            f, _, at = snd.partition("@")
            s["sound_path"], s["sound_at"] = find(f.strip(), sources), float(at or 0)
        s["fx"] = parse_fx(s, sources)
        s["trans"] = next((k for k in s["fx"] if k in TRANS), None)
        if "ramp" in s["fx"] and s["photo"]:
            fail(f"shot {n}: ramp works on clips only")
        if "grid" in s["fx"] and len(s["fx"]["grid"]) != 8:
            fail(f"shot {n}: grid needs 8 more files (9 tiles)")
        if "split3" in s["fx"] and len(s["fx"]["split3"]) != 2:
            fail(f"shot {n}: split3 needs 2 more files (3 panels)")
    return sources, look


def parse_fx(s, sources):
    """'split3: A.jpg, B.jpg + leak' -> {'split3': [pathA, pathB], 'leak': []}"""
    fx = {}
    for part in s.get("fx", "").split("+"):
        part = part.strip()
        if not part:
            continue
        name, _, args = part.partition(":")
        name = name.strip().lower()
        if name not in TRANS and name not in SHOT_FX:
            fail(f"shot {s['#']}: unknown fx '{name}'; use {', '.join(sorted(set(TRANS) | SHOT_FX))}")
        fx[name] = [find(a.strip(), sources) for a in args.split(",") if a.strip()]
    return fx
