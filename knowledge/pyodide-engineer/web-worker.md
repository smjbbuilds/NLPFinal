# Running Pyodide in a Web Worker

Source (fetched 2026-12-04):
- https://pyodide.org/en/stable/usage/webworker.html
- https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker (module vs classic workers)
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers

## Hard rule

> "Pyodide requires a module-type worker because `pyodide.asm.mjs` is an ES module.
> Classic workers using `importScripts()` are not supported."

```js
const worker = new Worker(new URL("./worker.mjs", import.meta.url), { type: "module" });
```
Why a worker at all (docs): "A lot of Python programs do long-running synchronous computations. Running
them in the main thread blocks the UI." Trade-off: "a worker cannot directly manipulate the DOM" and
globals are not shared - only messages.

## Official example (condensed, 314.0.8)

```js
// webworker.mjs
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
let pyodideReadyPromise = loadPyodide();           // start booting immediately

self.onmessage = async (event) => {
  const pyodide = await pyodideReadyPromise;       // "make sure loading is done"
  const { id, python, context } = event.data;
  await pyodide.loadPackagesFromImports(python);
  const dict = pyodide.globals.get("dict");
  const globals = dict(Object.entries(context));   // per-request Python globals
  try {
    const result = await pyodide.runPythonAsync(python, { globals });
    self.postMessage({ result, id });
  } catch (error) {
    self.postMessage({ error: error.message, id });
  }
};
```

```js
// workerApi.mjs - request/response matching by id
function getPromiseAndResolve() {
  let resolve;
  let promise = new Promise((res) => { resolve = res; });
  return { promise, resolve };
}
let lastId = 1;
function getId() { return lastId++; }

function requestResponse(worker, msg) {
  const { promise, resolve } = getPromiseAndResolve();
  const idWorker = getId();
  worker.addEventListener("message", function listener(event) {
    if (event.data?.id !== idWorker) return;
    worker.removeEventListener("message", listener);
    const { id, ...rest } = event.data;
    resolve(rest);
  });
  worker.postMessage({ id: idWorker, ...msg });
  return promise;
}

const pyodideWorker = new Worker("./webworker.mjs", { type: "module" });
export function asyncRun(script, context) {
  return requestResponse(pyodideWorker, { context, python: script });
}
```
Note: the docs' `requestResponse` never rejects - a worker crash leaves the promise pending forever.
Our protocol below adds `ok:false` replies and a `fatal` message.

## Message protocol we use (PROJECT-SPECIFIC, tested - see recipe-nltk-worker.md)

| Direction | Message | Meaning |
|---|---|---|
| worker -> main | `{type:"status", stage}` | `runtime` / `packages` / `data` / `ready` (drives loading UI) |
| worker -> main | `{type:"fatal", error}` | boot failed (404, bad MIME, import error); reject all pending |
| main -> worker | `{id, type:"analyze", text}` | one analysis request |
| worker -> main | `{type:"result", id, ok, result \| error}` | reply matched by `id` |

Design points:
- Start `loadPyodide()` at worker top level and keep the promise; every handler `await`s it, so
  requests sent during boot simply queue.
- Return plain JSON-able data. `postMessage` uses structured cloning; a PyProxy cannot be cloned, so
  convert with `toJs({dict_converter: Object.fromEntries})` and `destroy()` the proxy first.
- One long-lived worker: booting costs ~15 MB download and seconds of CPU; never create a worker per request.
- Load Python code once (define functions), then call them per message instead of re-running scripts.

## Errors (MDN)

- Uncaught errors in the worker fire `worker.onerror` with an `ErrorEvent` (`message`, `filename`,
  `lineno`). A failed module import (404, wrong MIME) also shows up there, not as a message.
- Exceptions inside the async `onmessage` handler are NOT reported to `onerror` if you catch them -
  catch and `postMessage` an error object instead (as the docs example does).
- `worker.terminate()` "The worker thread is killed immediately." Use it to cancel a runaway analysis,
  then create a new worker (and pay the boot cost again).

## Gotchas

- Worker script must be same-origin with the page (MDN); `pyodide.mjs` may be cross-origin only with CORS.
- Module workers are fetched with CORS and must be served as `text/javascript` (MDN).
- Inside the worker use `self`, not `window`; `fetch()` is available; DOM is not.
- Relative URLs inside a module worker: build them with `new URL("./x", import.meta.url)` so they resolve
  against the worker file, not the page.
- Workers are not governed by the page's CSP; the worker script's own response headers set its CSP (MDN).
- The docs example uses `loadPackagesFromImports` on arbitrary user code - we never execute user text as
  Python; we pass it as a string argument to a fixed function.
