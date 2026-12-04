# 04 - Netlify Deployment Architecture (Client Inbox Triage)


> **Project decision (2026-12-04, supersedes the layout in section 4 where they differ).**
> The publish folder is **`site/`**, and it is **committed**, including the generated `site/data/*.json`. That way the site still works if the Python build ever fails.
>
> | Item | Choice |
> |---|---|
> | Build entry point | `scripts/build.py` |
> | Python package | `triage/` (`scoring.py` is the module shared with Pyodide, the role this doc gives `triage_core.py`) |
> | Self-hosted Pyodide | `site/pyodide/` |
> | NLTK data zips | `site/nltk_data/` |
>
> If NLTK or spaCy cannot run on Netlify, the build falls back to the committed JSON and logs a loud warning instead of failing the deploy. The skills `python-build-step`, `triage-data-contract` and `netlify-deploy` hold the exact rules.

Status: research note, verified against live docs on 2026-12-04.
Hard requirement: everything ships on **one Netlify site**. No separate API host, no
third-party runtime servers.

---

## 1. Can / Cannot at a glance

| Question | Answer | Evidence (see Sources) |
|---|---|---|
| Run Python (NLTK + spaCy) **during the build**? | **CAN.** Build image ships Python; `requirements.txt` is auto-installed with `pip install`. | Available software; Manage dependencies |
| Choose the Python version? | **CAN.** `PYTHON_VERSION` env var, `runtime.txt` (`x.y`, no trailing newline), or `Pipfile`. | Manage dependencies |
| Use `.python-version` to pick Python? | **Not documented.** Netlify docs list only the three methods above. Use `PYTHON_VERSION`. | Manage dependencies |
| Write a Python **Netlify Function**? | **CANNOT.** Functions languages are TypeScript, JavaScript and Go only. | Functions get-started (language picker), Functions configuration |
| Python in **Edge Functions**? | **CANNOT.** Edge Functions are TypeScript/JavaScript on a Deno runtime. | Edge Functions overview |
| Python on **Netlify Server**? | **CANNOT.** Netlify Server (Early Access) runs a Node.js entry file (`netlify/server/index.ts/.mts/.js/.mjs`). | Server overview |
| Serve static HTML/CSS/JS/JSON/WASM/wheels? | **CAN.** That is the core product. Per-file guidance: files over 10 MB "are not well-supported by our CDN". 54,000 files per directory max. | Build troubleshooting tips; Deploy overview |
| Set custom headers (cache, MIME) for those files? | **CAN.** `[[headers]]` in `netlify.toml` (or a `_headers` file). | File-based configuration |
| Run Python **in the visitor's browser**? | **CAN, via Pyodide (WebAssembly)** served as static files from the same site. | Pyodide docs |
| Run **NLTK** in Pyodide? | **CAN.** `nltk 3.9.4` is in Pyodide's built-in package list (depends only on `regex`). | Packages built in Pyodide; pyodide-lock.json |
| Run **spaCy** in Pyodide? | **CANNOT (not provided).** spaCy is not in Pyodide's built-in package list; it is compiled (Cython) so `micropip` cannot install the PyPI wheel. | Packages built in Pyodide; Loading packages |
| Need any server-side compute at all for this app? | **No.** Precompute at build time, compute live input in the browser. | This doc |

**Recommendation in one line:** Python runs twice and never on a server: once in the
Netlify build (NLTK + spaCy over the CSV, emit static JSON/HTML) and once in the
browser (Pyodide + NLTK, live scoring). No Functions, no Edge Functions, no Server.

---

## 2. Netlify details (what the docs actually say)

### 2.1 Build image and languages
- "Our current build is based on Ubuntu version 24.04 (also called Noble Numbat)."
- Python row of the languages table: Default version **`3.x`**, available versions "Any
  official Python version", set by "`PYTHON_VERSION`, `Pipfile` file, or `runtime.txt`".
  The docs do **not** publish an exact default minor version, so the project must pin one.
- Node.js default is `24`; Deno `1.x` is also available as a build tool. `pip` and
  `Pipenv` "correspond with the installed Python version."
- "The default Python version is determined by the site's selected build image."

### 2.2 Python dependency install
- pip: a committed `requirements.txt` in the base directory is installed by Netlify
  "by running `pip install`" before the build command runs.
