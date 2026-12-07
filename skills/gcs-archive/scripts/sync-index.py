#!/usr/bin/env python3
"""Update local _index/ files (folders.txt, zips.csv, files.csv) for a GCS archive bucket.

Preserves all existing rows in zips.csv and files.csv, merges any newly created
local zips (and optional metadata-only entries from --extra-zips-json), and
regenerates folders.txt from the local empty-folder mirror.

Usage:
  python3 sync-index.py --index-dir <dir> --mirror-dir <dir> --zips-dir <dir> --bucket <gs://bucket>
"""
import argparse
import base64
import csv
import hashlib
import json
import os
import sys
import zipfile

ZIPS_HEADER = ["gcs_path", "size_bytes", "md5_base64", "file_count"]
FILES_HEADER = ["gcs_zip", "file_in_zip", "size_bytes"]


def md5_b64(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        while chunk := fh.read(8 << 20):
            h.update(chunk)
    return base64.b64encode(h.digest()).decode("ascii")


def walk_mirror_folders(mirror_dir):
    folders = ["."]
    for dp, dn, _fn in os.walk(mirror_dir):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for d in dn:
            rel = os.path.relpath(os.path.join(dp, d), mirror_dir)
            folders.append("./" + rel.replace(os.sep, "/"))
    return sorted(folders)


def walk_local_zips(zips_dir):
    found = []
    if not os.path.isdir(zips_dir):
        return found
    for dp, dn, fn in os.walk(zips_dir):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            if not f.startswith(".") and f.endswith(".zip"):
                full = os.path.join(dp, f)
                rel = os.path.relpath(full, zips_dir).replace(os.sep, "/")
                found.append((rel, full))
    return sorted(found)


def update_folders(index_dir, mirror_dir, allow_removed):
    folders_path = os.path.join(index_dir, "folders.txt")
    old_folders = []
    if os.path.exists(folders_path):
        with open(folders_path, "r", encoding="utf-8") as fh:
            old_folders = [line.rstrip("\r\n") for line in fh if line.strip()]

    new_folders = walk_mirror_folders(mirror_dir)
    missing_old = sorted(set(old_folders) - set(new_folders))
    if missing_old and not allow_removed:
        print(
            f"ERROR: {len(missing_old)} previously recorded folder(s) missing from mirror_dir "
            f"(pass --allow-removed to override): {missing_old[:5]}",
            file=sys.stderr,
        )
        sys.exit(1)

    with open(folders_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(new_folders) + "\n")
    added = len(set(new_folders) - set(old_folders))
    print(f"folders.txt: old={len(old_folders)}, added={added}, new={len(new_folders)}")


def update_zips_and_files(index_dir, zips_dir, bucket, extra_zips_json):
    zips_path = os.path.join(index_dir, "zips.csv")
    files_path = os.path.join(index_dir, "files.csv")

    zips_map = {}
    old_zips_count = 0
    if os.path.exists(zips_path):
        with open(zips_path, "r", encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
        if rows:
            if rows[0] != ZIPS_HEADER:
                raise ValueError(f"Unexpected zips.csv header: {rows[0]}")
            for row in rows[1:]:
                if row:
                    zips_map[row[0]] = row
            old_zips_count = len(zips_map)

    if extra_zips_json:
        with open(extra_zips_json, "r", encoding="utf-8") as fh:
            extras = json.load(fh)
        for item in extras:
            gcs_path = item["gcs_path"]
            if gcs_path not in zips_map:
                zips_map[gcs_path] = [
                    gcs_path,
                    str(item["size_bytes"]),
                    str(item["md5_base64"]),
                    str(item.get("file_count", "")),
                ]

    files_body = []
    if os.path.exists(files_path):
        with open(files_path, "r", encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
        if rows:
            if rows[0] != FILES_HEADER:
                raise ValueError(f"Unexpected files.csv header: {rows[0]}")
            files_body = [row for row in rows[1:] if row]
    old_files_count = len(files_body)

    new_file_rows = []
    for rel, full in walk_local_zips(zips_dir):
        gcs_uri = f"{bucket}/{rel}"
        size_bytes = str(os.path.getsize(full))
        md5 = md5_b64(full)
        with zipfile.ZipFile(full) as zf:
            members = [i for i in zf.infolist() if not i.is_dir()]
            for i in members:
                new_file_rows.append([gcs_uri, i.filename, str(i.file_size)])
        zips_map[gcs_uri] = [gcs_uri, size_bytes, md5, str(len(members))]

    sorted_zips = [zips_map[k] for k in sorted(zips_map.keys())]
    with open(zips_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(ZIPS_HEADER)
        w.writerows(sorted_zips)
    print(f"zips.csv: old={old_zips_count}, added={len(sorted_zips) - old_zips_count}, new={len(sorted_zips)}")

    seen = set()
    dedup_files = []
    for row in files_body + new_file_rows:
        key = (row[0], row[1])
        if key not in seen:
            seen.add(key)
            dedup_files.append(row)

    with open(files_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(FILES_HEADER)
        w.writerows(dedup_files)
    print(f"files.csv: old={old_files_count}, added={len(dedup_files) - old_files_count}, new={len(dedup_files)}")


def main():
    parser = argparse.ArgumentParser(description="Update local _index files for GCS archive.")
    parser.add_argument("--index-dir", required=True, help="Directory holding folders.txt, zips.csv, files.csv")
    parser.add_argument("--mirror-dir", required=True, help="Local empty-folder mirror directory")
    parser.add_argument("--zips-dir", required=True, help="Local directory containing newly created zips")
    parser.add_argument("--bucket", required=True, help="GCS bucket URI, e.g. gs://my-archive")
    parser.add_argument("--extra-zips-json", help="Optional JSON file of existing GCS zip metadata rows")
    parser.add_argument("--allow-removed", action="store_true", help="Allow missing folders compared to old folders.txt")
    args = parser.parse_args()

    os.makedirs(args.index_dir, exist_ok=True)
    bucket = args.bucket.rstrip("/")
    update_folders(os.path.abspath(args.index_dir), os.path.abspath(args.mirror_dir), args.allow_removed)
    update_zips_and_files(os.path.abspath(args.index_dir), os.path.abspath(args.zips_dir), bucket, args.extra_zips_json)


if __name__ == "__main__":
    main()
