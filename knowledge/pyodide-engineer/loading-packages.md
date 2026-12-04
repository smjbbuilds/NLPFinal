# Loading packages in Pyodide (loadPackage, micropip, lock file, nltk)

Source (fetched 2026-12-04):
- https://pyodide.org/en/stable/usage/loading-packages.html
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- https://micropip.pyodide.org/en/stable/ and https://micropip.pyodide.org/en/stable/project/api.html
- https://pyodide.org/en/stable/usage/api/js-api.html (loadPackage, loadPackagesFromImports)
- `pyodide-lock.json` from the 314.0.8 release (inspected)

## Two ways to install

- `pyodide.loadPackage()` (JS) "for packages built with Pyodide. This is a function with less overhead
  but also more limited functionality. micropip uses this function to load Pyodide packages."
- `micropip.install()` (Python) "for pure Python packages with wheels as well as Pyodide packages...
  It can install packages from PyPI, the JsDelivr CDN or from other URLs."
- Docs' general advice is micropip, except "to load micropip itself" or "when you are optimizing for
  size, do not want to install the `micropip` package, and do not need to install packages from PyPI
  with dependency resolution." -> **That is our case: use `loadPackage("nltk")`.**

```js
await pyodide.loadPackage("nltk");                 // resolves deps from the lock file -> also loads regex
await pyodide.loadPackage(["cycler", "pytz"]);     // list form
await pyodide.loadPackage("./wheels/x-1.0-py3-none-any.whl");   // by URL: NO dependency resolution
```
- "When you request a package from the official repository, all of the package's dependencies are also
  loaded. There is no dependency resolution when loading packages from custom URLs."
- "In general, loading a package twice is not permitted."
- Options: `messageCallback`, `errorCallback`, `checkIntegrity` ("default: true").
- Default progress messages go to the console: "Loading nltk, regex" / "Loaded nltk, regex" **(verified)**.

## micropip (only if we ever need a PyPI-only pure-Python package)

```js
await pyodide.loadPackage("micropip");
const micropip = pyodide.pyimport("micropip");
await micropip.install("snowballstemmer");
```
- Signature (micropip API page, docs version 0.12.0): `async micropip.install(requirements, keep_going=False,
  deps=True, credentials=None, pre=False, index_urls=None, *, constraints=None, reinstall=False, verbose=None)`.
- "If a package is not found in the Pyodide repository it will be loaded from PyPI. Micropip can only
  load pure Python wheels or wasm32/emscripten wheels built by Pyodide."
- Requirements ending in `.whl` are URLs; `emfs:/path/x.whl` installs from Pyodide's file system.
- Remote URLs need CORS headers. "When used in web browsers, downloads from PyPI will be cached."
- Note: Pyodide 314.0.8 bundles **micropip 0.11.1** (package list), while micropip's own docs site
  "stable" is 0.12.0 - check the 0.11.1 docs if a parameter seems missing.

## loadPackagesFromImports

Inspects code with `pyodide.code.find_imports` and calls `loadPackage` for known packages. "At present,
`loadPackagesFromImports()` will not download packages from PyPI, it will only download packages included
in the Pyodide distribution." Convenient for REPLs; for our fixed script, prefer an explicit
`loadPackage("nltk")` so the network cost is predictable.

## Built-in packages relevant to us (Packages built in Pyodide, 314.0.8)

| Package | Version | Notes |
|---|---|---|
| **nltk** | **3.9.4** | in the list; lock entry `nltk-3.9.4-py3-none-any.whl`, `depends: ["regex"]` |
| regex | 2026.3.32 | wasm32 wheel `cp314-cp314-pyemscripten_2026_0_wasm32` |
| micropip | 0.11.1 | |
| joblib 1.5.3, click 8.3.1, tqdm 4.67.3 | | in the list but NOT pulled by nltk's lock entry |

spaCy is **not** in the list (and is compiled), so it cannot run in Pyodide; it stays build-time only.

## The lock file

- `pyodide-lock.json` is "used by pyodide.loadPackage and micropip.install. Necessary in all cases."
- Each entry has `name, version, file_name, depends, imports, install_dir, sha256, package_type`.
  `nltk` entry sha256 `6bfff444defdb2ee354f005ba85b2a1bbb9bd4f9d373045c18c9a7a09461ae7f` (314.0.8).
- 357 packages in the 314.0.8 lock. `info`: python 3.14.2, emscripten_5_0_3, abi 2026_0.
- `loadPyodide({lockFileURL})` overrides the location; `micropip.freeze()` can produce custom lock files.

## Gotchas

- `import nltk` fails until `loadPackage("nltk")` resolves - runPython never auto-installs.
- Self-hosting: the lock lists all 357 packages but you only need to upload the wheels you load
  (nltk + regex). A missing wheel only fails when someone tries to load it.
- `loadPackage` by URL skips dependencies; load `regex` first if you ever do that for nltk.
- Binary wheels must match Pyodide's Python/Emscripten ABI; "Compatibility is not checked during
  installation time" for URL loads - a wrong wheel fails at import time.
- NLTK *data* (lexicons, stopwords, punkt) is not part of the wheel; see filesystem-and-nltk-data.md.
