---
name: agent-authoring
description: Write and maintain valid Claude Code project subagents (.claude/agents/*.md) and skills (.claude/skills/<name>/SKILL.md), wire skills and knowledge folders to agents, and keep docs/agent-brains.md, docs/expert-roster.md and CLAUDE.md in sync. Use when adding, changing or retiring a team member or skill.
---

# Authoring agents and skills

Full field reference: `knowledge/team-architect/subagent-file-reference.md` and `skill-file-reference.md`. Official docs: https://code.claude.com/docs/en/sub-agents and https://code.claude.com/docs/en/skills

## Subagent file: `.claude/agents/<name>.md`
- The `---` frontmatter must be on line 1.
- Required fields:
  - `name`: lowercase-hyphenated, no `:`.
  - `description`: says when to delegate.
- Use these fields too:
  - `tools`: the least needed.
  - `model`: `opus` for planning and judgment, `sonnet` for engineering, `haiku` for narrow, well-specified work.
  - `skills`: this preloads the full skill content. Skills with `disable-model-invocation: true` can't be preloaded.
  - `color`.
- The body is the system prompt. It must open with "Before answering, read `knowledge/<name>/`" and give the agent its persona from `docs/agent-brains.md`.

## Skill file: `.claude/skills/<name>/SKILL.md`
- Fields: `name` (matches the folder) and `description` (key use case first; description plus `when_to_use` is truncated at 1,536 characters).
- Keep the body under 500 lines. Put long references in sibling files.

## Adding a team member, end to end
1. Add the role to `docs/expert-roster.md`, with the skills matrix updated.
2. Write `.claude/agents/<name>.md`.
3. Create or reuse skills.
4. Create `knowledge/<name>/README.md` and source-linked notes.
5. Add a row to `docs/agent-brains.md`.
6. Update the team table in `CLAUDE.md`.
7. Validate: run `python scripts/check_team.py` to check frontmatter, that every skill exists and that every knowledge folder exists.
