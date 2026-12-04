# Subagent file reference (.claude/agents/*.md)

Source:
- https://code.claude.com/docs/en/sub-agents (Create custom subagents)
- https://code.claude.com/docs/en/model-config (section "Model aliases")

Fetched: 2026-12-04

## File format

YAML frontmatter between `---` markers (opening `---` must be line 1), then the system prompt
in Markdown. The body becomes the subagent's system prompt; it does NOT get the Claude Code
system prompt, only its own prompt plus environment details. Only `name` and `description`
are required. Field names are **camelCase** and must match exactly - unknown fields are
silently ignored (`claude --debug`, search the log for `does not recognize or apply`).

## Frontmatter fields

| Field | Values / meaning |
| :- | :- |
| `name` (req.) | Unique id, max 256 chars, no `:`, must not start with `-`. Filename need not match. Hooks see it as `agent_type` |
| `description` (req.) | When Claude should delegate. Add "use proactively" to encourage delegation |
| `tools` | Comma string `Read, Grep, Bash` or YAML list. Omitted = inherit all subagent tools. `mcp__server__*` allowed. `Agent(a, b)` type lists only honored for `--agent` main thread |
| `disallowedTools` | Same format; applied first, then `tools` resolved. `Bash(git push *)` removes ALL of Bash |
| `model` | `sonnet`, `opus`, `haiku`, `fable`, full ID (e.g. `claude-opus-5-5`), or `inherit` |
| `permissionMode` | `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, `plan`; `manual` = alias of `default`. Ignored for plugin agents |
| `maxTurns` | Max agentic turns; output returned marked partial, resumable |
| `autoCompactWindow` | Plain integer >= `100000` (`200k` is read as 200 = invalid) |
| `skills` | Skills to preload (full content injected), first 32 distinct names |
| `mcpServers` | List of server names (string) or inline `.mcp.json`-style definitions. Ignored for plugin agents |
| `hooks` | Lifecycle hooks scoped to this agent (`PreToolUse`, `PostToolUse`, `Stop` -> `SubagentStop`). Ignored for plugin agents |
| `memory` | `user` (`~/.claude/agent-memory/<name>/`), `project` (`.claude/agent-memory/<name>/`, recommended), `local` (`.claude/agent-memory-local/<name>/`) |
| `background` | `true` = always background even when Claude asks to wait |
| `omitClaudeMd` | `true` = start without user/project/local CLAUDE.md (managed still loads) |
| `effort` | `low`, `medium`, `high`, `xhigh`, `max` (availability depends on model) |
| `isolation` | `worktree` = temporary git worktree (branches from default branch) |
| `color` | `red`, `blue`, `green`, `yellow`, `purple`, `orange`, `pink`, `cyan` |
| `initialPrompt` | Auto-submitted first turn when run as main session agent (`--agent`) |
| `experimental` | Map; only `cacheTtl: 5m` or `1h` is read |

`--agents` JSON uses the same fields plus `prompt` (body); `color` and `experimental` ignored there.

## Locations and priority (same `name` -> higher wins)

1. Managed settings (`.claude/agents/` in managed settings dir) - organization
2. `--agents` CLI JSON - current session
3. `.claude/agents/` - project (walks up from cwd to repo root; closest wins)
4. `~/.claude/agents/` - user, all projects
5. Plugin `agents/` - lowest; namespaced `plugin:subfolder:name`

Project/user dirs are scanned **recursively**; subfolders don't affect identity. Two files in
the same directory with the same `name`: only one loads (`/doctor` reports it).

## Files Claude Code skips

- no `name` (treated as documentation kept beside agents);
- opening `---` not on the first line (treated as documentation);
- `name` starts with `-`, contains `:`, or > 256 chars (debug-log error);
- `name` but no `description` (debug-log reason);
- YAML that doesn't parse (no fields read; debug-log parse error).
Check with `claude plugin validate .claude/agents` (doesn't flag a missing `name`).

## Model resolution order

1. Per-invocation `model` parameter Claude passes (alias only)
2. `model` field in the definition (including `inherit`)
3. `CLAUDE_CODE_SUBAGENT_MODEL` env var
4. Main conversation's model (or spawning subagent's model, for nested subagents)

`CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` makes the env var override every definition. A family
alias matching the parent's family (e.g. parent on Opus, `model: opus`) runs the parent's exact
version. An `availableModels` allowlist can substitute a blocked model. `/tasks` shows the model.

## Tools a subagent never gets

`AskUserQuestion`, `EnterPlanMode`, `ExitPlanMode` (unless `permissionMode: plan`), `Workflow`,
`ScheduleWakeup`, `WaitForMcpServers`, `EndConversation`, `propose_skills`, and `Agent` at the
depth limit. Background subagents (the default) additionally lose most built-ins other than
Read, Grep, Glob, LSP, Bash, Edit, Write, NotebookEdit, WebFetch, WebSearch, TodoWrite, Skill,
ToolSearch, Monitor, TaskStop, SendMessage and a few others; all MCP tools are kept.

## Verbatim example (from the docs)

```markdown
---
name: code-reviewer
description: Expert code review specialist. Proactively reviews code for quality, security, and maintainability. Use immediately after writing or modifying code.
tools: Read, Grep, Glob, Bash
model: inherit
---

You are a senior code reviewer ensuring high standards of code quality and security.

When invoked:
1. Run git diff to see recent changes
2. Focus on modified files
3. Begin review immediately
```

## Gotchas

- Combined custom descriptions > 15,000 tokens -> startup warning. Keep descriptions short.
- `permissionMode` is ignored when the main session is in `bypassPermissions`, `acceptEdits`
  or `auto`; in `plan` mode the subagent stays in plan mode.
- Project agents' frontmatter `hooks` and inline `mcpServers` need workspace trust.
- `memory` auto-adds Read, Write, Edit tools; disabling auto memory disables `memory`.
- Skills with `disable-model-invocation: true` cannot be preloaded via `skills`.
- File changes are hot-reloaded; restart only for `--add-dir` agent dirs.