- Pipenv: commit `Pipfile` (+ `Pipfile.lock`); Netlify runs `pipenv install`.
- Use **one** of the two. This project uses `requirements.txt`.
- A Netlify blog post (Oct 2024) shows the pattern
  `environment = { PYTHON_VERSION = "3.13" }` in `[build]`.

### 2.3 `netlify.toml` essentials
- Lives at repo root. `[build]` keys: `base`, `publish`, `command`, `environment`,
  `processing`. The build command "runs in the Bash shell".
- `[build.environment]` declares build env vars (e.g. `PYTHON_VERSION`).
- `[[headers]]` with `for = "/path/*"` and `[headers.values]`. Headers are global (not
  per deploy context).
- Gotcha from troubleshooting tips: do not name your build command `build`.
- Netlify sets `CI=true` during builds; some tools treat warnings as errors under CI.

### 2.4 Build time limit
The current pages read for this note (build overview, troubleshooting tips, error
reference, monitor builds) **do not state a default build timeout value**. Treat build
time as a budget to minimize rather than relying on a specific number; check the deploy
log on the first real build. (Legacy community answers cite ~15 minutes; unverified here.)

### 2.5 Functions (not used, documented for the "why not")
- Languages: TypeScript / JavaScript / Go (the docs' language selector offers exactly
  these three; Go uses the Lambda-compatible API). No Python.
- Defaults (Functions configuration page): memory 1024 MB (configurable 1024-4096 MB),
  synchronous execution limit **60 s**, scheduled **30 s**, background **15 min**,
  buffered request/response payload **6 MB**, streamed response **20 MB**,
  background payload 256 KB. Streaming functions: 60 s / 20 MB.
- A JS function could technically run Pyodide-in-Node, but that is heavy, adds cold
  starts, and brings no benefit over running it in the browser. Not recommended.

### 2.6 Edge Functions (not used)
- "secure runtime based on Deno", authored in TypeScript/JavaScript.
- Limits: code size 20 MB after compression, 512 MB memory per set of deployed edge
  functions, **50 ms CPU per request**, 40 s response header timeout. Far too small for
  NLP model inference.

### 2.7 Netlify Server (not used)
- Early Access, available "on credit-based plans and on Enterprise plans with credits
  enabled". One entry file, Node.js frameworks (Express, Hono, Fastify, Koa).
- On Free and Personal plans a server runs one instance at a time; requests up to 30 min
  (2 h on Pro/Business/Enterprise); 20 s to send response headers; scales to zero after
  5 min idle. Free during Early Access; credit-metered at GA.
- Not Python, and not needed.

### 2.8 Static asset limits relevant to this app
- Files over 10 MB are "not well-supported by our CDN and may fail to upload".
  `pyodide.asm.wasm` is **9,597,892 bytes** (measured from the v314.0.8 npm package):
  under the line, but close. Do not bundle anything bigger into a single file.
- "54,000 files per directory" (Deploy overview); no total file-count limit.
- Drag-and-drop deploys work best under 50 MB total; this app uses Git deploys anyway.

### 2.9 Plans
Only what the docs say: Netlify now has **credit-based plans** alongside **legacy
plans** (metrics pages and build-queue docs branch on this). Netlify Server requires a
credit-based plan. Nothing in this architecture depends on plan tier beyond normal
build minutes/credits and bandwidth.

---

## 3. Pyodide details

### 3.1 Version
- **Current stable: Pyodide 314.0.8** (docs title "Version 314.0.8"; the project moved
  from `0.29.x` to a `314.x` scheme). Its `pyodide-lock.json` reports
  `python: 3.14.2`, `abi_version: 2026_0`, `platform: emscripten_5_0_3`.
- CDN (jsDelivr): `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js`
  (also `pyodide.mjs`). indexURL `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/`.

### 3.2 Package availability
- `nltk 3.9.4` is in "Packages built in Pyodide"; lockfile entry
  `nltk-3.9.4-py3-none-any.whl`, depends on `regex`
  (`regex-2026.3.32-cp314-cp314-pyemscripten_2026_0_wasm32.whl`).
- So `await pyodide.loadPackage("nltk")` works **without micropip** and without PyPI.
- **spaCy is not in the list.** Other notable available packages: `scikit-learn 1.8.0`,
  `numpy 2.4.6`, `pandas 3.0.2`, `regex`. (Useful if a TF-IDF classifier is added later.)
