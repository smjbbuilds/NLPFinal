# Pyodide engineer knowledge folder

Reference notes for the agent that owns the in-browser "Analyze your own message" feature of the
**Client Inbox Triage** static site: Pyodide (CPython compiled to WebAssembly) running NLTK (VADER
sentiment, tokenizing, stopwords, urgency keywords) inside a **module Web Worker**, with every file
self-hosted on Netlify. No servers, no Python at request time. All notes were written from official
docs fetched on **2026-12-04**; each lists the exact URLs read. Code marked "verified" was run.

## Read these before answering

1. `recipe-nltk-worker.md` - the tested worker.mjs + analyze.py + main.js core and what was verified.
2. `filesystem-and-nltk-data.md` - `pyodide.FS`, `unpackArchive`, where each NLTK zip goes; **VADER must stay zipped**.
3. `web-worker.md` - module-worker rule, the official example, our message protocol, error handling.
4. `loading-packages.md` - `loadPackage("nltk")` vs micropip, the lock file, nltk 3.9.4 + regex.
5. `downloading-and-deploying.md` - CDN vs self-hosting, exact files and sizes, MIME/serving rules.
6. `getting-started.md` - version, CDN URLs, `loadPyodide` options, runPython(Async), globals, toPy/toJs.

## Key facts (cheat sheet)

| Question | Answer |
|---|---|
| Current Pyodide | **314.0.8** (Python 3.14.2, Emscripten 5.0.3, ABI 2026_0). Numbering jumped from 0.29.x to 314.x. |
| CDN | `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` (indexURL `.../v314.0.8/full/`) |
| Worker type | **Module worker only**: `new Worker(url, { type: "module" })`; import `pyodide.mjs`. |
| nltk available? | Yes, built in: `nltk 3.9.4`, depends only on `regex 2026.3.32`. Use `pyodide.loadPackage("nltk")`. |
| spaCy in browser? | No (not in the package list); spaCy stays at build time. |
| Files to self-host | `pyodide.mjs`, `pyodide.asm.mjs`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`, nltk + regex wheels = ~15.0 MB raw (~7.8 MB gzip) |
| NLTK data | `vader_lexicon.zip` (keep zipped) -> `/nltk_data/sentiment/`; stopwords -> `/nltk_data/corpora/`; English-only punkt_tab -> `/nltk_data/tokenizers/`; 231 KB total |
| Boot time | ~3 s to first answer from localhost in headless Chrome (network time on real links not measured) |
| Dict results | `toJs({dict_converter: Object.fromEntries})` then `proxy.destroy()` |

## Rules of thumb

- One long-lived worker; boot lazily (on focus of the analyze box), report stages to a live region.
- Never put user text into Python source; pass it as an argument to a pre-defined function.
- Check `res.ok` on every fetch before unpacking; send a `fatal` message and reject pending requests.
- Pin every asset to one Pyodide release; copy wheels byte-for-byte (integrity check is on by default).
- Never call `nltk.download()` in the browser; set `nltk.data.path[:] = ["/nltk_data"]`.

## Related notes in other folders

- `../frontend-engineer/` - UI, live regions, safe rendering, loading states.
- `../nltk-expert/vader.md`, `../nltk-expert/data-downloads.md` - NLTK API and data details.
- `../netlify-engineer/netlify-toml.md` - headers (MIME, caching) for `.wasm` / `.mjs`.
- `../../docs/04-netlify-architecture.md` - overall architecture (note: its "unpack VADER" option needs
  an explicit `lexicon_file`; see filesystem-and-nltk-data.md).
