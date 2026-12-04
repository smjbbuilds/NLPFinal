# Choosing models for subagents (opus vs sonnet vs haiku)

Source:
- https://platform.claude.com/docs/en/about-claude/models/overview (Models overview; requested URL https://docs.claude.com/en/docs/about-claude/models/overview redirects here)
- https://platform.claude.com/docs/en/about-claude/models/choosing-a-model (Choosing the right model)
- https://code.claude.com/docs/en/model-config (section "Model aliases")
- https://code.claude.com/docs/en/sub-agents (section "Choose a model")
- https://code.claude.com/docs/en/best-practices (sections "Change the model and effort", "Know what subagents cost")

Fetched: 2026-12-04. Prices and versions change; re-check the overview page before relying on numbers.

## Current lineup (Models overview table, as fetched)

| | Fable 5.2 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
| :- | :- | :- | :- | :- |
| Description | Demanding reasoning, long-horizon agentic work | Long-running agentic coding and knowledge work | Best combination of speed and intelligence | High-volume, latency-sensitive: classification, extraction, routing |
| Latency | Moderate | Moderate | Fast | Fastest |
| Price (input / output per MTok) | $8 / $40 | $4 / $20 | $2 / $10 | from $0.10 / from $0.50 |
| API ID | `claude-fable-5-2` | `claude-opus-5-5` | `claude-sonnet-5-5` | `claude-haiku-5-5` |
| Default effort | `high` | `medium` | `high` | `medium` |
| Context / max output | 1M / 128K | 1M / 128K | 1M / 128K | 1M / 128K |

All support text+image input, tool use, vision, adaptive thinking. Batch API is 50% off.
The overview says: "If you're unsure which model to use, start with Claude Opus 5.5."

## Selection matrix (Choosing a model)

- Highest capability -> **Fable 5.2** (hours-long sessions, deep research).
- Complex agentic coding and enterprise work -> **Opus 5.5** (multihour coding, refactors).
- Speed + capability for everyday coding/agent work -> **Sonnet 5.5** (code gen, data analysis).
- Lowest latency and price -> **Haiku 5.5** (real-time, high-volume, **subagent tasks**).
- Effort is "often a better lever than switching models."

## Claude Code guidance

- Best practices: "the default Opus 5.5 handles most coding well and Sonnet costs less on
  routine work... Haiku is a good fit for subagents doing simple jobs."
- Subagents: "Set `model: haiku` ... if its work is simple, like collecting the files that
  import a module or checking links in the docs."
- Subagents are the same model (or smaller) by default: you get parallelism or a fresh
  reviewer, not a smarter answer.

## `model` values Claude Code accepts in agent frontmatter

- Aliases: `sonnet`, `opus`, `haiku`, `fable`
- Full model ID, e.g. `claude-opus-5-5`, `claude-sonnet-5-5`
- `inherit` (parent conversation's model)
- Omitted -> subagent model order (per-invocation param > field > `CLAUDE_CODE_SUBAGENT_MODEL` > parent)

Other aliases exist for `/model` / `--model` (not documented for agent frontmatter): `default`,
`best` (= opus), `sonnet[1m]`, `opus[1m]`, `opusplan` (opus in plan mode, sonnet for execution).

On the Anthropic API the aliases resolve to Opus 5.5, Sonnet 5.5, Haiku 5.5; `fable` -> Fable 5.2.
On Bedrock/Vertex/etc. `sonnet`/`haiku` may resolve to older versions. Pin with a full ID if
it matters. A family alias equal to the parent's family runs the parent's exact version.

## Suggested defaults for this team (PROJECT-SPECIFIC recommendation)

| Agent | Suggested `model` | Why |
| :- | :- | :- |
| triage-orchestrator | `opus` (or `inherit`) | Planning, integration, judgment |
| team-architect | `opus` | Writes prompts/config other agents depend on |
| nltk-expert, spacy-expert, pyodide-engineer, build-pipeline-engineer | `sonnet` or `opus` | Design + code; raise to opus for hard debugging |
| frontend-engineer, netlify-engineer | `sonnet` | Everyday coding |
| data-curator | `sonnet` | Data shaping, docs |
| qa-engineer | `sonnet`; `haiku` for link/lint sweeps | Checks are mostly mechanical |

## Gotchas

- `effort` levels available depend on the model.
- `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` overrides every `model` field.
- A smaller model also gives a smaller context window if that model's window is smaller.
