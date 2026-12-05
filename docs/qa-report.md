# QA report: Client Inbox Triage

Tester: Tess (`qa-engineer`). Date: 2026-12-05. Real build data was present (`site/data/tickets.json`: 300 tickets, no `mock` flag, generated 2026-12-05T00:00:29Z).

## What was tested
| Area | File | Kind |
|---|---|---|
| NLTK scoring, spaCy analysis, build pipeline | `tests/test_nltk_scoring.py`, `test_spacy_analysis.py`, `test_build.py` | fast |
| Privacy (static) | `tests/test_privacy.py` (12 tests) | fast |
| Browser, live Pyodide, parity | `tests/test_pyodide_worker.py` (slow) | slow |
| Full site journey under the real CSP | `tests/test_e2e_site.py` (15 tests, slow) | slow |
| Team files | `scripts/check_team.py` | script |

`test_e2e_site.py` serves `site/` with `scripts/serve_site.py` (netlify.toml headers incl. CSP) on a free port. One shared browser journey (load, open first ticket, run Analyze, a deliberate `fetch('https://example.com')`) records requests, console messages, page errors and response headers. Checks: inbox count equals tickets.json and is sorted by score desc (first row critical/high); NLTK / spaCy / NLTK + spaCy badges and legend; Insights SVGs have `role=img` and a non-empty accessible name; ticket detail shows the displaCy iframe; Analyze returns critical/high and negative compound within 120 s; no request to any host except 127.0.0.1/localhost, and Pyodide was actually requested; CSP header served and an outside `fetch` is BLOCKED; no console errors, no CSP violations, no pageerrors; "mock data" notice hidden (auto-skips with a message if data is mock); Resources linked from header and footer on both pages and lists the GitHub repo, the claude.ai guide, nltk.org, spacy.io, pyodide.org, docs.netlify.com; About names "SMJB Implementation Group" and "Sade Bobb"; no horizontal overflow at 375 px (index with a ticket open, and resources).

`test_privacy.py`: no `sendBeacon`/XHR/WebSocket/EventSource in `site/js`; every `fetch(` is same-origin; no http(s) URLs in JS or CSS (the SVG namespace is exempt); no outside `src`/`href` loads in HTML; every outside URL in HTML is an `<a href>`; Resources has the repo and guide links; netlify.toml CSP has `default-src 'self'`, `connect-src 'self'`, no hosts, wildcards or `'unsafe-eval'`, plus `no-referrer`; no email addresses or phone numbers in `data/*.csv|json` and `site/data/*.json`; `data/private` is gitignored.

## Commands and real results (final run)
```
$ .venv/bin/python -m pytest -q
82 passed in 16.72s
$ .venv/bin/python -m pytest -q -m "not slow"
65 passed, 17 deselected in 1.50s
$ .venv/bin/python -m pytest -q -m slow
17 passed, 65 deselected in 15.43s
$ .venv/bin/python scripts/check_team.py
12 agents, 19 skills, 0 errors
```
First Analyze run (cold Pyodide, localhost) takes a few seconds, far below the 120 s limit. Result for the test message: Critical, score 64, compound -0.260.

### Failures seen during the session (not hidden)
1. First e2e run: `test_no_console_errors_or_csp_violations` FAILED (14 other e2e tests passed): "Executing inline event handler violates ... script-src 'self' 'wasm-unsafe-eval'". Defect D1 below. It passed on later runs once the frontend removed the inline handler.
2. One full run showed `tests/test_pyodide_worker.py::test_parity_with_cpython` FAILED while other agents were rebuilding files; it passed on the next three runs (82 passed twice, 17 slow passed). Probable cause: `site/py/triage/*` and `triage/*` were mid-change. Not reproduced, so recorded as a transient/flaky observation. If it recurs, check that `site/py/triage` matches `triage/` after each build.

