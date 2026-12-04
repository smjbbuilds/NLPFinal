# Client Inbox Triage: team guide for Claude Code

**What this is:**
- An NLP final project, and a real tool for **SMJB Implementation Group**, which helps 8–50 person agencies and service businesses close the gap between where deals close and where the work happens.
- The app reads client emails and support tickets. For each one it shows:
  - how frustrated and urgent it is;
  - the top issues and key phrases;
  - the people, companies, products, dates, money amounts and ticket/order numbers it mentions.
- A small team can use that to decide what to answer first.

## Architecture (see `docs/04-netlify-architecture.md`)
- **Build time, Python on Netlify:**
  - NLTK 3.9.4 handles tone: VADER frustration, urgency keywords, FreqDist and collocations.
  - spaCy 3.8 with `en_core_web_sm` handles structure: entities, the EntityRuler, noun-chunk topics and dependencies.
  - Both run over `data/sample_tickets.csv` and write static JSON to `site/data/`. That JSON is committed too.
- **Browser:**
  - Plain HTML, CSS and JS render the triage queue and charts.
  - NLTK runs live in **self-hosted Pyodide** in a Web Worker for "Analyze your own message".
- **No servers.** No Netlify Functions, no outside API, no CDN at runtime.

## The team (`.claude/agents/`)
| Agent | Name | Model | Owns |
|---|---|---|---|
| `triage-orchestrator` | Quinn | opus | Plans, delegates in parallel waves, verifies and reports |
| `team-architect` | Ada | opus | Meta agent: maintains agents, skills and knowledge |
| `nltk-expert` | Nell | sonnet | Tokenizing, stopwords, VADER, urgency, FreqDist, collocations |
| `spacy-expert` | Spence | sonnet | NER, EntityRuler, noun-chunk topics, lemmas, deps, displaCy |
| `data-curator` | Dana | sonnet | Dataset sample, licence, test sets |
| `build-pipeline-engineer` | Bo | sonnet | `requirements.txt`, `scripts/build.py`, JSON contract |
| `pyodide-engineer` | Pia | sonnet | NLTK in the browser via Pyodide |
| `frontend-engineer` | Felix | sonnet | Static UI, Resources and About pages |
| `dataviz-engineer` | Vera | sonnet | Charts and provenance styling |
| `netlify-engineer` | Nico | haiku | `netlify.toml`, headers, deploy |
| `qa-engineer` | Tess | sonnet | pytest, Playwright, privacy checks |
| `nlp-evaluator` | Eli | opus | Honest quality metrics and error analysis |

Personalities and the reasons for each model choice are in `docs/agent-brains.md`. Roles and the shared-skill matrix are in `docs/expert-roster.md`.

## Working rules
1. **Start with the orchestrator.** For multi-step work, use `triage-orchestrator`. It runs every expert whose inputs are ready **in parallel** and waits only on real dependencies.
2. **Knowledge first.** Every agent reads `knowledge/<agent-name>/` (official-doc notes with source links) before answering.
3. **Skills live in `.claude/skills/<name>/SKILL.md`.**
   - The JSON contract is `triage-data-contract`.
   - Scoring rules are `vader-urgency-scoring`.
4. **Provenance.** Every result in the UI is labeled **NLTK**, **spaCy** or **NLTK + spaCy**.
5. **Parity.** Pin `nltk==3.9.4`, the version in Pyodide 314.0.8, so build and browser scores match.
6. **Privacy.**
   - Message text never leaves the browser.
   - The dataset is synthetic and licensed **CC BY-NC 4.0**: non-commercial, attribution required.
7. **Honesty.** Report test failures and weak metrics as they are.
8. **Team changes go through `team-architect`.** Then run `python scripts/check_team.py`.

## Commands
```bash
pip install -r requirements.txt
python scripts/build.py          # writes site/data/*.json
python -m http.server -d site    # preview at http://localhost:8000
pytest                           # tests
python scripts/check_team.py     # validate agents, skills, knowledge
```
