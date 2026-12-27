---
name: gcs-archive
description: 'Archive local photo and video folders into a Google Cloud Storage ARCHIVE bucket. Inspects capture dates and existing GCS structure, proposes standard kebab-case folder names (adding YYYY-MM suffixes on collisions instead of overwriting ARCHIVE zips), waits for user approval, then reorganizes folders, creates store-only zips, verifies CRC32 integrity, uploads with no-clobber, syncs the empty local mirror, and updates _index/ in STANDARD class. Use when the user wants to organize, rename, zip, verify, or push photo/video folders to GCS, or runs /gcs-archive.'
argument-hint: "[review | run | sync] [source-folder]"
allowed-tools: Bash(gcloud storage *), Bash(bash *), Bash(python3 *), Bash(find *), Bash(mdls *), Bash(du *), Bash(df *), Bash(ls *), Bash(mkdir *), Bash(mv *), Bash(rm *), Bash(zip *), Bash(unzip *), Bash(zipinfo *)
---

# gcs-archive

Arguments: `$ARGUMENTS`

Archive unsorted photo and video folders into a Google Cloud Storage (GCS) `ARCHIVE` bucket without ever overwriting existing `ARCHIVE` objects. Talk to the user in Vietnamese when summarizing and asking for confirmation.

**Review first.** Never move, zip, or upload files until the user confirms the proposed folder mapping.

## Config

Read `~/.config/gcs-archive/config.json`:

```json
{
  "bucket": "gs://my-archive",
  "mirror_dir": "~/Documents/gcs-mirror",
  "default_source_dir": "~/Downloads/gallery",
  "zips_dir": "~/Downloads/gallery-zips",
  "index_prefix": "_index"
}
```

If `~/.config/gcs-archive/config.json` does not exist:
1. Check the current workspace for an empty-folder mirror (looks like `<year>/<year>_<category>/...`) and run `gcloud storage ls` to discover available buckets.
2. Ask the user to confirm `bucket`, `mirror_dir`, `default_source_dir`, and `zips_dir`.
3. Write `~/.config/gcs-archive/config.json` so future runs need no setup.

## Naming Standard

- Path layout: `<year>/<year>_<category>/<year>_<category>_<name>[/<year>_<category>_<name>_<subname>].zip`
- Underscore `_` separates hierarchy levels; every child folder repeats its full parent prefix (for example: `2026/2026_trip/2026_trip_tokyo` or `2026/2026_friend/2026_friend_dinner/2026_friend_dinner_ramen`).
- Hyphen `-` separates words within a segment, always lowercase ASCII kebab-case with no Vietnamese diacritics.
- For multi-day trips split by day, zero-pad day numbers (`d01`..`d10`) so alphabetical order matches chronological order (for example: `2026_trip_mien-bac_d01-sg-hn`).
- Reuse categories already present in `mirror_dir` and the bucket (such as `trip`, `family`, `friend/dinner`, `friend/event`, `work/<org>`, `self`, `pet`, `misc`).
- **Collision rule (ARCHIVE-safe):** never overwrite an existing `.zip` in GCS (`ARCHIVE` storage has a 365-day minimum retention charge). When adding a new batch to an ongoing folder that already exists on GCS (such as `<year>_self_misc` or `<year>_work_<org>_misc`), append `_YYYY-MM` using the batch month (for example `2026_self_misc_2026-12`).

## Modes

- `review` (default when no mode is specified, or when a source folder is given): run Phase 1 only.
- `run`: execute Phase 2 after the mapping is confirmed.
- `sync`: skip folder reorganization/zip/upload and run only steps 6 and 7 of Phase 2 to reconcile `mirror_dir` and `_index/` with GCS.

## Phase 1: Review (Read-Only)

1. Determine `source_dir` (from argument or `default_source_dir`).
2. Scan every folder in `source_dir` (or flat files directly in `source_dir` if not yet grouped into subfolders): count non-hidden files, check folder size (`du -sh`), and inspect capture dates (`mdls -name kMDItemContentCreationDate` on macOS, **converted from UTC to local timezone** such as `+07:00` before extracting `YYYY-MM-DD`, falling back to file `mtime`) to determine the target `<year>` and daily ranges. Note any Apple Photos sidecars (`.AAE`, `.DAT`), mixed camera/AirDrop filename sequences, Live Photo pairs (`.HEIC`/`.JPG` + `.MOV`), or malformed filenames. If the user provides a trip itinerary, map days accordingly (optionally spot-checking GPS via `mdls` `kMDItemLatitude`/`kMDItemLongitude`).
3. Inspect existing objects in `<bucket>/` (`gcloud storage ls -r <bucket>/`) and folders in `<mirror_dir>`. Note any objects already on GCS that are missing from `<mirror_dir>` or `_index/zips.csv`.
4. Present a concise review table in Vietnamese with columns: `#`, `Folder`, `Files / Size`, `Dates`, `Proposed GCS Path`, `Notes / Questions`.
5. List any open questions (ambiguous category, naming choice, suffix choice, whether to delete `.AAE`/`.DAT` sidecars, whether to chronologically rename mixed AirDrop files, and whether to pause after local organization for manual photo filtering before running Phase 2) and **stop to wait for the user's confirmation**.

## Phase 2: Run (After Approval)

Scripts live in `<skill-dir>/scripts/`. Pass explicit paths; never hardcode user directories in scripts.