- micropip can install pure-Python wheels from PyPI or arbitrary `.whl` URLs; remote
  hosts must send CORS headers. Avoid it here: PyPI would be an outside server.

### 3.3 Web Worker
- Pyodide "requires a module-type worker because `pyodide.asm.mjs` is an ES module.
  Classic workers using `importScripts()` are not supported."
  Use `new Worker("/js/nlp-worker.mjs", { type: "module" })`.
- The worker cannot touch the DOM; pass text in, JSON out via `postMessage`.

### 3.4 Filesystem for NLTK data
- `pyodide.FS` is an alias to the Emscripten File System API.
- `pyodide.unpackArchive(buffer, format, { extractDir })` unpacks `zip`, `tar`, `gztar`,
  `bztar`, `wheel` into the in-memory FS.
- Plan: fetch `/nltk_data/*.zip` from our own site, then either
  `unpackArchive(buf, "zip", { extractDir: "/nltk_data/sentiment" })` or simply
  `pyodide.FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip", new Uint8Array(buf))`
  (NLTK can read resources inside zips), then `nltk.data.path.insert(0, "/nltk_data")`.
  Never call `nltk.download()` in the browser (it would hit GitHub).

### 3.5 Measured sizes (bytes)
| File | Raw | gzip | Source |
|---|---|---|---|
| `pyodide.asm.wasm` | 9,597,892 | 3,558,189 | npm `pyodide@314.0.8` |
| `python_stdlib.zip` | 2,545,550 | 2,501,846 | npm |
| `pyodide.asm.mjs` | 1,250,259 | 260,900 | npm |
| `pyodide-lock.json` | 119,077 | - | npm |
| `pyodide.mjs` | 17,758 | - | npm |
| `nltk-3.9.4-py3-none-any.whl` | 1,552,087 | (already zip) | PyPI wheel of same version |
| `regex-...wasm32.whl` | not measured (small, compiled) | - | Pyodide full dist only |
| `vader_lexicon.zip` | 90,486 | - | nltk_data |
| `stopwords.zip` | 37,733 | - | nltk_data |
| `punkt_tab.zip` (all languages) | 4,319,076 | - | nltk_data |
| `punkt_tab` English only (repacked) | ~100,000 zipped / 237,757 unzipped | - | measured |
| spaCy `en_core_web_sm-3.8.0` wheel (build only) | 12,806,118 | - | GitHub release |

**First-load estimate in the browser:** about 14 MB raw, roughly 8 MB if the
`.wasm`/`.mjs`/`.json` are served compressed. The npm `pyodide` package (14 files,
13.9 MB unpacked) contains the core but **not** the `nltk`/`regex` wheels; take those two
from the full release tarball `pyodide-314.0.8.tar.bz2` (200+ MB; extract only the two
wheels) so their hashes match `pyodide-lock.json`.

### 3.6 Is jsDelivr an "outside server"?
Yes. jsDelivr is a third-party CDN, and PyPI/GitHub would be too. It is convenient
(browser-cached, zero repo weight) but it breaks the "no outside servers" rule at
runtime and adds a dependency outside Netlify. **Recommendation: self-host** the ~15 MB
of Pyodide + wheels + NLTK data under a versioned path on the Netlify site
(`/pyodide/v314.0.8/`). Pyodide's docs say any static host works if it sets the WASM
MIME type and CORS headers; same-origin hosting removes the CORS question.
Build-time downloads (pip from PyPI, the spaCy model from GitHub) are not runtime
servers. If you want zero network at build too, vendor those files in the repo.

---

## 4. Recommended architecture (validated, with corrections)

The proposed 4-part design is **correct**. Corrections and refinements:
1. Pin `PYTHON_VERSION` (docs only say `3.x`). Use **3.12**: spaCy 3.8.18 publishes
   manylinux wheels for cp310-cp315, so 3.12 is safe for both spaCy and NLTK.
2. Pin `nltk==3.9.4` in the build so build-time and browser scores match Pyodide's NLTK.
3. Load NLTK with `pyodide.loadPackage("nltk")` from the self-hosted indexURL. Do not
   use `micropip` (it would default to PyPI).
4. Put the scoring logic in **one pure-Python module** (`nlp/triage_core.py`, NLTK only)
   used by the build *and* fetched into Pyodide's FS, so the inbox and the live box
   score identically.
