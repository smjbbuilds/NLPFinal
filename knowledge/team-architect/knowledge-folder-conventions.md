# Knowledge folder conventions and adding a new agent

**PROJECT-SPECIFIC** - these are this team's own conventions, not Anthropic documentation.
Where they rely on Claude Code behavior, the relevant official page is cited.

Source (for the Claude Code behavior referenced):
- https://code.claude.com/docs/en/sub-agents (agent files, `skills`, `memory`, what loads at startup)
- https://code.claude.com/docs/en/skills (SKILL.md locations and fields)
- https://code.claude.com/docs/en/memory (CLAUDE.md, `@path` imports)

Written: 2026-12-04

## Why knowledge folders exist

A subagent starts with a fresh context: its own system prompt, the delegation message, the
CLAUDE.md hierarchy and any preloaded skills - nothing else. Reference notes fetched from
official docs therefore live in-repo, where each agent can read them on demand, instead of
relying on model memory. They are plain files, not a Claude Code feature: the agent's system
prompt must tell it to read them.

## Folder layout

```text
knowledge/
└── <agent-name>/          # exactly matches the agent's frontmatter `name`
    ├── README.md          # index + "Read these before answering" list
    └── <topic>.md         # one topic per note, kebab-case filenames
```

## Rules for every note

1. Title (`# ...`) on line 1.
2. `Source:` block at the top listing the **exact URLs actually read** (not just the site).
3. `Fetched: YYYY-MM-DD` (or `Written:` for project-specific notes).
4. Notes that are team conventions or interpretations are marked **PROJECT-SPECIFIC**.
5. Concise, accurate content: quote numbers/limits verbatim; no guessing from memory.
6. A `## Gotchas` section at the end.
7. 40-150 lines. Split a topic if it grows beyond that.
8. When docs change, re-fetch and update the date; don't append contradictory notes.

## Rules for every README.md index

- One-paragraph role summary of the agent.
- "Read these before answering" ordered list linking every note with a one-line summary.
- Optional: quick rules of thumb, related notes in other agents' folders (relative links).

## Agents must read their folder before answering

Every agent's system prompt (body of `.claude/agents/<name>.md`) includes a line such as:

> Before answering, read `knowledge/<name>/README.md` and the notes it lists under
> "Read these before answering". Cite the note (and its Source URL) when relying on it.
> If a note conflicts with the code or docs/, say so and prefer the primary source.

The orchestrator's delegation briefs may also point a worker at specific notes.

## Adding a new agent end-to-end

1. **Agent file** - `.claude/agents/<name>.md`
   - `---` on line 1; `name: <name>` (lowercase, hyphens, no `:`); short routing
     `description` that singles out this agent; minimal `tools`; deliberate `model`
     (see choosing-models.md); optional `skills:`, `memory: project`, `color`.
   - Body: role, responsibilities, boundaries (what it must not touch), project constraints
     (static site, no servers, spaCy build-time only, NLTK via Pyodide, Netlify), the
     "read your knowledge folder first" line, and the output format it returns.
2. **Skills** - `.claude/skills/<skill-name>/SKILL.md` for each repeatable procedure the agent
   owns. Third-person description with trigger words, under 1,536 chars with `when_to_use`.
   Do not set `disable-model-invocation: true` on a skill you list in an agent's `skills:` -
   it can't be preloaded.
3. **Knowledge** - `knowledge/<name>/README.md` + topic notes following the rules above,
   built from fetched official docs.
4. **Roster docs** - add a row for the agent to `docs/agent-brains.md` (agent, model,
   knowledge folder, skills, owns) and to `docs/expert-roster.md` if it is a delivery expert.
5. **CLAUDE.md** - add the agent to the team list / routing table in the project
   `CLAUDE.md` (keep CLAUDE.md short; link, don't duplicate).
6. **Orchestrator** - if the triage-orchestrator should delegate to it, update its README team
   table and its agent file's body.
7. **Validate** - `claude plugin validate .claude/agents` and `.claude/skills`; then try one
   explicit invocation ("Use the <name> subagent to ...") and confirm it reads its README.

## Renaming or removing an agent

Update all of: agent file `name`, `knowledge/<old>/` folder name, `docs/agent-brains.md`,
`docs/expert-roster.md`, CLAUDE.md, orchestrator references, and any `skills:` / `agent:` fields
that name it. Search the repo for the old name before finishing.

## Gotchas

- Folder name must equal the frontmatter `name`, or agents will look in the wrong place.
- Claude Code does not auto-load `knowledge/`; if the prompt line is missing, it is never read.
- Don't `@import` whole knowledge folders into CLAUDE.md: imports load every session and
  don't reduce context cost.
- Agent `memory:` (`.claude/agent-memory/<name>/`) is separate from `knowledge/`: memory is
  what the agent learns; knowledge is curated, sourced reference material.
