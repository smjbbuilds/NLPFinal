# Web Workers (MDN): Worker(), postMessage, onmessage, module workers, errors

Source (fetched 2026-12-04):
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers
- https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker (constructor options, module workers -
  the "Using web workers" page does not cover `type: "module"`, so this page was read too)
- https://pyodide.org/en/stable/usage/webworker.html (why our worker must be a module worker)

## Concepts

- "A worker is an object created using a constructor (e.g., `Worker()`) that runs a named JavaScript
  file... workers run in another global context that is different from the current window." Use `self`,
  not `window`, inside it.
- "you can't directly manipulate the DOM from inside a worker". `fetch()`, timers, IndexedDB are available.
- "Data is sent between workers and the main thread via a system of messages... The data is copied rather
  than shared" (structured clone). `ArrayBuffer`s can be *transferred* (zero-copy; the sender loses it).

## Creating a worker

```js
// Classic worker (default type)
const w1 = new Worker("worker.js");
// Module worker - REQUIRED for Pyodide ("Classic workers using importScripts() are not supported")
const w2 = new Worker(new URL("./worker.mjs", import.meta.url), { type: "module" });
if (window.Worker) { /* feature detection from MDN */ }
```

Constructor options (Worker() page): `type` = `"classic"` (default) or `"module"`; `credentials`
(module workers only, default `same-origin`); `name` (debugging label).
- The script URL "must be same-origin with the caller's document, or a `blob:` or `data:` URL", and is
  "resolved relative to the current HTML page's location" - hence `new URL(..., import.meta.url)`.
- Module workers: dependencies via static `import`, "Fetched asynchronously using CORS", "All modules are
  resolved before any code is executed", "Must be served with the media type `Content-Type: text/javascript`",
  run in strict mode. Classic workers use `importScripts()` and cannot import modules.

## Messages both ways

```js
// main.js
worker.postMessage({ id: 1, type: "analyze", text });
worker.onmessage = (e) => { console.log(e.data); };      // or addEventListener("message", ...)

// worker.mjs - in the worker, postMessage/onmessage are globals
self.onmessage = (e) => {
  self.postMessage({ id: e.data.id, ok: true, result: /* plain data */ {} });
};
```
MDN note: "`onmessage` and `postMessage()` need to be hung off the `Worker` object when used in the main
script thread, but not when used in the worker."

## Errors and termination

- "When a runtime error occurs in the worker, its `onerror` event handler is called. It receives an event
  named `error` which implements the `ErrorEvent` interface." Fields: `message`, `filename`, `lineno`.
  "The event doesn't bubble and is cancelable" (`preventDefault()`).
- Constructor exceptions: `NetworkError` "if the MIME type of the worker script is incorrect";
  `SecurityError` on same-origin violation; `SyntaxError` for an unparsable URL.
- `worker.terminate()` - "The worker thread is killed immediately."
- Debug workers in DevTools (Sources panel); `chrome://inspect/` / `about:debugging` list workers.

```js
worker.addEventListener("error", (e) => {
  status.textContent = `Analyzer failed to start: ${e.message || "worker error"}`;
});
```

## CSP

"Workers are considered to have their own execution context... in general, not governed by the content
security policy of the document". Set CSP on the worker script's own response if needed. For module
workers, a page CSP must allow imported origins via `worker-src` (fallback `script-src`, `default-src`)
(Worker() page). `blob:`/`data:` workers inherit the creator's CSP.

## Gotchas

- Forgetting `{ type: "module" }` makes `import` in the worker a syntax error -> `error` event, no messages.
- Errors you catch inside an async `onmessage` never reach `onerror`; reply with `{ok:false, error}`.
- A load failure (404, wrong MIME) arrives only as an `error` event - always attach a listener.
- Messages that cannot be structured-cloned (functions, Pyodide PyProxy objects) fail to post
  (a `DataCloneError` - not on these pages, from the structured clone algorithm); send plain
  objects/arrays/strings/numbers.
- Do not open the app from `file://`: the worker URL must be same-origin and module workers are fetched
  with CORS. Always test via a local HTTP server (`python -m http.server`), as the Pyodide docs do.
- Do not create a worker per click; one long-lived worker per page (Pyodide boot is expensive).
