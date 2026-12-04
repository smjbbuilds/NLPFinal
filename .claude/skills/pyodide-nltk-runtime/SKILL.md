---
name: pyodide-nltk-runtime
description: Run NLTK live in the browser with self-hosted Pyodide in a Web Worker - loadPackage("nltk"), unpack nltk_data zips into the virtual file system, load the shared scoring module and lexicon, and answer postMessage requests. Use when building, debugging or deploying the "Analyze your own message" box.
---

# NLTK in the browser with Pyodide

Reference: `knowledge/pyodide-engineer/`. Docs: https://pyodide.org/en/stable/usage/webworker.html

## Facts
- Pyodide **314.0.8** ships **nltk 3.9.4** as a built-in package (dependency: `regex`). spaCy is **not** available in Pyodide.

## Self-hosting
- Put the Pyodide files under `site/pyodide/`: `pyodide.mjs`, `pyodide.asm.mjs`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`, plus the `nltk` and `regex` wheels from the same release.
- Do **not** load from jsDelivr. That is an outside server.

## Worker (`site/js/nltk-worker.js`)
1. Call `loadPyodide({indexURL: "/pyodide/"})`, then `await pyodide.loadPackage("nltk")`.
2. **NLTK data:**
   - Fetch `/nltk_data/stopwords.zip` and `/nltk_data/punkt_tab.zip` (English only) and unpack each with `pyodide.unpackArchive(buf, "zip", {extractDir: "/nltk_data/<category>"})`.
   - **Write `vader_lexicon.zip` as-is** to `/nltk_data/sentiment/vader_lexicon.zip` with `pyodide.FS.writeFile`. NLTK loads the lexicon from inside the zip, and an unpacked lexicon raises `LookupError`.
   - Set `nltk.data.path = ["/nltk_data"]`.
3. Fetch `/py/triage/scoring.py` and `/data/lexicon.json`, write them into the file system, and import them. This is the **same module** the build uses.
4. Message protocol:
   - `{type: "analyze", id, text}` → `{type: "result", id, nltk: {...}, both: {...}}`
   - `{type: "status", stage}` during boot, for the loading UI
   - `{type: "error", message}` on failure
- Pyodide refuses to run in a classic worker. Use a module worker (`new Worker(url, {type: "module"})`) and `pyodide.mjs`/`pyodide.asm.mjs`.
- Convert results with `result.toJs({dict_converter: Object.fromEntries})`.
- Load Pyodide only on first use, and show progress: the first load is about 8 MB compressed.
- The user's text never leaves the browser. No `fetch` carries message text.
