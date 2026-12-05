# Client Inbox Triage

**Read client emails and support tickets and see what to answer first.**

For every message, the app shows:
- how frustrated and how urgent it is;
- the top issues and key phrases;
- the people, companies, products, dates, money amounts and ticket or order numbers it mentions.

This is an NLP final project. It is also a working tool for **SMJB Implementation Group**, which helps agencies and service businesses (about 8–50 people) close the gap between where deals close and where the work actually happens.

It was built by an AI agent team (Claude Code subagents) for SMJB Implementation Group by Sade Bobb.

## What it does

| Feature | Library | Where it runs |
|---|---|---|
| Frustration (VADER sentiment, ALL-CAPS and `!` signals) | **NLTK** | Build time and live in the browser |
| Urgency from a weighted urgency-keyword lexicon | **NLTK** | Build time and live in the browser |
| Top words (`FreqDist`) and key phrases (bigram collocations) | **NLTK** | Build time |
| People, companies, products, dates and money (`en_core_web_sm` NER) | **spaCy** | Build time |
| Ticket and order numbers and product names (EntityRuler) | **spaCy** | Build time |
| Request topics ("billing issue", "login problem") from noun chunks, and asks from the dependency parse | **spaCy** | Build time |
| Entity highlights (displaCy) | **spaCy** | Build time, embedded as static HTML |
| Priority score and band (critical/high/medium/low), and top issues | **NLTK + spaCy** | Build time |
| "Analyze your own message" box | **NLTK** via Pyodide | Your browser only. Text never leaves the page |

Every result in the UI carries an **NLTK**, **spaCy** or **NLTK + spaCy** badge.

## How it works (no servers)

```
data/sample_tickets.csv ──► scripts/build.py (Netlify build, Python 3.12)
                              ├─ NLTK 3.9.4: tone, urgency, top terms, key phrases
                              ├─ spaCy 3.8 + en_core_web_sm: entities, topics, displaCy
                              └─► site/data/tickets.json, summary.json, lexicon.json  (committed)
site/ (static HTML/CSS/JS) ──► Netlify CDN
browser ──► self-hosted Pyodide 314.0.8 (site/pyodide/) + NLTK ──► live "Analyze" box
```

Why this design:
- Netlify can run Python only at build time. Its Functions support JS/TS/Go only.
- spaCy is not available in Pyodide, so spaCy runs only at build time.
- NLTK 3.9.4 is built into Pyodide, and the build pins the same version, so browser scores match build scores.

Full research: [docs/README.md](docs/README.md).

## Run it locally

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/build.py                   # about 3 s for 300 tickets; writes site/data/*.json
python scripts/serve_site.py --port 8888  # serves site/ with the same headers as Netlify
# open http://127.0.0.1:8888/
```

Tests:
```bash
pip install pytest playwright             # Playwright needs a Chromium browser
pytest -q                                 # fast tests
pytest -q -m slow                         # browser and Pyodide tests
python scripts/evaluate.py                # NLP quality report
python scripts/check_team.py              # validate the agent team files
```

## Deploy to Netlify

1. Push this repository to GitHub. It is already at https://github.com/smjbbuilds/NLPFinal.
2. In Netlify, choose **Add new project** → **Import an existing project** → **GitHub**, then pick **smjbbuilds/NLPFinal**.
3. Leave the build settings as they are. Netlify reads them from `netlify.toml`:
   - build command `python scripts/build.py`
   - publish folder `site`
   - `PYTHON_VERSION = "3.12"`
   - Netlify installs `requirements.txt` automatically.
4. Click **Deploy**. The first build takes a few minutes while spaCy and the model install.
5. Check the live site:
   - The inbox loads.
   - **Analyze** returns a score. The first run downloads about 8 MB of Python runtime.
   - In DevTools → Network, all requests go to your own `*.netlify.app` host.

If NLTK or spaCy ever fail on Netlify's build image, `scripts/build.py` prints a loud **WARNING**, keeps the committed `site/data/*.json`, and the deploy still succeeds.

More detail, the header checklist and limits: [docs/deploy.md](docs/deploy.md).

## Repository map

| Path | What |
|---|---|
| `triage/` | Python package. `text.py`, `scoring.py` (shared with the browser) and `nltk_analysis.py` are NLTK. `spacy_analysis.py` is spaCy. `combine.py` is both. `evaluation.py` holds the metrics |
| `scripts/` | `build.py` (Netlify build), `evaluate.py`, `serve_site.py`, `fetch_pyodide.py`, `fetch_nltk_data.py`, `make_sample.py`, `check_team.py` |
| `site/` | The published static site, with generated data committed |
| `data/` | 300-ticket sample, dev slice, hand-written entity test cases, product list, topic map |
| `nltk_data/` | Vendored NLTK data: `vader_lexicon`, `stopwords`, `punkt_tab` (English) |
| `tests/` | pytest and Playwright tests |
| `docs/` | Research, roster, agent brains, evaluation, QA report, deploy guide |
| `.claude/agents/`, `.claude/skills/`, `knowledge/` | The AI agent team: 12 subagents, 19 skills, and official-doc notes per agent. See [CLAUDE.md](CLAUDE.md) |

## Quality, honestly

See [docs/evaluation.md](docs/evaluation.md) and [docs/qa-report.md](docs/qa-report.md).

The dataset's priority labels are synthetic and noisy, so read the urgency numbers with that in mind.

## Data and license

The sample comes from **"Customer Support Tickets" by Tobias Bueck (Softoft)**: https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets.
- License: **CC BY-NC 4.0**, so it is **non-commercial only**.
- The tickets are synthetic and contain no real personal data. See [data/README.md](data/README.md).

**For client work, replace the sample with the client's own exported tickets.** Keep that data local (`data/private/` is git-ignored) and never commit it.

## Links

- Step-by-step guide: https://claude.ai/artifact/K55JqCeSxXULMmzki6yv73
- Every documentation link the project relies on is on the app's **Resources** page (`site/resources.html`).