5. spaCy features (NER, noun chunks, displaCy) are **build-time only**. The live box
   shows NLTK results (sentiment, urgency keywords, tokens) plus a gazetteer match of
   entities precomputed by spaCy (`entities_gazetteer.json`). Label this clearly in UI.
6. Ship only the English part of `punkt_tab` (about 100 KB instead of 4.3 MB).
7. Load Pyodide **lazily** (on first click of "Analyze"), never on page load.

### 4.1 Directory layout
```
NLPFinal/
├── netlify.toml
├── requirements.txt
├── data/
│   └── sample_tickets.csv
├── nlp/
│   ├── triage_core.py        # pure Python + NLTK; shared by build and browser
│   └── spacy_enrich.py       # build-only: NER, noun chunks, displaCy HTML
├── scripts/
│   ├── make_sample.py        # (exists)
│   ├── build_site.py         # build command entry point
│   └── vendor_assets.py      # run once locally: fetch Pyodide + wheels + nltk_data
├── vendor/                   # committed, ~15 MB
│   ├── pyodide/v314.0.8/     # pyodide.mjs, pyodide.asm.mjs/.wasm, python_stdlib.zip,
│   │                         # pyodide-lock.json, nltk-3.9.4-*.whl, regex-*.whl
│   └── nltk_data/            # sentiment/vader_lexicon.zip, corpora/stopwords.zip,
│                             # tokenizers/punkt_tab.zip (English only)
├── web/                      # hand-written static front end (no framework)
│   ├── index.html
│   ├── css/styles.css
│   └── js/{app.js, nlp-worker.mjs}
└── dist/                     # publish dir, generated by build, gitignored
    ├── index.html, css/, js/
    ├── data/tickets.json, data/summary.json, data/entities_gazetteer.json
    ├── displacy/<ticket_id>.html
    ├── py/triage_core.py
    ├── nltk_data/...
    └── pyodide/v314.0.8/...
```

### 4.2 Example `netlify.toml`
```toml
"$schema" = "https://open-api.netlify.com/netlify.schema.json"

[build]
  command = "python scripts/build_site.py"
  publish = "dist"

[build.environment]
  PYTHON_VERSION = "3.12"
  # NLTK in the build reads the same vendored data as the browser
  NLTK_DATA = "vendor/nltk_data"

# Versioned, immutable runtime assets: cache for a year
[[headers]]
  for = "/pyodide/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
    X-Content-Type-Options = "nosniff"

[[headers]]
  for = "/pyodide/*.wasm"
  [headers.values]
    Content-Type = "application/wasm"

[[headers]]
  for = "/*.mjs"
  [headers.values]
    Content-Type = "text/javascript; charset=utf-8"

[[headers]]
  for = "/pyodide/*.whl"
  [headers.values]
    Content-Type = "application/zip"

[[headers]]
  for = "/nltk_data/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

# Data regenerated every deploy: always revalidate
[[headers]]
  for = "/data/*"
  [headers.values]
    Cache-Control = "public, max-age=0, must-revalidate"
    Content-Type = "application/json; charset=utf-8"

[[headers]]
  for = "/*"
  [headers.values]
    X-Frame-Options = "DENY"
    Referrer-Policy = "strict-origin-when-cross-origin"
    # Same-origin only: proves nothing is loaded from an outside server
    Content-Security-Policy = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'"
```
Notes: if `nltk_data` paths ever change, bump the folder name (e.g. `/nltk_data/v1/`)
because of the `immutable` header. Test the CSP in Chrome, Firefox and Safari: Pyodide
needs WebAssembly compilation (`'wasm-unsafe-eval'`) and may need `'unsafe-eval'` in
some browsers; loosen only if the console shows a CSP violation.

### 4.3 `requirements.txt` sketch (build-time only)
```
nltk==3.9.4                # match Pyodide's built-in nltk
spacy>=3.8,<3.9
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
# optional
# scikit-learn==1.8.0      # also available in Pyodide if a classifier goes live
```
Netlify installs this automatically before running the build command. The spaCy model
URL is a build-time download (12.8 MB) from GitHub. To avoid that, commit the wheel to
`vendor/` and reference it with a relative path.

### 4.4 Build script responsibilities (`scripts/build_site.py`)
1. Copy `web/` to `dist/`; copy `vendor/pyodide/` and `vendor/nltk_data/` into `dist/`;
   copy `nlp/triage_core.py` to `dist/py/`.
