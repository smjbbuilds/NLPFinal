# Delegating work with Claude Code subagents

Source:
- https://code.claude.com/docs/en/sub-agents (Create custom subagents)
- https://code.claude.com/docs/en/common-workflows (section "Delegate research to subagents")
- https://code.claude.com/docs/en/best-practices (section "Know what subagents cost", "What you can stop doing")

Fetched: 2026-12-04

## What a subagent is

- A specialized assistant that runs in **its own context window** with its own system prompt,
  tool access, and the session's permission rules. It returns only a summary to the caller.
- Its requests count toward the same usage limits as the main conversation.
- Definitions are Markdown files with YAML frontmatter in `.claude/agents/` (project) or
  `~/.claude/agents/` (user). Only `name` and `description` are required.
- Claude Code watches these directories: edits are picked up within seconds, no restart
  (except `--add-dir` directories and `--disable-slash-commands` sessions).

## How Claude decides to delegate

- Claude "automatically delegates tasks based on the task description in your request, the
  `description` field in subagent configurations, and current context."
- To encourage proactive delegation, put phrases like "use proactively" in the `description`.
- Keep descriptions short: combined custom descriptions over **15,000 tokens** trigger a startup
  warning. Put detail in the system prompt body, which loads only when the subagent runs.
- Best practice from the docs: "Write descriptions that single out one subagent."

## Explicit invocation (three escalating patterns)

1. **Natural language**: name it - "Use the spacy-expert subagent to ...". Claude decides.
2. **@-mention**: type `@` and pick it, e.g. `@"code-reviewer (agent)" look at ...`, or type
   `@agent-<name>` manually. This tells Claude to run that subagent for one task. Your full
   message still goes to Claude, which writes the subagent's task prompt.
3. **Session-wide**: `claude --agent <name>` or `"agent": "<name>"` in `.claude/settings.json`.
   The main thread takes that agent's system prompt (replacing the default Claude Code prompt),
   tools and model. CLAUDE.md still loads.

When an agent runs as the main thread (`--agent`), `tools: Agent(worker, researcher), Read`
restricts which subagent types it may spawn. In an ordinary subagent definition, the list inside
`Agent(...)` is ignored. Omitting `Agent` from `tools` means it cannot spawn subagents.

## Fresh context: what the subagent sees

A non-fork subagent starts fresh. It does **not** see conversation history, skills already
invoked, or files already read. Its initial context is:
- its own system prompt (markdown body) plus environment details - not the Claude Code prompt;
- the **task message** Claude writes when delegating;
- the CLAUDE.md hierarchy (unless `omitClaudeMd: true`; built-in Explore/Plan skip it);
- a git status snapshot; preloaded `skills`; a sibling roster if it has `SendMessage`.

It never receives your output style or the main conversation's auto memory.

A **fork** (fork mode is on by default) instead inherits the whole conversation, system prompt,
tools and model, and shares the prompt cache. Use a fork when a fresh subagent would need too
much background.

## Writing self-contained briefs

Because the subagent only has the task message (+ CLAUDE.md), every brief must include:
- the objective and the definition of "done" (a check it can run);
- exact file paths to read and to write; constraints (static site, no servers, etc.);
- expected output format (e.g. "summary under 200 words + list of changed files");
- boundaries: what NOT to touch, which other agent owns adjacent work.
If a rule must reach the subagent (e.g. "ignore `vendor/`"), restate it in the brief.

## Running, waiting, resuming

- Custom subagents spawned from the main conversation start in the **background** by default.
  Results arrive as a completion notification in a later turn.
- Background subagents get a reduced built-in tool set (Read, Grep, Glob, Bash, Edit, Write,
  WebFetch, WebSearch, Skill, SendMessage, etc. are kept). `AskUserQuestion`, plan-mode tools,
  and `Workflow` are removed from every subagent.
- Each invocation is a new instance. To continue earlier work, resume it: Claude uses
  `SendMessage` with the agent ID or name; the resumed agent keeps its full history.
- `maxTurns` stops a subagent and marks output partial; it can then be resumed.

## Nesting and concurrency limits

- Subagents can spawn subagents up to **three layers** below the main conversation by default
  (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`; set `1` to turn nesting off). At the limit the
  `Agent` tool is withheld.
- Nested subagents run on the spawning subagent's model by default.
- At least **20** subagents can run at once (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`);
  at the limit spawning fails with `Concurrent subagent limit reached`.

## When to use a subagent vs the main conversation

Main conversation: frequent back-and-forth, phases sharing lots of context, quick targeted
changes, latency matters. Subagents: verbose output you don't need, enforced tool restrictions,
self-contained work that returns a summary. Patterns: isolate high-volume ops, parallel
research, chain subagents (Claude passes relevant context from one to the next).

## Gotchas

- "Delegate to a subagent for a better answer" is listed as outdated advice: same model on the
  same task is not smarter. A *fresh reviewer* helps because it has not seen your reasoning.
- Fresh subagents may be **slower** than doing the work in place (they must re-gather context).
- Many subagents each returning detailed results can consume significant main context; ask for
  short summaries.
- `disallowedTools: Bash(git push *)` removes **all** of Bash; use a settings deny rule instead.
- Subagent reports are scanned; instructions inside a report carry no user authority.
- A message from an agent never counts as user approval for a permission prompt.
