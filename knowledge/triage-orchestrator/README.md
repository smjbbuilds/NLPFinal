# triage-orchestrator knowledge index

Reference notes for the `triage-orchestrator` agent: the lead agent that plans work on the
static "Client Inbox Triage" app, delegates to expert subagents, and integrates their results.

Fetched: 2026-12-04. Every note lists the exact URLs it was written from under "Source:".
Notes marked **PROJECT-SPECIFIC** are team conventions, not Anthropic documentation.

## Read these before answering

Read in this order before planning, delegating, or reporting on any multi-step task:

1. [project-plan-reference.md](project-plan-reference.md) - PROJECT-SPECIFIC. Where the plan
   lives (`docs/README.md`, `docs/expert-roster.md`, `docs/04-netlify-architecture.md`) and the
   delivery order: data -> NLP design -> build step -> Pyodide -> UI -> Netlify -> QA.
2. [delegation-with-subagents.md](delegation-with-subagents.md) - how Claude Code delegates to
   subagents: `description` routing, explicit invocation and @-mentions, fresh context, what a
   subagent does and does not see, writing self-contained briefs, nesting and concurrency limits.
3. [orchestrator-workers-pattern.md](orchestrator-workers-pattern.md) - Anthropic's
   orchestrator-workers pattern and lessons from the multi-agent research system: when to
   parallelize, how to brief, effort scaling, verifying worker output.
4. [claude-md-and-memory.md](claude-md-and-memory.md) - CLAUDE.md locations, load order,
   `@path` imports, what belongs in CLAUDE.md vs skills vs rules.

## The team this agent coordinates

| Subagent | Owns |
| :- | :- |
| `nltk-expert` | NLTK tokenization, classifiers, lexicons; what runs in-browser via Pyodide |
| `spacy-expert` | spaCy pipelines used at build time only (NER, parsing, rule matching) |
| `data-curator` | sample/synthetic ticket data, labels, splits, data docs |
| `build-pipeline-engineer` | the offline build step that turns data + NLP into static artifacts |
| `pyodide-engineer` | loading Python/NLTK in the browser, packaging, startup time |
| `frontend-engineer` | the static UI (inbox list, triage labels, explanations) |
| `netlify-engineer` | static deploy config, headers, caching; no server functions |
| `qa-engineer` | tests, acceptance checks, end-to-end verification |

Hard project constraints to restate in every brief: static site only, no servers or serverless
functions, spaCy only at build time, NLTK in the browser via Pyodide, deploy on Netlify.

## Quick rules of thumb (from the notes)

- Route by naming the subagent explicitly; do not rely on vague requests.
- Every brief must stand alone: the subagent has not seen this conversation.
- Parallelize only independent work; chain dependent steps in delivery order.
- Verify each worker's output against a concrete check before integrating it.
- Ask workers for short summaries plus file paths, not pasted file contents.
