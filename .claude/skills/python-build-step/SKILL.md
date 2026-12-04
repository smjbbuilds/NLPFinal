---
name: python-build-step
description: Write and run the Client Inbox Triage Python build step (requirements.txt with pinned nltk 3.9.4, spaCy 3.8 and the en_core_web_sm wheel; scripts/build.py entry point; deterministic JSON into site/data) so it runs on Netlify's build image and locally. Use when changing dependencies, the build script or its outputs.
---

# The Python build step

Reference: `knowledge/build-pipeline-engineer/`. Architecture: `docs/04-netlify-architecture.md`.

## Layout
- `requirements.txt`:
  - `nltk==3.9.4`
  - `spacy>=3.8,<3.9`
  - the `en_core_web_sm` 3.8.0 wheel URL
  - `jsonschema` (build-time checks only)
- `triage/`: the Python package.
  - `text.py`: cleaning and tokenizing.
  - `scoring.py`: NLTK scoring, pure Python, also loaded in Pyodide.
  - `nltk_analysis.py`
  - `spacy_analysis.py`
  - `combine.py`
- `scripts/build.py`: reads `data/sample_tickets.csv` and writes `site/data/tickets.json`, `summary.json` and `lexicon.json`, then validates them against `scripts/schema/`.
- **Netlify:** `PYTHON_VERSION = "3.12"`, build command `python scripts/build.py`, publish folder `site`.

## Rules
- **Deterministic:** sorted keys, rounded floats, and no timestamps except `generated_at`. Rebuilding with no input change must produce no diff apart from that line.
- **Self-contained:**
  - Fetch NLTK data into the repo's `nltk_data/` (never `/tmp`, because NLTK 3.10+ refuses other users' writable dirs).
  - Copy the browser assets into `site/`.
- **Generated JSON is committed.** If the build fails on Netlify, the committed `site/data/*.json` still serves. The build must therefore fail loudly rather than write partial files: write to a temp file and rename.
- **Budget:** about 300 tickets should take under 1 minute after install.
