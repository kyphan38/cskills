#!/bin/bash
# Zip every folder that directly contains files into <same path>.zip.
# Example:
#   2026/2026_trip/2026_trip_tokyo/  ->  2026/2026_trip/2026_trip_tokyo.zip
# If a folder has files AND sub-folders, the whole folder goes into one zip
# and its sub-folders are not zipped again.
#
# Safe to run repeatedly:
#   - zip exists and is OK      -> skip
#   - zip exists but is broken  -> delete and recreate (with --run)
#   - zip is missing            -> create (with --run)
#   - not enough disk space     -> stop (nothing half-written is left behind)
#
# Usage:
#   bash zip-events.sh --src <source-dir> --out <zips-dir> [--spare-mb 500] [--run]

set -u

SRC="${SRC:-}"
OUT="${OUT:-}"
SPARE_MB="${SPARE_MB:-500}"
RUN=0

usage() {
  echo "Usage: $0 --src <source-dir> --out <zips-dir> [--spare-mb N] [--run]" >&2
  exit 2
}

while [ $# -gt 0 ]; do
  case "$1" in
    --src)
      [ $# -ge 2 ] || usage
      SRC="$2"
      shift 2
      ;;
    --out)
      [ $# -ge 2 ] || usage
      OUT="$2"
      shift 2
      ;;
    --spare-mb)
      [ $# -ge 2 ] || usage
      SPARE_MB="$2"
      shift 2
      ;;
    --run)
      RUN=1
      shift
      ;;
    -h|--help)
      usage
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      ;;
  esac
done

[ -n "$SRC" ] && [ -n "$OUT" ] || usage
SRC="${SRC%/}"
OUT="${OUT%/}"

if [ ! -d "$SRC" ]; then
  echo "Source directory not found: $SRC" >&2
  exit 1
fi

CANDS=$(mktemp)
LIST=$(mktemp)
trap 'rm -f "$CANDS" "$LIST"' EXIT

# 1. Folders that directly contain at least one real (non-hidden) file
find "$SRC" -mindepth 1 -type d ! -path '*/.*' | LC_ALL=C sort | while IFS= read -r d; do
  if find "$d" -maxdepth 1 -type f ! -name '.*' | grep -q .; then
    echo "${d#$SRC/}"
  fi
done > "$CANDS"

# 2. Drop folders that are already inside a zipped parent
: > "$LIST"
while IFS= read -r rel; do
  skip=0
  while IFS= read -r k; do
    case "$rel/" in "$k"/*) skip=1; break ;; esac
  done < "$LIST"
  [ $skip -eq 0 ] && echo "$rel" >> "$LIST"
done < "$CANDS"

# Is an existing zip OK? Same file count as source folder + every file passes CRC test
zip_ok() {   # $1 = zip path, $2 = source folder
  local want got
  want=$(find "$2" -type f ! -name '.*' | wc -l | tr -d ' ')
  got=$(zipinfo -1 "$1" 2>/dev/null | grep -v '/$' | wc -l | tr -d ' ')
  [ "$want" = "$got" ] && unzip -tq "$1" > /dev/null 2>&1
}

free_mb() { df -m "$OUT" | awk 'NR==2 {print $4}'; }

# Remove half-written zips left by an earlier crash
mkdir -p "$OUT"
find "$OUT" -name '*.partial' -type f -delete

# 3. Zip (or dry-run list)
n=0; made=0; skipped=0; redone=0; failed=0
total=$(wc -l < "$LIST" | tr -d ' ')
while IFS= read -r rel; do
  n=$((n+1))
  zipf="$OUT/$rel.zip"
  tmpf="$OUT/$rel.partial"
  src="$SRC/$rel"
  tag="[$n/$total]"

  if [ -f "$zipf" ]; then
    if zip_ok "$zipf" "$src"; then
      echo "$tag SKIP (already OK)  $rel.zip"
      skipped=$((skipped+1))
      continue
    fi
    echo "$tag BROKEN -> redo     $rel.zip"
    [ $RUN -eq 1 ] && rm -f "$zipf"
    redone=$((redone+1))
  elif [ $RUN -eq 0 ]; then
    echo "$tag TO DO ($(du -sh "$src" | cut -f1))  $rel.zip"
  fi
  [ $RUN -eq 0 ] && continue

  need=$(( $(du -sm "$src" | cut -f1) + SPARE_MB ))
  have=$(free_mb)
  if [ "$have" -lt "$need" ]; then
    echo "$tag STOP: not enough disk space for $rel.zip (need ~${need} MB, free ${have} MB)"
    echo "Free some space, then run the same command again. Finished zips will be skipped."
    failed=$((failed+1))
    break
  fi

  mkdir -p "$(dirname "$zipf")"
  if ( cd "$SRC/$(dirname "$rel")" && zip -0 -r -X -q "$tmpf" "$(basename "$rel")" -x '*.DS_Store' ) \
     && zip_ok "$tmpf" "$src"; then
    mv "$tmpf" "$zipf"
    echo "$tag OK   $(du -h "$zipf" | cut -f1)  $rel.zip"
    made=$((made+1))
  else
    rm -f "$tmpf"
    echo "$tag FAIL $rel.zip"
    failed=$((failed+1))
  fi
done < "$LIST"

echo
if [ $RUN -eq 0 ]; then
  echo "Dry run. Already OK: $skipped  Broken: $redone  Free space: $(free_mb) MB"
  echo "Run with --run to make the missing/broken zips."
else
  echo "Done. New: $made  Skipped (already OK): $skipped  Redone: $redone  Failed: $failed"
  [ $failed -gt 0 ] && exit 1
fi
exit 0
