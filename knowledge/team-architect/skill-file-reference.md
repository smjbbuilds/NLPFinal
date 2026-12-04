# Skill file reference (.claude/skills/<name>/SKILL.md)

Source:
- https://code.claude.com/docs/en/skills (Extend Claude with skills)
- https://code.claude.com/docs/en/sub-agents (section "Preload skills into subagents")
- https://code.claude.com/docs/en/best-practices (section "Put team procedures in skills")
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices (Skill authoring best practices)

Fetched: 2026-12-04

## What a skill is

A directory with a `SKILL.md` (YAML frontmatter + Markdown instructions). Claude sees each
skill's name + description in every session and loads the full body only when invoked (by
Claude, or by the user typing `/skill-name`). Use for procedures and team knowledge that would
otherwise bloat CLAUDE.md. Older `.claude/commands/<name>.md` files still work, but prefer skills
(they support supporting files; command files don't accept `name` or `paths`).

## Locations

| Location | Path |
| :- | :- |
| Enterprise | `.claude/skills/<skill-name>/SKILL.md` in managed settings dir |
| Personal | `~/.claude/skills/<skill-name>/SKILL.md` (not loaded in Cowork/cloud sessions) |
| Project | `.claude/skills/<skill-name>/SKILL.md` (commit it) |
| Nested | `<subdir>/.claude/skills/<skill-name>/SKILL.md` (loads when Claude works in `<subdir>`) |
| Plugin | `<plugin>/skills/<skill-name>/SKILL.md` -> `/plugin-name:skill-name` |

Same name: enterprise > personal > project; a skill beats a same-named `.claude/commands/` file.
Reserved folder names: `synced`, `anthropic-skills`. Skill dirs are watched live; if a new skill
doesn't appear, run `/reload-skills`.

## Frontmatter fields (all optional; hyphenated names except `when_to_use`)

| Field | Meaning |
| :- | :- |
| `name` | Command name in `/` menu; defaults to directory name |
| `description` | Recommended. What it does + when to use it. Defaults to first non-empty body line |
| `when_to_use` | Extra trigger phrases/examples; appended to description |
| `argument-hint` | Autocomplete hint, e.g. `[issue-number]` |
| `arguments` | Named positional args for `$name` substitution |
| `disable-model-invocation` | `true` = only the user can invoke (`/name`); description not in context |
| `user-invocable` | `false` = only Claude can invoke; hidden from `/` menu |
| `allowed-tools` | Tools usable without permission prompts while the skill is active |
| `disallowed-tools` | Tools removed while the skill is active |
| `model` | Model for the turn when run via `/name` (or `inherit`); with `context: fork`, the fork's model |
| `effort` | `low`/`medium`/`high`/`xhigh`/`max` for the rest of the turn (or the fork) |
| `context` | `fork` = run in an isolated subagent; skill body becomes the task |
| `agent` | Subagent type for `context: fork` (`Explore`, `Plan`, `general-purpose`, or a custom agent; default `general-purpose`) |
| `background` | With `context: fork`; `false` = wait for result (default `true`) |
| `hooks` | Hook map keyed by event name |
| `paths` | Globs that activate the skill (same format as path-specific rules) |
| `shell` | `bash` or `powershell` for `` !`cmd` `` injection |
| `metadata`, `license`, `compatibility` | Accepted, not acted on (Agent Skills spec) |

Booleans also accept `yes/no/on/off/1/0`. Unknown fields are silently ignored. Frontmatter is
read only if `---` is line 1; malformed YAML loads the body with **no** fields set.

## Description limits

- In Claude Code, combined `description` + `when_to_use` is **truncated at 1,536 characters**
  in the skill listing: put the key use case first.
- The whole skill listing has a character budget of ~1% of the context window; when it
  overflows, descriptions of least-used skills are dropped.
- Agent Skills spec / API uploads: `name` max 64 chars, lowercase letters, numbers, hyphens,
  no `anthropic`/`claude`; `description` max 1,024 chars, no XML tags. Upload paths accept only
  `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`.

## Supporting files

```text
my-skill/
├── SKILL.md      (required - overview and navigation)
├── reference.md  (loaded when needed)
├── examples.md   (loaded when needed)
└── scripts/helper.py (executed, not loaded)
```
Link them from SKILL.md and say when to read each. Keep SKILL.md **under 500 lines**; keep
references **one level deep** from SKILL.md. Use `${CLAUDE_SKILL_DIR}` to reference bundled
scripts. Other substitutions: `$ARGUMENTS`, `$0`/`$ARGUMENTS[0]`, `${CLAUDE_PROJECT_DIR}`,
`${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}`. `` !`command` `` injects command output before
Claude reads the skill.

## Skills and subagents

| Approach | System prompt | Task |
| :- | :- | :- |
| Skill with `context: fork` | From the `agent` type | SKILL.md content |
| Subagent with `skills:` field | Subagent's body | Claude's delegation message |

- Subagent `skills:` preloads the **full** content at startup (first 32 names); missing skills
  are skipped with a debug-log warning. Subagents can still invoke other skills via the Skill tool.
- **Skills with `disable-model-invocation: true` cannot be preloaded into subagents** (preloading
  draws from the set Claude can invoke). This includes bundled `/verify`.
- `context: fork` needs an actionable task; a guidelines-only skill returns nothing useful.

## Best practices

- Write descriptions in third person with concrete trigger keywords ("Processes ... Use when ...").
- Only write what Claude can't find on its own; keep the body concise - once loaded it stays in
  context across turns (re-attached after compaction: first 5,000 tokens each, 25,000 total).
- Write standing instructions, not one-time steps (the file isn't re-read on later turns).
- Side-effect workflows (deploy, release): `disable-model-invocation: true`.
- Background knowledge not meaningful as a command: `user-invocable: false`.
- Validate: `claude plugin validate .claude/skills`.

## Gotchas

- Malformed YAML: `/name` still works but Claude can't match the description.
- A skill's `allowed-tools` applies even in untrusted `-p` runs - review repo skills.
- Angle brackets in descriptions display as `&lt;`/`&gt;`.
- A skill named `verify` or `simplify` makes Claude run it before each commit.
