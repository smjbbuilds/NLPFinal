# Project plan reference

**PROJECT-SPECIFIC** - this note describes this repository's own plan and conventions.
It is not from Anthropic documentation.

Source (project files, not web; repository: https://github.com/smjbbuilds/NLPFinal):
- docs/README.md (project plan index)
- docs/expert-roster.md (who owns what)
- docs/04-netlify-architecture.md (static deploy architecture)
- Supporting research: docs/01-nltk-research.md, docs/02-spacy-research.md, docs/03-dataset-research.md

Written: 2026-12-04. If a file above is missing or disagrees with this note, the file in
`docs/` wins; update this note.

## The product

"Client Inbox Triage": a fully static web app that classifies and prioritizes client messages.
- NLTK + spaCy are used **at build time** to design features and produce static artifacts.
- **NLTK runs in the browser via Pyodide** for live triage of messages.
- Hosted on **Netlify** as static files. **No servers, no serverless functions, no backend.**

## Delivery order

Work proceeds in this dependency order; a stage starts only when its inputs are accepted:

1. **Data** (`data-curator`) - sample tickets, label scheme, splits, data README.
2. **NLP design** (`nltk-expert`, `spacy-expert`) - features, classifier choice, what is
   computed at build time vs in the browser.
3. **Build step** (`build-pipeline-engineer`) - offline script(s) producing static artifacts
   (models, lexicons, JSON) from data + NLP design.
4. **Pyodide** (`pyodide-engineer`) - load Python + NLTK and the artifacts in the browser.
5. **UI** (`frontend-engineer`) - inbox view, triage labels, explanations.
6. **Netlify** (`netlify-engineer`) - static deploy config, headers, caching.
7. **QA** (`qa-engineer`) - tests and end-to-end acceptance checks; reviews every stage.

Safe parallelism: the two NLP experts can review in parallel; UI layout can be sketched while
the build artifact format is being fixed; QA can write acceptance criteria early.

## How the orchestrator uses this

- Before planning, read `docs/README.md` and `docs/expert-roster.md` for the current state.
- Each delegation brief names the stage, the inputs (file paths), the outputs expected, the
  owning agent, and the check that proves it is done.
- Integrate in order; do not let a later stage redefine an earlier stage's contract silently.
- Restate constraints in every brief: static only, spaCy build-time only, NLTK via Pyodide.

## Gotchas

- spaCy must never be required in the browser bundle.
- Anything that sounds like an API endpoint or a Netlify Function violates the no-server rule.
- Pyodide startup and package size are real constraints: keep browser-side artifacts small.
