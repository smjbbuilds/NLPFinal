# Downloading and deploying Pyodide (CDN vs self-hosting on Netlify)

Source (fetched 2026-12-04):
- https://pyodide.org/en/stable/usage/downloading-and-deploying.html
- https://github.com/pyodide/pyodide/releases/download/314.0.8/pyodide-314.0.8.tar.bz2 (downloaded, inspected)
- https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker (module worker MIME rule)

Sizes below are **measured** from the 314.0.8 release tarball / npm package on 2026-12-04.

## Option A: jsDelivr CDN

| channel | indexURL | Comments (docs) |
|---|---|---|
| Latest release | `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` | "Recommended, cached by the browser" |
| Dev (`main`) | `https://cdn.jsdelivr.net/pyodide/dev/full/` | "no browser caching, should only be used for testing" |

Variants: `<version>/full/` (default) and `<version>/debug/` ("unminified `pyodide.asm.mjs`").
Zero hosting work, but every visitor contacts a third party (relevant to our "no tracking" goal).

## Option B: self-host (recommended for this project)

- GitHub releases: `pyodide-314.0.8.tar.bz2` = full distribution "including all vendored packages"
  ("200+ megabytes"; measured 337,497,951 bytes compressed, 364 MB extracted).
- `pyodide-core-314.0.8.tar.bz2` = "minimal set of files needed to start Pyodide" - "the same set of files
  that are installed if you use `npm install pyodide`".
- "You will need to serve these files yourself." Do NOT deploy the whole 364 MB folder; copy only what we use.

### Files in pyodide-core (docs table, with measured sizes)

| File | Docs description | Bytes | gzip -9 |
|---|---|---|---|
| `pyodide.mjs` | "small JS loader shim which exports loadPyodide" | 17,758 | 7,116 |
| `pyodide.js` | "Legacy support... Prefer pyodide.mjs." (not needed in a worker) | 18,726 | - |
| `pyodide.asm.mjs` | "JavaScript half of the main binary" (Emscripten output) | 1,250,259 | 260,715 |
| `pyodide.asm.wasm` | "WebAssembly half of the main binary" | 9,597,892 | 3,542,444 |
| `python_stdlib.zip` | Python standard library, mounted and imported via ZipImporter | 2,545,550 | 2,501,761 |
| `pyodide-lock.json` | "Lockfile for Python packages... Necessary in all cases." | 119,077 | 26,457 |
| `package.json`, `python`, `python_cli_entry.mjs` | Node/CLI helpers - not needed on the website | - | - |

Plus, from the full release, only the wheels we load:

| Wheel (from full tarball) | Bytes |
|---|---|
| `nltk-3.9.4-py3-none-any.whl` | 1,244,614 |
| `regex-2026.3.32-cp314-cp314-pyemscripten_2026_0_wasm32.whl` | 203,281 |

Minimal self-hosted set for our analyzer = **14,978,431 bytes (~15.0 MB)** before compression,
~7.8 MB if served gzip-compressed. Add NLTK data zips (~231 KB, see filesystem-and-nltk-data.md).

Note: the brief mentioned `pyodide.asm.js` - in 314.x the file is **`pyodide.asm.mjs`** (ES module).

### Suggested layout (PROJECT-SPECIFIC)

```text
site/
  worker.mjs
  pyodide/   pyodide.mjs  pyodide.asm.mjs  pyodide.asm.wasm  python_stdlib.zip
             pyodide-lock.json  nltk-3.9.4-py3-none-any.whl  regex-2026.3.32-...wasm32.whl
  nltk_data/ vader_lexicon.zip  stopwords.zip  punkt_tab.zip (english only)
```
`loadPyodide()` with no `indexURL` resolves everything relative to `pyodide.mjs`; wheels are
resolved relative to the lock file (`packageBaseUrl` default). This exact layout was served with
`python -m http.server` and worked in headless Chrome **(verified)**.

## Serving requirements

- Docs: "Any service that hosts static files and that correctly sets the WASM MIME type and CORS
  headers will work. For instance, you can use GitHub Pages or similar services."
- WASM MIME is `application/wasm`; the loader uses `WebAssembly.instantiateStreaming` when it gets a
  fetch Response (seen in `pyodide.mjs`), which requires that type.
- Module workers "Must be served with the media type `Content-Type: text/javascript`" (MDN). That covers
  `worker.mjs`, `pyodide.mjs`, `pyodide.asm.mjs`.
- CORS only matters if assets come from another origin (e.g. the CDN). Same-origin self-hosting avoids it.
- Local testing: "`python -m http.server` from the Pyodide distribution folder" (Python maps `.mjs` ->
  `text/javascript`, `.wasm` -> `application/wasm` **(verified)**).
- Emscripten deployment docs are linked for "optimizing the size and load time".

## Gotchas

- Netlify MIME/compression behavior for `.wasm`/`.mjs` was not checked against Netlify docs here; after
  deploy run `curl -sI https://<site>/pyodide/pyodide.asm.wasm` and confirm `content-type: application/wasm`.
  If wrong, add a `[[headers]]` rule (see `knowledge/netlify-engineer/netlify-toml.md`).
- `loadPackage` checks wheel integrity by default (`checkIntegrity: true`, sha256 from the lock file):
  copy wheels byte-for-byte from the same release; never rebuild or recompress them.
- Keep all files from ONE release; mixing versions fails the API version check.
- `python_stdlib.zip` is already compressed: gzip barely helps (2.55 MB -> 2.50 MB).
- Version-pin the folder (e.g. `pyodide/314.0.8/`) and set long cache headers; bump the path on upgrade.
- The dev CDN channel is uncached and changes per commit - never use it in production.