## Defects
| # | Sev | Owner | Status | Description and steps |
|---|---|---|---|---|
| D1 | Medium | frontend-engineer | Fixed (inline `onsubmit` removed, `submit` listener added) | `index.html` had `<form ... onsubmit="return false">`. The CSP blocks inline handlers, so pressing Enter in the Search box submitted the form: URL became `index.html?` and the page reloaded, losing filters. Repro (at the time): serve with `scripts/serve_site.py`, type in Search, press Enter, watch console. Caught by the e2e test only because the real CSP was applied. |
| D2 | Low | frontend-engineer | Open | `<progress id="a-progress" hidden>`: `site/css/app.css` line 81 sets `progress{display:block}`, which overrides the `hidden` attribute. An empty indeterminate bar shows under the Analyze status always, and stays after "Done". See `docs/screenshots/analyze-desktop.png`. Fix: `progress[hidden]{display:none}`. |
| D3 | Low (UX) | frontend-engineer | Open | At 375 px the ticket detail panel sits below the whole 300-item queue (`.queue{max-height:none}`), about 45,000 px down. Clicking a ticket scrolls there (focus), but there is no "back to list" link, and in my first mobile screenshot the viewport landed on an apparently blank area (scrollY 40816, detail top 4642 px below the viewport) until I scrolled. Suggest a "Back to list" link or a capped queue height on mobile. |
| D4 | Low (wording) | dataviz-engineer | Open | "Top issues" bars show count x mean priority (values like 2030) with the unit only in the caption; the axis has no unit. Readers may take 2030 as a ticket count (the sample has 300 tickets). |
| D5 | Info | nltk-expert / nlp-evaluator | Observation | Only 8 of 300 tickets are "critical" and 81 "high"; the Analyze test message scores 64 (critical) while the first inbox ticket scores 75. Band thresholds are plausible but `label_priority` agreement is the evaluator's remit. Several sample tickets show "No entities found" (e.g. TCK-0023), which is correct for that text. |
| D6 | Info | frontend-engineer | Observation | The displaCy iframe has a fixed height, so long messages scroll inside it (text is cut mid-line in screenshots). Acceptable, but not obvious. |

No outside requests, no console errors, no CSP violations (after D1), no horizontal overflow at 375 px, no analytics. The deliberate `fetch('https://example.com/')` is blocked by `connect-src 'self'`.

## Screenshots (`docs/screenshots/`, 2x, each under 400 KB)
`inbox-desktop.png` (legend, filters, ranked queue), `analyze-desktop.png` (result for the urgent message; note the stray progress bar, D2), `insights-desktop.png` (charts with provenance tags), `detail-mobile.png` (ticket detail at 375 px), `resources-mobile.png`. I looked at all of them. Layout is clean, badges are readable, band colours are distinct. Defects found visually: D2, D3, D4, D6.

## Not testable locally
- A real Netlify deploy: the header rules were tested only through `scripts/serve_site.py`, which re-implements Netlify's glob matching. Verify on a deploy preview with `curl -sI https://<site>/ | grep -i content-security-policy` (also for a `.js` and `.wasm` URL) and the cache headers.
- Netlify's own build (Python 3.12 install, `requirements.txt`, build time and the fallback to committed JSON).
- Firefox and Safari (only headless Chromium was run; Safari's handling of module workers and wasm is unverified).
- Real-device touch and screen-reader behaviour; only roles and accessible names were checked.
- Pyodide first-load time on a slow network (localhost only; about 8 MB download).

## Final orchestrator run (2026-12-05, after all peer-review fixes)

Run by the orchestrator on the final tree. These are the commands and their real output:

```
$ .venv/bin/python scripts/build.py
INFO built 300 tickets in 3.7s; bands {'critical': 8, 'high': 80, 'medium': 65, 'low': 147}
$ .venv/bin/python scripts/build.py --check
OK: committed JSON is valid
$ .venv/bin/python -m pytest -q -m "not slow"
81 passed, 17 deselected in 1.61s
$ .venv/bin/python -m pytest -q -m slow        # Playwright e2e under the real CSP + Pyodide parity
17 passed, 81 deselected in 14.09s
$ .venv/bin/python scripts/check_team.py
12 agents, 19 skills, 0 errors
```

Defect status after the fixes:

| Defect | Status | Fix |
|---|---|---|
| D1 | Fixed | The inline `onsubmit` handler is replaced by a submit listener. |
| D2 | Fixed | `progress[hidden]{display:none}` in `app.css`. |
| D3 | Fixed | On a 760px-wide or smaller screen, opening a ticket scrolls its detail into view. A "← Back to list" button returns to the queue. |
| D4 | Fixed | The "Top issues" bars show ticket counts. The order stays priority-weighted (count × mean priority), and the caption says so. |

Open items:
- The parity test failed once while other agents were editing files mid-run. It has passed on every run since, including this one.
- Still not tested: a real Netlify deploy, Firefox and Safari, screen readers, and slow networks.
