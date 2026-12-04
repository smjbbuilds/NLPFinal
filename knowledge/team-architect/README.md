# team-architect knowledge index

Reference notes for the `team-architect` agent: the meta agent that writes and maintains this
team's Claude Code subagent files (`.claude/agents/*.md`), skills
(`.claude/skills/<name>/SKILL.md`), and knowledge folders (`knowledge/<agent>/`).

Fetched: 2026-12-04. Every note lists the exact URLs it was written from under "Source:".
Notes marked **PROJECT-SPECIFIC** are team conventions, not Anthropic documentation.

## Read these before answering

1. [subagent-file-reference.md](subagent-file-reference.md) - every frontmatter field and its
   allowed values, file locations and priority, files Claude Code skips, model resolution
   order, tool filtering, verbatim example.
2. [skill-file-reference.md](skill-file-reference.md) - SKILL.md locations, frontmatter fields,
   1,536-character description cap, supporting files, invocation control, preloading limits.
3. [choosing-models.md](choosing-models.md) - Opus vs Sonnet vs Haiku (and Fable) from
   Anthropic's model docs, and the `model` values Claude Code accepts.
4. [knowledge-folder-conventions.md](knowledge-folder-conventions.md) - PROJECT-SPECIFIC rules
   for `knowledge/<agent>/` and the end-to-end checklist for adding a new agent.

Also useful (owned by triage-orchestrator):
- [../triage-orchestrator/claude-md-and-memory.md](../triage-orchestrator/claude-md-and-memory.md)
- [../triage-orchestrator/delegation-with-subagents.md](../triage-orchestrator/delegation-with-subagents.md)

## Current team roster

`triage-orchestrator`, `team-architect`, `nltk-expert`, `spacy-expert`, `data-curator`,
`build-pipeline-engineer`, `pyodide-engineer`, `frontend-engineer`, `netlify-engineer`,
`qa-engineer`.

## Checklist when editing any agent file

- Frontmatter starts on line 1 with `---`; `name` and `description` present; YAML parses.
- Field names exact (camelCase in agent files, hyphenated in SKILL.md, plus `when_to_use`).
- `description` short and specific enough to route to exactly one agent.
- `tools` minimal; reviewers read-only (`Read, Grep, Glob`).
- `model` chosen deliberately (see choosing-models.md).
- Body tells the agent to read `knowledge/<name>/README.md` first.
- Validate: `claude plugin validate .claude/agents` and `claude plugin validate .claude/skills`.
