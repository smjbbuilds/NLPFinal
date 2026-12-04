# Pyodide getting started: loadPyodide, runPython, globals, toPy/toJs

Source (fetched 2026-12-04):
- https://pyodide.org/en/stable/usage/quickstart.html
- https://pyodide.org/en/stable/usage/api/js-api.html
- `pyodide.d.ts` / `pyodide.mjs` from the npm package `pyodide@314.0.8` (same TSDoc the js-api page is generated from)

Items marked **(verified)** were run on 2026-12-04 with `pyodide@314.0.8` under Node 22.

## Current version

- Docs title: "Version 314.0.8". `npm view pyodide version` -> `314.0.8` **(verified)**.
- The project jumped from `0.29.x` to a `314.x` numbering (the versions menu lists 0.29.4 then 314.0.0).
- `pyodide-lock.json` info: `python 3.14.2`, `platform emscripten_5_0_3`, `abi_version 2026_0` **(verified)**.
- JS: `pyodide.version === "314.0.8"`; Python: `sys.version` starts `3.14.2` **(verified)**.

## CDN URLs (from the quickstart)

```text
https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js    # classic script, puts loadPyodide on globalThis
https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs   # ES module: import { loadPyodide } from ...
indexURL: https://cdn.jsdelivr.net/pyodide/v314.0.8/full/
```
js-api: "These can be imported via `import { name } from "pyodide.mjs";`. If you can't use the es6
module, `pyodide.js` places `loadPyodide()` on `globalThis`." In a Web Worker you must use `pyodide.mjs`.

## loadPyodide(options)

"Load the main Pyodide wasm module and initialize it." Returns `Promise<PyodideAPI>`.
Useful `PyodideConfig` options (from js-api / d.ts):

| Option | Meaning |
|---|---|
| `indexURL` | Where the runtime and packages load from. Default: "the url that Pyodide is loaded from with the file name (`pyodide.js` or `pyodide.mjs`) removed". Docs: "recommended that you leave this unchanged". |
| `lockFileURL` | Default `${indexURL}/pyodide-lock.json`. |
| `packageBaseUrl` | Base for relative wheel `file_name`s; defaults to the folder of `lockFileURL`. |
| `stdLibURL` | URL of `python_stdlib.zip` (default `indexURL + "python_stdlib.zip"`). |
| `packages` | Packages to load during startup. |
| `env` | Env vars; `HOME` defaults to `/home/pyodide` (also the cwd). |
| `stdout` / `stderr` | Callbacks for Python output. |
| `checkAPIVersion` | Default true: errors if `pyodide.mjs` and `pyodide.asm.mjs` versions differ. |

```js
import { loadPyodide } from "./pyodide/pyodide.mjs";     // self-hosted copy
const pyodide = await loadPyodide({ stdout: (m) => console.log(`py: ${m}`) });
```

## runPython vs runPythonAsync

- `pyodide.runPython(code, {globals, locals, filename, dedent})` - synchronous. "If the code ends in
  an expression, it returns the result of the expression, translated to JavaScript objects."
- `pyodide.runPythonAsync(code, opts)` - returns a Promise; allows top-level `await` in the Python code
  (e.g. `await asyncio.sleep(0)` works) **(verified)**.
- Both: "Since pyodide 0.18.0, you must call `loadPackagesFromImports` to import any python packages
  referenced via `import` statements" - neither auto-loads packages. Load nltk explicitly.
- After loading, "only packages from the standard library are available" (quickstart).

## Globals and conversions

```js
pyodide.runPython("x = [3, 4]");
pyodide.globals.get("x").toJs();             // [3, 4]  (quickstart)
pyodide.globals.set("square", (x) => x * x);   // expose a JS function to Python
pyodide.runPython("x + 1", { globals: pyodide.toPy({ x: 41 }) });   // 42 (verified)

const proxy = pyodide.globals.get("analyze")("text");   // Python dict -> PyProxy
const obj = proxy.toJs({ dict_converter: Object.fromEntries });   // plain object
proxy.destroy();                                      // free the Python reference
```

- `pyodide.globals`: "An alias to the global Python namespace."
- `toPy(obj, {depth})`: "Convert a JavaScript object to a Python object as best as possible."
- `PyProxy.toJs({depth, dict_converter, ...})`: deep conversion by default.
- Python errors surface in JS as `PythonError`; `err.message` holds the traceback ending in e.g.
  `ZeroDivisionError: division by zero` **(verified)**.
- Python -> JS: `import js` gives the JS global scope (quickstart DOM example; not usable in a worker for DOM).

## Gotchas

- **Dict conversion changed.** The d.ts comment says `new Map(it)` "is the default", but in 314.0.8
  `toJs()` on a dict returned a plain `Object` **(verified)**. The config has a deprecated
  `toJsLiteralMap` option "to opt into the old behavior". Always pass `dict_converter: Object.fromEntries`
  so code does not depend on the default.
- Results that are PyProxies (dicts, lists, functions) leak memory unless `destroy()`ed; primitives
  (str, int, float, bool) convert automatically.
- Do not mix files from different releases: `checkAPIVersion` throws "Pyodide version does not match".
- `pyodide.js` (classic) cannot be used in a worker; Pyodide checks and throws
  "Classic web workers are not supported" (string found in `pyodide.mjs`).
- `runPython` blocks the thread it runs on: keep Pyodide in a Web Worker (see web-worker.md).