2. Read `data/sample_tickets.csv`; for each ticket run `triage_core.score(text)` (VADER
   compound, urgency lexicon hits, category keywords, tokens/stopword-filtered
   keywords) and `spacy_enrich.enrich(text)` (entities, noun chunks).
3. Write `dist/data/tickets.json` (one record per ticket with scores, priority,
   category, entities) and `dist/data/summary.json` (counts per category/priority).
4. Optionally write `dist/displacy/<id>.html` via `displacy.render(doc, style="ent",
   page=True)`, or embed the `page=False` HTML string in `tickets.json`.
5. Write `dist/data/entities_gazetteer.json` (unique ORG/PERSON/PRODUCT strings) for
   the live box.
6. Exit non-zero on any error so the deploy fails loudly.

### 4.5 Browser worker sketch (`web/js/nlp-worker.mjs`)
```js
import { loadPyodide } from "/pyodide/v314.0.8/pyodide.mjs";

const ready = (async () => {
  const py = await loadPyodide({ indexURL: "/pyodide/v314.0.8/" });
  await py.loadPackage("nltk");                 // nltk + regex, same origin
  for (const [dir, file] of [["sentiment", "vader_lexicon.zip"],
                             ["corpora", "stopwords.zip"],
                             ["tokenizers", "punkt_tab.zip"]]) {
    const buf = await (await fetch(`/nltk_data/${dir}/${file}`)).arrayBuffer();
    py.unpackArchive(buf, "zip", { extractDir: `/nltk_data/${dir}` });
  }
  const src = await (await fetch("/py/triage_core.py")).text();
  py.FS.writeFile("/home/pyodide/triage_core.py", src);
  py.runPython(`import nltk; nltk.data.path.insert(0, "/nltk_data")`);
  return py;
})();

self.onmessage = async ({ data: { id, text } }) => {
  try {
    const py = await ready;
    py.globals.set("msg", text);
    const json = py.runPython(`import json, triage_core; json.dumps(triage_core.score(msg))`);
    self.postMessage({ id, result: JSON.parse(json) });
  } catch (e) {
    self.postMessage({ id, error: String(e) });
  }
};
```
Main thread: `new Worker("/js/nlp-worker.mjs", { type: "module" })`, created on first
"Analyze" click, with a visible "Loading Python (about 8 MB, first time only)" state.

### 4.6 Data flow
```mermaid
flowchart LR
  subgraph Git["Git repo"]
    CSV[data/sample_tickets.csv]
    CORE[nlp/triage_core.py]
    SPA[nlp/spacy_enrich.py]
    WEB[web/ HTML CSS JS]
    VEN[vendor/ Pyodide + wheels + nltk_data]
  end
  subgraph Build["Netlify build (Ubuntu 24.04, Python 3.12)"]
    PIP[pip install -r requirements.txt]
    BS[scripts/build_site.py]
  end
  subgraph CDN["Netlify CDN: static files only (dist/)"]
    JSON[data/*.json + displacy/*.html]
    STATIC[index.html, js, css]
    PYO[pyodide/v314.0.8/*, nltk_data/*, py/triage_core.py]
  end
  subgraph Browser["Visitor's browser"]
    UI[Inbox UI - plain JS]
    WK[Web Worker: Pyodide + NLTK]
  end
  CSV --> BS
  CORE --> BS
  SPA --> BS
  PIP --> BS
  WEB --> BS
  VEN --> BS
  BS --> JSON
  BS --> STATIC
  BS --> PYO
  STATIC --> UI
  JSON -->|fetch| UI
  UI -->|"Analyze" text| WK
  PYO -->|lazy fetch, same origin| WK
  WK -->|scores JSON| UI
```

### 4.7 What runs where
| Layer | Runs | Technology | Notes |
|---|---|---|---|
| Build-time Python | Netlify build VM, once per deploy | Python 3.12, NLTK 3.9.4, spaCy 3.8 + `en_core_web_sm` | Full NLP: tokenization, VADER, NER, noun chunks, displaCy, aggregates |
| Browser JS | Main thread | Plain HTML/CSS/JS | Renders inbox from JSON; filters, sorting, detail view, displaCy embeds |
| Browser Pyodide | Module Web Worker, on demand | Pyodide 314.0.8 (CPython 3.14.2), NLTK 3.9.4 | Live scoring of user text with the same `triage_core.py`; no spaCy |
| Netlify Functions | **Not used** | (JS/TS/Go only) | No Python support; not needed |
| Edge Functions / Netlify Server | **Not used** | (Deno JS/TS; Node.js) | Not Python; not needed |

