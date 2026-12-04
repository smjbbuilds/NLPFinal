# Expert Roster: Client Inbox Triage

This is the team of expert agents that designs, builds, tests and deploys the Client Inbox Triage app. The app follows the architecture recommended in [04-netlify-architecture.md](04-netlify-architecture.md):

- **Build time (Python, on Netlify's build image):** NLTK 3.9.4 and spaCy 3.8 with `en_core_web_sm` run over `data/sample_tickets.csv`. They write static JSON and displaCy HTML into the publish folder.
- **Browser (static HTML/CSS/JS):** the page renders the triage queue and charts from that JSON.
- **Browser (Pyodide in a Web Worker):** NLTK runs live for the "Analyze your own message" box. Pyodide is self-hosted on the site.
- **No servers:** no Netlify Functions and no outside API.

Roles are limited to what that stack needs: no backend, database, auth or mobile roles.

## Roles

| # | Agent (`name`) | One-line job description |
|---|---|---|
| 1 | `triage-orchestrator` | Turns the goal into a plan, runs the experts in parallel waves, and integrates and signs off on their results. |
| 2 | `team-architect` (meta agent) | Maintains the team itself: agent definitions, skills and knowledge folders. Adds or retires roles when the work changes. |
| 3 | `nltk-expert` | Owns the NLTK side, at build time and in Pyodide: tokenizing, stopwords, VADER frustration, the urgency keyword score, FreqDist top terms and bigram key phrases. |
| 4 | `spacy-expert` | Owns the spaCy side: the `en_core_web_sm` pipeline, named entities, an EntityRuler for ticket and order IDs and products, noun-chunk request topics, lemmas, dependency parsing and displaCy. |
| 5 | `data-curator` | Finds, licenses, samples and cleans the ticket dataset, and adds the small hand-written test set the sample lacks (money, dates, IDs). |
| 6 | `build-pipeline-engineer` | Writes the Python build step that runs NLTK and spaCy over the sample and emits validated, deterministic static JSON and HTML. |
| 7 | `pyodide-engineer` | Runs NLTK in the browser: Pyodide in a Web Worker, NLTK data in the virtual file system, and scores identical to the build step's. |
| 8 | `frontend-engineer` | Builds the static app in plain HTML, CSS and JS: the priority-sorted queue, ticket detail, the analyze box, and the Resources and About pages. |
| 9 | `dataviz-engineer` | Designs the charts (priority bands, top issues, entity counts, score vs. label) and the NLTK / spaCy / both provenance labels, so the visuals read clearly and honestly. |
| 10 | `netlify-engineer` | Ships the site on Netlify: `netlify.toml`, Python version, build command, publish folder, headers, self-hosted Pyodide assets and deploy checks. |
| 11 | `qa-engineer` | Tests the software: pytest for the pipeline, the JSON schema, a local full build, browser tests of the built site, and no requests to outside hosts. |
| 12 | `nlp-evaluator` | Measures NLP quality honestly: urgency score vs. priority labels, a spot-check of entity precision, build/browser parity, and an error analysis with examples. |

### Why these twelve and not more

- **No backend or API engineer.** Netlify Functions cannot run Python, and the architecture needs none.
- **The QA engineer and the NLP evaluator are separate.** One asks "does the software work?" and the other asks "are the NLP results any good?". A grader, and a client, will ask both.
- **The data-viz engineer is separate from the frontend engineer.** Chart choice and the labels showing what came from NLTK, spaCy or both are the core of what a busy team sees. The frontend engineer owns layout, behavior and accessibility.
- **The orchestrator and the meta agent are separate.** The orchestrator runs the project, and the meta agent maintains the team. Keeping them apart stops planning work from silently rewriting agent definitions.

## Skills

Each skill is one reusable capability, stored as `.claude/skills/<skill-name>/SKILL.md`. In the table below, ● means the skill is preloaded into that agent.

The column headers use short names:

| Column | Agent |
|---|---|
| orch | `triage-orchestrator` |
| meta | `team-architect` |
| nltk | `nltk-expert` |
| spacy | `spacy-expert` |
| data | `data-curator` |
| build | `build-pipeline-engineer` |
| pyo | `pyodide-engineer` |
| front | `frontend-engineer` |
| viz | `dataviz-engineer` |
| netl | `netlify-engineer` |
| qa | `qa-engineer` |
| eval | `nlp-evaluator` |

| Skill | What it covers | orch | meta | nltk | spacy | data | build | pyo | front | viz | netl | qa | eval |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `consult-knowledge` | Read your `knowledge/<agent>/` folder first, and cite the official source behind each answer | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● | ● |
| `triage-data-contract` | The JSON contract shared by the build step, the browser scorer, the UI and the charts | ● | | ● | ● | | ● | ● | ● | ● | | ● | ● |
| `task-delegation` | Break work into parallel waves, choose the expert, write self-contained briefs, verify results | ● | ● | | | | | | | | | | |
| `agent-authoring` | Write valid Claude Code subagent and skill files, and wire skills and knowledge folders to agents | ● | ● | | | | | | | | | | |
| `nltk-text-preprocessing` | Email cleanup, `TweetTokenizer`/`word_tokenize`, `sent_tokenize`, stopwords plus email stopwords, NLTK data packages | | | ● | | | ● | ● | | | | | |
| `vader-urgency-scoring` | VADER frustration, the urgency keyword lexicon, caps and `!` signals, the combined priority score and its bands | | | ● | | | ● | ● | | | | | ● |
| `keyphrase-collocations` | `FreqDist` top terms and `BigramCollocationFinder` key phrases (likelihood ratio, frequency filter) | | | ● | | | ● | | | | | | |
| `spacy-entity-extraction` | `en_core_web_sm` NER mapped to people, companies, products, dates and money, plus an EntityRuler for `TICKET_ID`, `ORDER_ID` and `PRODUCT` | | | | ● | | ● | | | | | | ● |
| `spacy-request-topics` | Noun-chunk topics ("billing issue", "login problem"), lemma normalization, verb–object requests, negation | | | | ● | | ● | | | | | | |
| `displacy-rendering` | Static displaCy entity HTML with app colors, embedded safely | | | | ● | | ● | | ● | | | | |
| `dataset-sampling` | Download without login, record the license, reproducible sample (seed 42), cleanup, weak labels, hand test set | | | | | ● | ● | | | | | | ● |
| `python-build-step` | `requirements.txt` with pinned versions and the model wheel, build entry point, deterministic output, Netlify build time | | | ● | ● | | ● | | | | ● | | |
| `pyodide-nltk-runtime` | Self-hosted Pyodide in a Web Worker, `loadPackage("nltk")`, unpacking `nltk_data`, the message protocol | | | | | | | ● | ● | | ● | | |
| `static-frontend-ui` | Plain HTML/CSS/JS app, accessible color bands, safe text rendering, no framework, no tracking | | | | | | | ● | ● | ● | | | |
| `data-visualization` | Chart choice, accessible palettes, dependency-free SVG/CSS charts, NLTK / spaCy / both provenance badges | | | | | | | | ● | ● | | | ● |
| `netlify-deploy` | `netlify.toml`, `PYTHON_VERSION`, build command and publish folder, headers for `.wasm`/`.whl`/`.json`, deploy previews | ● | | | | | | | | | ● | ● | |
| `nlp-evaluation` | Spearman and AUC of urgency vs. priority, confusion matrix of bands, entity spot-check, parity, error analysis | | | ● | ● | ● | | | | ● | | ● | ● |
| `browser-testing` | Playwright checks of the built site: the queue renders, the worker loads, the analyze box scores, no outside requests | | | | | | | ● | ● | | | ● | |
| `privacy-guard` | Client text stays in the browser, only the sample data ships, PII is scrubbed from fixtures, no analytics | ● | | | | ● | | ● | ● | | ● | ● | |

### Skills each agent carries

| Agent | Skills |
|---|---|
| `triage-orchestrator` | consult-knowledge, triage-data-contract, task-delegation, agent-authoring, netlify-deploy, privacy-guard |
| `team-architect` | consult-knowledge, task-delegation, agent-authoring |
| `nltk-expert` | consult-knowledge, triage-data-contract, nltk-text-preprocessing, vader-urgency-scoring, keyphrase-collocations, python-build-step, nlp-evaluation |
| `spacy-expert` | consult-knowledge, triage-data-contract, spacy-entity-extraction, spacy-request-topics, displacy-rendering, python-build-step, nlp-evaluation |
| `data-curator` | consult-knowledge, dataset-sampling, nlp-evaluation, privacy-guard |
| `build-pipeline-engineer` | consult-knowledge, triage-data-contract, nltk-text-preprocessing, vader-urgency-scoring, keyphrase-collocations, spacy-entity-extraction, spacy-request-topics, displacy-rendering, dataset-sampling, python-build-step |
| `pyodide-engineer` | consult-knowledge, triage-data-contract, nltk-text-preprocessing, vader-urgency-scoring, pyodide-nltk-runtime, static-frontend-ui, browser-testing, privacy-guard |
| `frontend-engineer` | consult-knowledge, triage-data-contract, displacy-rendering, pyodide-nltk-runtime, static-frontend-ui, data-visualization, browser-testing, privacy-guard |
| `dataviz-engineer` | consult-knowledge, triage-data-contract, static-frontend-ui, data-visualization, nlp-evaluation |
| `netlify-engineer` | consult-knowledge, python-build-step, pyodide-nltk-runtime, netlify-deploy, privacy-guard |
| `qa-engineer` | consult-knowledge, triage-data-contract, netlify-deploy, nlp-evaluation, browser-testing, privacy-guard |
| `nlp-evaluator` | consult-knowledge, triage-data-contract, vader-urgency-scoring, spacy-entity-extraction, dataset-sampling, data-visualization, nlp-evaluation |

### Most shared skills

1. **`consult-knowledge` (12 agents).** Every answer is grounded in that agent's folder of official documentation.
2. **`triage-data-contract` (9 agents).** One JSON contract keeps the build step, the browser scorer, the UI, the charts and the evaluation in agreement.
3. **`nlp-evaluation` (7 agents).** Each expert designs its own metrics, and the evaluator runs all of them.
4. **`privacy-guard` (6 agents).** Client emails are sensitive, and this tool will be used on real inboxes.
5. **`vader-urgency-scoring` (4 agents).** The score must be identical at build time and in the browser.

## How the team works together (parallel waves)

```mermaid
flowchart LR
  O[triage-orchestrator] --> W1
  subgraph W1[Wave 1: inputs]
    D[data-curator]
    N[nltk-expert]
    S[spacy-expert]
  end
  subgraph W2[Wave 2: build]
    B[build-pipeline-engineer]
    P[pyodide-engineer]
    F[frontend-engineer]
    V[dataviz-engineer]
    L[netlify-engineer]
  end
  subgraph W3[Wave 3: verify]
    Q[qa-engineer]
    E[nlp-evaluator]
  end
  W1 --> W2 --> W3
  W3 -->|defects| O
  M[team-architect] -. maintains agents, skills, knowledge .-> O
```

The orchestrator starts every expert whose inputs are ready at the same time, and waits only on real dependencies:

- **Wave 1 (inputs):** the data curator delivers the sample. The NLTK and spaCy experts write the analysis modules against the shared JSON contract.
- **Wave 2 (build):** the build pipeline wires the modules into the build step. In parallel:
  - the Pyodide engineer ports the NLTK scorer to the browser;
  - the frontend and data-viz engineers build the UI against the contract;
  - the Netlify engineer writes the deploy config.
- **Wave 3 (verify):** the QA engineer and the NLP evaluator run at the same time and report defects back to the orchestrator.
- **Peer reviews** (for example, the NLTK expert reviews the Pyodide port, and the spaCy expert reviews the build step's entity output) run in parallel too.
- **The team architect** steps in whenever the team itself needs to change.
