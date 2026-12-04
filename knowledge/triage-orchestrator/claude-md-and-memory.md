# CLAUDE.md and memory

Source:
- https://code.claude.com/docs/en/memory (How Claude remembers your project)
- https://code.claude.com/docs/en/best-practices (sections "Keep CLAUDE.md short", "Scope rules", "Put team procedures in skills")

Fetched: 2026-12-04

## CLAUDE.md vs auto memory

| | CLAUDE.md | Auto memory |
| :- | :- | :- |
| Written by | You | Claude |
| Contains | Instructions and rules | Learnings and patterns |
| Loaded | Every session | Sessions with auto memory on; first 200 lines or 25KB of `MEMORY.md` |

Both are **context, not enforced configuration**. To block an action regardless of what
Claude decides, use a PreToolUse hook (or a permission deny rule).

## Locations (load order, broadest first)

| Scope | Location |
| :- | :- |
| Managed policy | Linux/WSL `/etc/claude-code/CLAUDE.md`; macOS `/Library/Application Support/ClaudeCode/CLAUDE.md` |
| User | `~/.claude/CLAUDE.md` |
| Project | `./CLAUDE.md` or `./.claude/CLAUDE.md` (shared via git) |
| Local | `./CLAUDE.local.md` (personal; add to `.gitignore`) |

- Files in the working directory and every directory **above** it load at launch and are
  concatenated (root first, so closer files are read last; `CLAUDE.local.md` after `CLAUDE.md`).
- `CLAUDE.md` files in **subdirectories** load on demand, when Claude reads/edits a file there.
- Block-level HTML comments `<!-- ... -->` are stripped before injection (free maintainer notes).
- Verify what loaded with `/context all` (Memory files list); edit with `/memory`.
- Project-root CLAUDE.md is re-read from disk after `/compact`; conversation-only instructions are not.

## Imports with `@path`

- `@path/to/file` anywhere in CLAUDE.md expands that file into context.
- Relative paths resolve relative to the **importing file**, not the working directory.
- Recursive imports allowed, max depth **four hops**.
- Paths with spaces: backslash-escape each space. Quoted paths are not imported.
- Imports inside code spans/fenced blocks are skipped: write `` `@README` `` to mention a file
  without importing it.
- Imports resolving outside the working directory are "external": first use shows an approval
  dialog; if declined they stay disabled.
- Imports organize but **do not reduce** context cost.

## `.claude/rules/`

- One topic per `.md` file, discovered recursively. Without frontmatter they load at launch.
- With `paths:` frontmatter (glob list) they load only when Claude touches matching files.
  `paths` is the only frontmatter field rules read.

## What to put in CLAUDE.md

From the docs: facts Claude should hold in every session - build/test/lint commands,
conventions, "always do X" rules, misleading places in the code, decisions not in the repo,
anything corrected twice. Test before adding: "Could it find this by reading the code? Would it
actually go and look?" If both yes, leave it out.

Put elsewhere:
- multi-step procedures -> a **skill** (`.claude/skills/<name>/SKILL.md`), loaded on demand;
- rules for one part of the codebase -> **path-scoped rule**;
- must-never/must-always rules -> **hook** or permission rule;
- personal prefs -> `CLAUDE.local.md`.

## Writing guidance

- Target **under 200 lines** per CLAUDE.md; startup warning when over the recommended length.
  Files over 4 MiB are skipped. On-demand files over a per-file limit (40,000 chars at 200K
  context; 150,000 chars at 1M on current models) are truncated.
- Be concrete and verifiable ("Run `npm test` before committing", not "Test your changes").
- Group under headers; remove contradictions (Claude may pick one arbitrarily).
- Adding IMPORTANT/ALL CAPS is outdated advice: shorten the file or use a hook instead.
- `/init` generates a starter; `/doctor prompt-audit` finds stale/conflicting instructions.

## Subagents and CLAUDE.md

Custom subagents load the full CLAUDE.md hierarchy unless `omitClaudeMd: true`; built-in
Explore and Plan skip it. Subagents do not get the main conversation's auto memory; give one
its own with the `memory` frontmatter field (`user` / `project` / `local`).

## Gotchas

- CLAUDE.md is delivered as a user message after the system prompt; compliance is not guaranteed.
- A new subdirectory CLAUDE.md does not show in Memory files until it loads on demand.
- For this project, keep CLAUDE.md to commands, constraints (static, no servers) and pointers
  (`@docs/...`); let skills and `knowledge/<agent>/` carry the detail.