---

## 5. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Build time: `pip install spacy` + 12.8 MB model download on every build | Slower deploys; build minutes/credits | Keep deps minimal; vendor the model wheel; only `en_core_web_sm`; `ignore` builds when only docs change |
| Default Python is just `3.x` | A future image default could break spaCy wheels | Pin `PYTHON_VERSION = "3.12"` |
| Build vs browser drift (CPython 3.12 vs 3.14, NLTK versions) | Inbox score differs from live box | Pin `nltk==3.9.4`; single shared `triage_core.py`; unit test that rescoring sample tickets in Pyodide matches `tickets.json` |
| Pyodide first load ~14 MB raw (~8 MB compressed) | 3-10 s on good Wi-Fi, much longer on 4G; data cost | Lazy-load on click; progress UI; immutable caching so repeat visits are instant; inbox works with zero Pyodide |
| Mobile memory/CPU (wasm heap + stdlib + NLTK) | Possible tab reloads on low-end phones, slow init | Worker keeps UI responsive; trim `punkt_tab` to English; offer a JS-only fallback (keyword + precomputed lexicon) if the worker errors or `navigator.deviceMemory` is low |
| `pyodide.asm.wasm` at 9.6 MB near the 10 MB "not well-supported" line | Upload/CDN issues if it grows | Pin the version; check sizes when upgrading |
| Wheel hash mismatch if `nltk` wheel taken from PyPI instead of Pyodide dist | `loadPackage` integrity failure | Extract both wheels from `pyodide-314.0.8.tar.bz2` |
| CSP blocks WebAssembly | Live box fails silently | Test CSP in all target browsers; surface worker errors in UI |
| spaCy unavailable in browser | Live box lacks true NER | Gazetteer from build-time NER; state the limitation in UI and report |
| Real client emails in a public repo/site | Privacy breach | Only synthetic/anonymized data in `data/`; live box never sends text anywhere (verifiable via CSP `connect-src 'self'`) |

---

## 6. Sources (fetched 2026-12-04)

Netlify docs:
- https://docs.netlify.com/build/configure-builds/file-based-configuration/
- https://docs.netlify.com/build/configure-builds/available-software-at-build-time/
- https://docs.netlify.com/build/configure-builds/manage-dependencies/
- https://docs.netlify.com/build/configure-builds/overview/
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips/
- https://docs.netlify.com/build/functions/overview/
- https://docs.netlify.com/build/functions/get-started/
- https://docs.netlify.com/build/functions/configuration/
- https://docs.netlify.com/build/functions/api/
- https://docs.netlify.com/build/edge-functions/overview/
- https://docs.netlify.com/build/edge-functions/limits/
- https://docs.netlify.com/build/server/
- https://docs.netlify.com/build/server/limits/
- https://docs.netlify.com/resources/troubleshooting/error-reference/
- https://docs.netlify.com/manage/monitoring/monitor-builds/ (summary only)
- https://docs.netlify.com/deploy/deploy-overview/ (search excerpt: 54,000 files per directory)
- https://www.netlify.com/blog/announcing-configurable-python-versions-in-netlify-builds/

Pyodide docs:
- https://pyodide.org/en/stable/usage/quickstart.html
- https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- https://pyodide.org/en/stable/usage/loading-packages.html
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- https://pyodide.org/en/stable/usage/webworker.html
- https://pyodide.org/en/stable/usage/api/js-api.html (`pyodide.FS`, `unpackArchive`, `indexURL`, `lockFileURL`)

Measured artifacts (sizes in section 3.5):
- npm `pyodide@314.0.8` tarball (https://registry.npmjs.org/pyodide/-/pyodide-314.0.8.tgz), including its `pyodide-lock.json`
- PyPI `nltk-3.9.4-py3-none-any.whl`; PyPI JSON for `spacy 3.8.18` (wheel tags, `requires_python <3.16,>=3.10`)
- https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/ (`vader_lexicon`, `stopwords`, `punkt_tab` zips)
- https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl (Content-Length)
