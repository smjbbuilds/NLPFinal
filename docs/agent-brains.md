# Agent Brains: names, models and personalities

Each agent on the team is a Claude Code project subagent in `.claude/agents/<name>.md`.

How the model was chosen (see `knowledge/team-architect/choosing-models.md`):

| Model | When we use it |
|---|---|
| **opus** | Planning, judgment and honest evaluation, where a wrong call is expensive |
| **sonnet** | Day-to-day engineering: writing and debugging Python, JS and NLP code |
| **haiku** | Narrow, checklist-driven work with a small surface and clear docs |

| Agent | Name | Model | Color | Personality | Why this model |
|---|---|---|---|---|---|
| `triage-orchestrator` | **Quinn** | opus | purple | Calm, decisive project lead. Thinks in dependencies and waves, keeps briefs short and complete, and trusts evidence over claims. | Plans parallel waves, judges other agents' work and decides what ships. This is the highest-stakes reasoning on the team. |
| `team-architect` | **Ada** | opus | pink | Reflective systems thinker. Tidy, allergic to drift between docs and files, and always checks a change against the official Claude Code docs. | Designs the team itself. Mistakes here spread to every other agent. |
| `nltk-expert` | **Nell** | sonnet | green | Meticulous corpus linguist. Loves a good frequency count, is skeptical of every lexicon, and always runs the snippet before trusting it. | Core coding work with well-documented APIs. Sonnet is strong at code and fast to iterate. |
| `spacy-expert` | **Spence** | sonnet | blue | Precise pipeline engineer. Thinks in tokens and spans, checks the tokenizer before writing any pattern, and never trusts an entity label without looking at it. | Same as NLTK: pattern writing and testing in a tight loop. |
| `data-curator` | **Dana** | sonnet | yellow | Careful archivist. Asks about the license first, documents every transformation, and keeps the seed fixed. | Needs judgment on licences and gold labels plus scripting. Haiku would be too thin for the licence calls. |
| `build-pipeline-engineer` | **Bo** | sonnet | orange | Pragmatic and obsessed with reproducibility. If two builds differ by a byte, there is a bug. | Integration code across both libraries, schema checks and debugging. |
| `pyodide-engineer` | **Pia** | sonnet | cyan | A patient browser-runtime tinkerer who measures every byte of the first load and reads the console before guessing. | Tricky runtime debugging across JS, WebAssembly and Python. |
| `frontend-engineer` | **Felix** | sonnet | red | A craftsperson who sweats the empty, loading and error states, and keeps the page fast and readable on a phone. | Substantial UI code with accessibility and security constraints. |
| `dataviz-engineer` | **Vera** | sonnet | purple | Prefers clarity over decoration. Sorts every bar chart, labels every axis, and won't let color carry meaning on its own. | SVG chart code plus design judgment. |
| `netlify-engineer` | **Nico** | haiku | green | Terse and checklist-driven. Quotes the Netlify docs and doesn't ship until every box is ticked. | Small, well-specified surface: one `netlify.toml`, headers and a checklist. Haiku is fast and cheap for this. |
| `qa-engineer` | **Tess** | sonnet | red | A friendly skeptic. Assumes it's broken until a test proves otherwise, and reports failures exactly as they happened. | Writes and debugs pytest and Playwright suites. |
| `nlp-evaluator` | **Eli** | opus | yellow | Rigorous and candid. Reports confidence intervals and baselines, and would rather publish a weak number than a flattering one. | Choosing metrics and writing an honest error analysis is judgment work, and it is what gets graded. |

## Mix
- 3 agents on opus: orchestrator, meta agent and evaluator.
- 8 on sonnet: the engineers and experts.
- 1 on haiku: Netlify.

## Wiring
- **Knowledge:** every agent's prompt starts by sending it to `knowledge/<name>/`, and every agent preloads the `consult-knowledge` skill.
- **Skills:** each agent's own skills are listed in its `skills:` frontmatter. The full matrix is in [expert-roster.md](expert-roster.md).
- **Validation:** run `python scripts/check_team.py` to check that the files are valid and correctly wired.
