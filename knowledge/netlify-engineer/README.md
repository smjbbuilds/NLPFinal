# Netlify engineer knowledge folder

Reference notes for the agent that owns Netlify config and deploys for the
**Client Inbox Triage** static site. All notes were written from official docs
fetched on **2026-12-04** (each note lists the exact URLs it was based on).

## Project in one paragraph

Static site, **no servers**. Netlify's build runs a Python script (NLTK +
spaCy `en_core_web_sm`) over `data/sample_tickets.csv` and writes static JSON
plus displaCy HTML into the publish dir. The browser also loads Pyodide + NLTK
from **self-hosted** `.wasm` / `.whl` / `.zip` files for live analysis.
Nothing Python runs at request time on Netlify.

## Read these before answering

1. `recipe-netlify-toml.md` - the proposed `netlify.toml` for this project, with reasoning.
2. `python-at-build-time.md` - how Netlify picks Python and installs `requirements.txt`.
3. `functions-cannot-run-python.md` - why there is no Python backend option.
4. `netlify-toml.md` - file-based config reference (build, contexts, headers, redirects, precedence).
5. `build-limits.md` - timeouts, concurrency, file limits, credits (only as documented).
6. `deploys-and-cli.md` - Deploy Previews, branch deploys, `netlify build` / `netlify deploy`, deploy logs.

## Key facts (cheat sheet)

| Question | Answer (source note) |
|---|---|
| Build image OS | Ubuntu 24.04 "Noble Numbat" (python-at-build-time.md) |
| Default Python | Docs table says only **`3.x`**; exact minor not published. Always pin `PYTHON_VERSION`. |
| How to pick Python | `PYTHON_VERSION` env var, `runtime.txt` (`x.y`, no trailing newline), or `Pipfile`. `.python-version` is **not** documented by Netlify. |
| Python deps | `requirements.txt` in base dir -> Netlify runs `pip install` automatically before the build command. |
| UI vs `netlify.toml` | `netlify.toml` wins for the same setting; env vars in toml override UI/CLI/API values. |
| Headers/redirects per context? | No - global. Use `_headers` copy trick per context if needed. |
| Python Functions? | No. Functions = TypeScript/JavaScript (+ Go via deprecated Lambda-compat mode). Edge Functions = Deno TS/JS. Netlify Server = Node.js. |
| Build command timeout | 15 min for the build command (official Netlify Support Forum guide, not the docs site). |
| File limits | 54,000 files per directory; files > 10 MB "not well-supported" by CDN. |
| CSP for Pyodide | `script-src 'self' 'wasm-unsafe-eval'` (MDN). |
| Default static cache headers | `Cache-Control: public, max-age=0, must-revalidate` (browser revalidates; CDN caches until next deploy). |

## Doc URL moves noticed (2026-12-04)

- Build docs live under `https://docs.netlify.com/build/configure-builds/...` (old `.../configure-builds/...` paths are legacy).
- CLI get-started now redirects to `https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli/`.
- Functions: `https://docs.netlify.com/build/functions/overview/`; Edge: `https://docs.netlify.com/build/edge-functions/overview/`.
- Headers: `https://docs.netlify.com/manage/routing/headers/`.
- Any docs page has a Markdown twin: append `.md` (e.g. `.../headers.md`). Index: `https://docs.netlify.com/llms.txt`.
- `https://github.com/netlify/build-image` was **archived Jan 25, 2023** (last image: `focal`); it points back to the docs "Available software" page. There is no current public build-image repo.

## Fetch failures / caveats

- Direct `curl` from this sandbox to every docs host returned proxy 403; all pages were fetched through the Firecrawl scraper instead.
- Exact default Python minor version is not stated anywhere official that was found.
- Build timeout is documented only on the official support forum, not docs.netlify.com.
- Pyodide's own CSP guidance was not fetched (out of scope); verify in the browser console.
