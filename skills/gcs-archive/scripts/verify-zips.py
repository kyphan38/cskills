#!/usr/bin/env python3
"""Check the zips made by zip-events.sh.

For every folder that zip-events.sh should zip, this checks:
  1. the zip exists and opens
  2. every file inside reads back with the right CRC (no broken data)
  3. the zip has exactly the same files as the source folder (no missing, no extra)
  4. each file has the same size as the source
  5. (full mode) each file has the same content as the source (CRC32 of the source file)
It also lists zips in the output folder that no source folder matches.

Usage:
  python3 verify-zips.py --src <source-dir> --out <zips-dir> [--quick]
"""
import argparse
import os
import sys
import time
import zipfile
import zlib


def real_files(d):
    return [f for f in os.listdir(d) if not f.startswith(".") and os.path.isfile(os.path.join(d, f))]


def expected_units(src_root):
    """Same rule as zip-events.sh: folders with files directly inside, minus ones inside another unit."""
    cands = []
    for dp, dn, _fn in os.walk(src_root):
        dn[:] = sorted(x for x in dn if not x.startswith("."))
        if dp != src_root and real_files(dp):
            cands.append(os.path.relpath(dp, src_root))
    units = []
    for rel in sorted(cands):
        if not any((rel + "/").startswith(u + "/") for u in units):
            units.append(rel)
    return units


def source_files(src_root, unit):
    """{name inside zip: full path} for every real file under the unit folder."""
    base = os.path.dirname(os.path.join(src_root, unit))
    out = {}
    for dp, dn, fn in os.walk(os.path.join(src_root, unit)):
        dn[:] = [x for x in dn if not x.startswith(".")]
        for f in fn:
            if f.startswith("."):
                continue
            p = os.path.join(dp, f)
            out[os.path.relpath(p, base)] = p
    return out


def crc32_file(p):
    c = 0
    with open(p, "rb") as fh:
        while chunk := fh.read(8 << 20):
            c = zlib.crc32(chunk, c)
    return c & 0xFFFFFFFF


def check(src_root, out_root, unit, quick):
    zp = os.path.join(out_root, unit + ".zip")
    if not os.path.exists(zp):
        return ["zip is missing"]
    try:
        z = zipfile.ZipFile(zp)
    except Exception as e:
        return [f"cannot open zip ({e})"]
    errs = []
    with z:
        bad = z.testzip()  # reads every file, checks CRC
        if bad:
            errs.append(f"broken data in: {bad}")
        inzip = {i.filename: i for i in z.infolist() if not i.is_dir()}
        src = source_files(src_root, unit)
        missing = sorted(set(src) - set(inzip))
        extra = sorted(set(inzip) - set(src))
        if missing:
            errs.append(f"{len(missing)} file(s) missing from zip, e.g. {missing[:3]}")
        if extra:
            errs.append(f"{len(extra)} extra file(s) in zip, e.g. {extra[:3]}")
        for name in sorted(set(src) & set(inzip)):
            info, p = inzip[name], src[name]
            if info.file_size != os.path.getsize(p):
                errs.append(f"size differs: {name}")
            elif not quick and info.CRC != crc32_file(p):
                errs.append(f"content differs: {name}")
    return errs


def main():
    parser = argparse.ArgumentParser(description="Verify archive zips against source folders.")
    parser.add_argument("--src", required=True, help="Source folder root")
    parser.add_argument("--out", required=True, help="Zips output folder root")
    parser.add_argument("--quick", action="store_true", help="Skip source file CRC32 comparison")
    args = parser.parse_args()

    src_root = os.path.abspath(args.src)
    out_root = os.path.abspath(args.out)
    report = os.path.join(out_root, "_verify-report.txt")

    t0 = time.time()
    units = expected_units(src_root)
    lines, failed = [], 0
    for n, unit in enumerate(units, 1):
        errs = check(src_root, out_root, unit, args.quick)
        status = "OK  " if not errs else "FAIL"
        failed += bool(errs)
        line = f"{n:3d}/{len(units)} {status} {unit}.zip"
        print(line, flush=True)
        lines.append(line)
        for e in errs:
            print("          - " + e)
            lines.append("          - " + e)

    expected = {u + ".zip" for u in units}
    orphans = []
    if os.path.isdir(out_root):
        for dp, dn, fn in os.walk(out_root):
            dn[:] = [x for x in dn if not x.startswith(".")]
            for f in fn:
                if f.endswith(".zip"):
                    rel = os.path.relpath(os.path.join(dp, f), out_root)
                    if rel not in expected:
                        orphans.append(rel)

    summary = [
        "",
        f"Checked: {len(units)} zips   OK: {len(units) - failed}   FAILED: {failed}",
        f"Mode: {'quick (no source content check)' if args.quick else 'full (content compared with source)'}",
        f"Zips with no matching source folder: {len(orphans)}",
    ] + [f"  - {o}" for o in sorted(orphans)] + [f"Time: {int(time.time() - t0)}s"]
    print("\n".join(summary))
    os.makedirs(out_root, exist_ok=True)
    with open(report, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines + summary) + "\n")
    print(f"Report saved: {report}")
    sys.exit(1 if failed or orphans else 0)


if __name__ == "__main__":
    main()