1. **Pre-flight checks:**
   - Verify free disk space on the parent of `zips_dir` (`df -m`) is at least source size + 500 MB.
   - Verify none of the target `.zip` paths exist on `<bucket>/`. If any target already exists, stop and ask the user for a different suffix.
   - Verify `zips_dir` has no leftover `.zip` files from an earlier batch (otherwise `verify-zips.py` fails on orphan zips). If leftover zips exist, use a batch-specific `--out` directory (for example `~/Downloads/<batch>-zips`) or ask the user before clearing them.
2. **Reorganize & prepare `source_dir`:**
   - Move each source folder (or split flat-folder files by local capture date after pre-validating no collisions) into `<source_dir>/<target_rel>`.
   - If approved, delete Apple Photos sidecar files (`.AAE`, `.DAT`, case-insensitive) and verify `0` remain.
   - If approved, chronologically rename mixed camera/AirDrop files (`IMG_0001.<ext>`…): group files by `(folder, original_stem)` so Live Photo pairs (`.HEIC`/`.JPG` + `.MOV`) share the same `IMG_NNNN` number; sort by `(folder, min_local_capture_dt, original_stem)`; use a **two-phase rename** (`orig -> .__tmp_rename_<seq>_<orig> -> IMG_NNNN.<ext>`) to avoid collisions while preserving `mtime`/EXIF; verify `0` leftover temp files, unchanged counts, and monotonic capture timestamps in alphabetical order.
   - If the user wants to filter photos manually before archiving, stop here and continue from step 3 when they confirm ready.
   - Verify total non-hidden file count matches Phase 1 (re-count right before moving/zipping in case the user added or filtered files).
3. **Create store-only zips:**
   - Dry-run: `bash <skill-dir>/scripts/zip-events.sh --src "<source_dir>" --out "<zips_dir>"` and confirm the listed zips match the approved targets.
   - Execute: `bash <skill-dir>/scripts/zip-events.sh --src "<source_dir>" --out "<zips_dir>" --run` (`zip -0 -r -X`, skipping `.DS_Store`).
4. **Verify CRC32 integrity (full mode):**
   - Run `python3 <skill-dir>/scripts/verify-zips.py --src "<source_dir>" --out "<zips_dir>"`.
   - Require exit code `0`, `FAILED: 0`, and `Zips with no matching source folder: 0`. Stop on any error.
5. **Upload to GCS (`ARCHIVE`, no-clobber):**
   - Upload each zip individually to its exact destination:
     `gcloud storage cp -n "<zips_dir>/<rel>.zip" "<bucket>/<rel>.zip"`
   - Do not use `cp -r` (prevents accidental nested folders or uploading `_verify-report.txt`).
   - Verify all uploaded objects with `gcloud storage ls -L` against local file size, base64 MD5, and `Storage Class: ARCHIVE` (quote GCS glob wildcards in `zsh`, for example `'gs://bucket/path/*.zip'`).
6. **Sync local empty-folder mirror (`mirror_dir`):**
   - Create empty directories (`mkdir -p`) in `<mirror_dir>` for every newly uploaded folder plus any existing GCS folder missing locally. Never copy media files into `<mirror_dir>`.
7. **Update `<bucket>/_index/` in `STANDARD` class:**
   - Download existing `<bucket>/<index_prefix>/folders.txt`, `zips.csv`, and `files.csv` into a temporary directory (create empty defaults if `_index/` does not exist yet).
   - If older GCS zips exist in `<bucket>/` that are missing from `zips.csv`, inspect their metadata with `gcloud storage ls -L` (never download `ARCHIVE` zips) and write an `--extra-zips-json` file.
   - Run:
     `python3 <skill-dir>/scripts/sync-index.py --index-dir "<tmp_index>" --mirror-dir "<mirror_dir>" --zips-dir "<zips_dir>" --bucket "<bucket>" [--extra-zips-json "<extra.json>"]`
   - Upload back with explicit `STANDARD` class:
     `gcloud storage cp --storage-class=STANDARD "<tmp_index>/folders.txt" "<tmp_index>/zips.csv" "<tmp_index>/files.csv" "<bucket>/<index_prefix>/"`
   - Verify via `gcloud storage ls -L` that all three `_index/` files have `Storage Class: STANDARD`, then delete the temporary directory.
8. **Report:**
   - Summarize in Vietnamese: uploaded zips (with sizes and MD5), `mirror_dir` updates, `_index/` counts, and remind the user that `<source_dir>` and `<zips_dir>` were kept intact for manual deletion.

## Safety Rules

- Never overwrite existing `ARCHIVE` zips in GCS; always pass `-n` on `gcloud storage cp` for zip uploads.
- Never download `ARCHIVE` zips just to inspect metadata or count files; use `gcloud storage ls -L` instead.
- Always pass `--storage-class=STANDARD` when uploading `_index/*` files so they do not inherit the bucket's `ARCHIVE` default.
- Never upload `_verify-report.txt` or use recursive `cp -r` for zip uploads.
- Never delete local `<source_dir>` or `<zips_dir>` automatically.
- Always convert `mdls` `kMDItemContentCreationDate` from UTC to local timezone before bucketing by date; when renaming files, always use two-phase rename and keep Live Photo pairs (`.HEIC`/`.JPG` + `.MOV`) on the same basename.
