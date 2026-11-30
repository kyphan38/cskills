#!/bin/sh
# Connects this repo's skills/ folder to both Claude Code (~/.claude/skills
# symlink) and Antigravity (~/.gemini/config/skills.json), so both agents
# read and edit the same skills in git.
set -e

# Skill folders in skills/ that should not be loaded by Antigravity.
AGY_EXCLUDE="agy,synced"

repo="$(cd "$(dirname "$0")/.." && pwd)"
skills_dir="$repo/skills"

# 1. Claude Code: symlink ~/.claude/skills -> skills/
claude_target="$HOME/.claude/skills"
mkdir -p "$HOME/.claude"

if [ -L "$claude_target" ]; then
  rm "$claude_target"
elif [ -e "$claude_target" ]; then
  backup="$claude_target.bak-$(date +%Y%m%d-%H%M%S)"
  mv "$claude_target" "$backup"
  echo "old skills kept in $backup"
fi

ln -s "$skills_dir" "$claude_target"
echo "linked $claude_target -> $skills_dir"

# 2. Antigravity: register skills/ in ~/.gemini/config/skills.json
agy_config="$HOME/.gemini/config/skills.json"

if ! command -v node >/dev/null 2>&1; then
  echo "warning: node not found; add $skills_dir to $agy_config manually" >&2
  exit 0
fi

node -e '
const fs = require("node:fs");
const path = require("node:path");

const [configPath, absSkills, home, excludeCsv] = process.argv.slice(1);
const exclude = excludeCsv.split(",").map((s) => s.trim()).filter(Boolean);
const expand = (p) => {
  const resolved =
    p === "~"
      ? home
      : p.startsWith("~/")
        ? path.join(home, p.slice(2))
        : path.resolve(p);
  try {
    return fs.realpathSync(resolved);
  } catch {
    return resolved;
  }
};

let data = {};
if (fs.existsSync(configPath)) {
  const raw = fs.readFileSync(configPath, "utf8").trim();
  if (raw) {
    try {
      data = JSON.parse(raw);
    } catch (err) {
      console.error(`invalid JSON in ${configPath}: ${err.message}`);
      process.exit(1);
    }
  }
}
if (!data || typeof data !== "object" || Array.isArray(data)) {
  throw new Error(`${configPath} must contain a JSON object`);
}
if (data.entries !== undefined && !Array.isArray(data.entries)) {
  throw new Error(`${configPath} "entries" must be an array`);
}
if (!data.entries) data.entries = [];

// Antigravity does not expand "~/" in skills.json, so store the absolute path.
const target = expand(absSkills);
const storedPath = path.resolve(absSkills);
const idx = data.entries.findIndex(
  (e) => e && typeof e.path === "string" && expand(e.path) === target
);
const base = idx >= 0 ? { ...data.entries[idx] } : {};
base.path = storedPath;
if (exclude.length > 0) base.exclude = exclude;
else delete base.exclude;

if (idx >= 0) data.entries[idx] = base;
else data.entries.push(base);

const dir = path.dirname(configPath);
fs.mkdirSync(dir, { recursive: true });
const tmpPath = path.join(dir, `.skills.json.tmp-${process.pid}`);
try {
  fs.writeFileSync(tmpPath, JSON.stringify(data, null, 2) + "\n");
  fs.renameSync(tmpPath, configPath);
} catch (err) {
  try {
    fs.unlinkSync(tmpPath);
  } catch {}
  throw err;
}
console.log(
  `configured ${configPath} -> ${storedPath}` +
    (exclude.length ? ` (exclude: ${exclude.join(", ")})` : "")
);
' -- "$agy_config" "$skills_dir" "$HOME" "$AGY_EXCLUDE"
