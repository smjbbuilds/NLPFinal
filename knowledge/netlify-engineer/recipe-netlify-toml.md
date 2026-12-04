# Recipe: netlify.toml for Client Inbox Triage

Source (fetched 2026-12-04):
- https://docs.netlify.com/build/configure-builds/file-based-configuration/
- https://docs.netlify.com/manage/routing/headers.md
- https://docs.netlify.com/build/caching/caching-overview.md
- https://docs.netlify.com/build/configure-builds/manage-dependencies/
- https://docs.netlify.com/build/environment-variables/overview.md
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy/script-src
  (now served at .../Web/HTTP/Reference/Headers/Content-Security-Policy/script-src)

Originally drafted for the `dist/` layout in `docs/04-netlify-architecture.md`. **The project then chose `site/` (committed) and `scripts/build.py`; see the "Project decision" note at the top of that doc. Replace `dist` with `site` and `build_site.py --out dist` with `build.py` below.** Original note: (publish dir `dist/`,
Pyodide under `/pyodide/v314.0.8/`, NLTK data under `/nltk_data/`, JSON under `/data/`).

## The file

```toml
"$schema" = "https://open-api.netlify.com/netlify.schema.json"

[build]
  # Runs in Bash. NLTK_DATA is exported here (absolute path) because netlify.toml
  # does not expand $VARS in values.
  command = "export NLTK_DATA=\"$PWD/vendor/nltk_data\" && python scripts/build_site.py --out dist"
  publish = "dist"

[build.environment]
  PYTHON_VERSION = "3.12"      # docs only promise "3.x" by default - pin it
  PYTHONHASHSEED = "0"         # deterministic set/dict-of-str iteration in the build
  PIP_DISABLE_PIP_VERSION_CHECK = "1"

# --- Long-lived, versioned runtime assets (path contains the version) ---
[[headers]]
  for = "/pyodide/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
    X-Content-Type-Options = "nosniff"

[[headers]]
  for = "/*.wasm"
  [headers.values]
    Content-Type = "application/wasm"

[[headers]]
  for = "/nltk_data/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

# --- Build outputs that change every deploy: always revalidate ---
[[headers]]
  for = "/data/*"
  [headers.values]
    Cache-Control = "public, max-age=0, must-revalidate"
    Content-Type = "application/json; charset=utf-8"

# --- Site-wide security headers ---
[[headers]]
  for = "/*"
  [headers.values]
    Referrer-Policy = "strict-origin-when-cross-origin"
    X-Content-Type-Options = "nosniff"
    Content-Security-Policy = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
```
No `[[redirects]]` are needed (plain multi-file static site). No `[functions]` (see `functions-cannot-run-python.md`).

## Reasoning, line by line

- **command / publish**: `publish` is relative to base (repo root). `requirements.txt` at repo root is auto-installed with `pip install` *before* `command` runs, so the command only runs our script.
- **NLTK_DATA**: env values in toml are literal strings; a relative `vendor/nltk_data` works only if every process's cwd is the repo root. Exporting `$PWD/...` in the Bash command makes it absolute. Alternative: set `nltk.data.path.insert(0, ...)` inside the script (more robust; do both).
- **PYTHON_VERSION = 3.12**: Netlify default is undocumented (`3.x`). Choose a version for which every pinned wheel (spaCy, its compiled deps, the model) exists - check PyPI file listings before changing it. toml value overrides any UI value.
- **PYTHONHASHSEED**: standard CPython env var (not from Netlify docs); harmless, helps byte-identical JSON. Primary determinism still comes from `sort_keys=True` and explicit sorting.
- **/pyodide/\* immutable**: Netlify's default is `Cache-Control: public, max-age=0, must-revalidate` (browser revalidates every time). Pyodide files are big and versioned in the path, so a 1-year `immutable` cache is safe **only because the URL changes when the version changes**. Same for `/nltk_data/` - bump to `/nltk_data/v2/` if contents change.
- **/\*.wasm Content-Type**: Pyodide uses streaming WebAssembly compilation, which requires `application/wasm`. Setting it explicitly is allowed (`Content-Type` is not in Netlify's ignored-header list). Wildcards: docs show `/*` matching the whole site, so `/*.wasm` covers nested files.
- **/data/\***: JSON is regenerated each deploy; keep `max-age=0, must-revalidate` (Netlify's CDN copy is invalidated automatically on each deploy).
- **CSP**:
  - MDN: "If a page has a CSP header and `'wasm-unsafe-eval'` isn't specified in the `script-src` directive, WebAssembly is blocked from loading and executing." It is narrower than `'unsafe-eval'`; and "If the `'unsafe-eval'` source keyword is used, then this overrides any occurrence of `'wasm-unsafe-eval'`." Browser support: Chrome/Edge 97, Firefox 102, Safari 16.
  - `connect-src 'self'`: Pyodide fetches `pyodide-lock.json`, wheels, stdlib zip, NLTK zips - all same origin.
  - `worker-src 'self'`: the module worker script is same origin.
  - `style-src 'unsafe-inline'`: displaCy output uses inline styles (verify after first build; remove if not needed).
  - `frame-ancestors 'self'` (not `X-Frame-Options: DENY`): if the UI shows `/displacy/<id>.html` in an `<iframe>`, `DENY` would block our own frames.
  - A same-origin-only CSP also proves at runtime that no outside server is used.

## Verify after deploy

```bash
curl -sI https://<site>.netlify.app/pyodide/v314.0.8/pyodide.asm.wasm | grep -iE 'content-type|cache-control'
curl -sI https://<site>.netlify.app/data/tickets.json | grep -i cache-control
curl -sI https://<site>.netlify.app/ | grep -i content-security-policy
```
Then open DevTools console, click "Analyze", and look for CSP violations. Check the deploy summary for rejected header rules (they don't fail the deploy).

## Gotchas

- Headers are global: you cannot give Deploy Previews a different CSP via `[context.*]` (use the `_headers` copy trick).
- Do not set the same header name in two rules that match one path (e.g. `Cache-Control` in both `/*` and `/pyodide/*`); merge behaviour was not documented in the pages read. The recipe keeps `Cache-Control` out of `/*`.
- If a browser still blocks Pyodide, MDN's rule means adding `'unsafe-eval'` silently supersedes `'wasm-unsafe-eval'`; only do it if the console proves it is needed.
- Files > 10 MB are "not well-supported" by Netlify's CDN; `pyodide.asm.wasm` must stay under that (measured ~9.6 MB for v314.0.8 per docs/04).
