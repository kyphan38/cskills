# Agent instructions (cskills)

cskills holds the owner's shared skills (`skills/`) and a static site that
lists them (cskills.kyphan38.com). One repo serves both agents:

- Claude Code reads `skills/` via the `~/.claude/skills` symlink.
- Antigravity reads `skills/` via `~/.gemini/config/skills.json` (excluding
  Claude-only entries listed in `AGY_EXCLUDE` in `scripts/install.sh`).

Editing a skill edits this repo directly.

## Skill standard (Claude Code + Antigravity + site)

Every skill in `skills/<name>/` must work in both Claude Code and Antigravity
without per-agent copies:

### Folder layout
- Folder name `<name>`: lowercase kebab-case (e.g. `anki-import`).
- Required: `SKILL.md` (English), `guide.md` (Vietnamese, for the site).
- Optional: `scripts/`, `references/`, `examples/`, `resources/` (or skill-local
  subfolders).
- Change a skill -> update its `guide.md` in the same change.
- Public repo: never include keys, tokens, project IDs or personal data.

### `SKILL.md` frontmatter
- **Valid single-line YAML only** (`key: value`, one per line; no `>-` or `|`
  blocks), because `src/lib/md.ts` parses frontmatter line by line and
  Antigravity uses a strict YAML parser (invalid YAML causes Antigravity to
  silently skip the skill). Always quote values that contain `: ` or start with
  `[` / `{` (use single quotes when the value contains double quotes).
- Required by both agents:
  - `name`: lowercase kebab-case, must match the folder name exactly.
  - `description`: non-empty, plain English; states what the skill does and
    when to trigger it (include natural phrases and `/<name>` if used).
- Optional (used by Claude Code and the site; safely ignored by Antigravity):
  - `argument-hint`: short usage syntax.
  - `allowed-tools`: shell command allowlist for Claude Code.

### `SKILL.md` body and scripts
- **No hardcoded agent paths**: never write `~/.claude/skills/...` or
  `~/.gemini/...` in `SKILL.md` or scripts. Reference skill-local files via
  `<skill-dir>/scripts/...` (or relative `./scripts/...`) and sibling skills
  via `../<other-skill>/...`. In Python/Node scripts, resolve paths from
  `__file__` / `import.meta.url`.
- **Works with or without slash commands**: `Arguments: $ARGUMENTS` at the top
  is fine for Claude Code, as long as the modes and inputs also make sense from
  a normal user prompt in Antigravity (where `$ARGUMENTS` is not expanded).
- **Tool-agnostic instructions**: describe actions ("read the PDF", "search the
  web", "run the script") instead of hard-requiring one agent's tool name.
- **Keep `SKILL.md` focused**: move long references, templates or style rules
  to sibling `.md` files or `references/` and state when to read them.
- **Agent-only skills**: if a skill genuinely targets only one agent (like
  `agy`, which calls Antigravity from Claude), add its folder name to
  `AGY_EXCLUDE` in `scripts/install.sh` and re-run `sh scripts/install.sh`.

### guide.md format

```
---
summary: one short line
family: anki
order: 1
---

## Any heading
Prose, lists, tables.
- `/skill args` - a list item that starts with a command becomes a command row
1. numbered lists become steps

### Example title
(fenced block with lang `input`, then one with lang `output`)
```

Skills in the same `family` are shown as one flow, in `order`.

## Site

Next.js static export, no server. `src/lib/skills.ts` reads `skills/` at
build time. Follow `../DESIGN.md` (gray only, motion rules).

## Git

Format: `<type>(<scope>): <summary>` (Conventional Commits, imperative,
lowercase, no trailing period, <= 72 chars). Commit only. Do not push
unless explicitly asked. Never add `Co-Authored-By:`.

## Writing

No em dash anywhere. Code, comments and UI words in plain English;
`guide.md` and `PLAN-*.md` may be Vietnamese.

# This is NOT the Next.js you know

This version has breaking changes. Read the relevant guide in
`node_modules/next/dist/docs/` before writing code.
