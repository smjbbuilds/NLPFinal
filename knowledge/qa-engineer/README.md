# QA engineer knowledge folder: Client Inbox Triage

Reference notes for the agent that writes and reviews tests for the static Netlify app. At build time the app runs NLTK (VADER frustration, urgency keywords, FreqDist, collocations) and spaCy (NER, an EntityRuler for ticket/order IDs, noun chunks) over `data/sample_tickets.csv` (300 rows; `priority` low/medium/high is weak ground truth). In the browser it runs NLTK under Pyodide for the "Analyze your own message" box.

Docs were fetched on **2026-12-04** from the official sites. The container's proxy blocks direct `curl`/WebFetch to most doc hosts, so pages were read through the Firecrawl scraper, at the same URLs. Facts marked **[VERIFIED]** were checked by running code locally: spaCy 3.8.18, en_core_web_sm 3.8.0, NLTK 3.10.4, vaderSentiment, scikit-learn, SciPy and pandas from PyPI.

## Read these before answering
1. **nlp-test-cases.md**: the concrete test list. Read it first for any test-writing task. It says which expectations are doc-derived, which are verified, and which are project choices.
2. **evaluation-metrics.md**: before reporting any number that compares the urgency score with `priority`.
3. **privacy-checks.md**: before touching the network, CSP, analytics or the "Analyze your own message" feature.
4. **pytest.md** and **playwright-python.md**: API details when writing the actual test code.

## Index
| File | What it covers |
|---|---|
| [pytest.md](pytest.md) | Discovery rules, session-scoped fixtures (load spaCy and VADER once), parametrize, `approx` tolerances, `tmp_path`/`tmp_path_factory`, markers, skip/xfail, pytest 9 config files |
| [playwright-python.md](playwright-python.md) | pytest-playwright setup, serving `dist/` with `python -m http.server`, locators and strictness, auto-retrying `expect` (5 s default), waiting for the Pyodide worker, `page.on("request")` and `page.route` for the no-external-requests test |
| [evaluation-metrics.md](evaluation-metrics.md) | Confusion matrix, P/R/F1 (macro vs weighted), classification_report, Spearman ρ plus a permutation p-value (n < 500), quadratic-weighted kappa, binning a continuous score into ordinal classes |
| [nlp-test-cases.md](nlp-test-cases.md) | VADER sanity, caps and "!!!", negation, urgency keywords, EntityRuler patterns for `#48213` / `TKT-10293` / `ORD-99812`, MONEY/DATE, build-vs-browser parity, JSON schema, PII leakage |
| [privacy-checks.md](privacy-checks.md) | CSP directives that matter for Pyodide (`connect-src`, `worker-src`, `'wasm-unsafe-eval'`), Netlify `_headers` / `netlify.toml`, static and runtime checks for third-party requests and storage |

## Key facts that are easy to get wrong
- spaCy splits `#48213` into `#` + `48213`, but keeps `TKT-10293` and `ORD-99812` as single tokens. Write the patterns accordingly. **[VERIFIED]**
- en_core_web_sm 3.8.0 tags `"1,200"` (without `$`) as MONEY in "charged $1,200". **[VERIFIED]**
- Playwright assertions time out after 5 s by default, while a cold Pyodide load can take far longer. Pass an explicit `timeout=` on the first result.
- `scipy.stats.spearmanr` p-values are "only accurate for very large samples (>500 observations)". Our n = 300, so use a permutation test.
- sklearn's own guide says Cohen's kappa is meant for comparing human annotators, not a classifier against ground truth.
- A local `http.server` sends no CSP header, so CSP must be tested against a Netlify deploy preview or injected in the test.
- `nltk.download()` refuses to go through a proxy in NLTK 3.10.4 unless `NLTK_ALLOW_PROXIED_URLOPEN=1`. Vendor the vader lexicon instead. **[VERIFIED]**

## Fetch log (failures and workarounds)
- docs.pytest.org, playwright.dev, scikit-learn.org, docs.scipy.org, developer.mozilla.org, docs.netlify.com, docs.python.org: direct fetch was blocked by the proxy (CONNECT 403 / DNS refusal). All were read via Firecrawl (HTTP 200).
- https://github.com/cjhutto/vaderSentiment returned 403 to curl. The README was read from raw.githubusercontent.com instead (same file).
- https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP redirects to `/Web/HTTP/Guides/CSP`. Both that page and the header reference page were read.
