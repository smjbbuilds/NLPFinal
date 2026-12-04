# Fetching the static triage JSON (MDN fetch + response.json)

Source (fetched 2026-12-04):
- https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch
- https://developer.mozilla.org/en-US/docs/Web/API/Request/cache (cache modes - the Using Fetch page only
  covers caching via service workers, so this page was read for `cache`)

## Core pattern (MDN)

```js
async function getData() {
  const url = "https://example.org/products.json";
  try {
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`Response status: ${response.status}`);
    }
    const result = await response.json();
    console.log(result);
  } catch (error) {
    console.error(error.message);
  }
}
```

- "The `fetch()` function will reject the promise on some errors, but not if the server responds with an
  error status like 404: so we also check the response status and throw if it is not OK."
- `Response.ok` "returns true if the status is in the 200 range".
- `json()` is asynchronous; it throws "if the response body is not in the appropriate format: for example,
  if you call `json()` on a response that can't be parsed as JSON."
- Body readers: `arrayBuffer()`, `blob()`, `formData()`, `json()`, `text()` - all return Promises.
- A body can be read only once ("locked and disturbed streams"); use `response.clone()` to read twice.
- `fetch` exists in both window and worker contexts.

## Our use (PROJECT-SPECIFIC)

```js
// /data/tickets.json is produced by the Netlify build (static file, same origin)
async function loadTickets() {
  const res = await fetch(new URL("./data/tickets.json", document.baseURI), { cache: "no-cache" });
  if (!res.ok) throw new Error(`tickets.json: HTTP ${res.status}`);
  const type = res.headers.get("content-type") ?? "";
  if (!type.includes("application/json")) throw new TypeError(`tickets.json: unexpected ${type}`);
  const data = await res.json();
  if (!Array.isArray(data.tickets)) throw new TypeError("tickets.json: missing tickets[]");
  return data;
}

try {
  renderInbox(await loadTickets());
} catch (err) {
  showError(`Could not load the inbox (${err.message}). Try reloading.`);  // textContent, role="alert"
}
```
- Content-type check is the MDN "Checking headers" pattern (`fetchJSON` example). It catches a static host
  returning an HTML 404/SPA page with status 200.
- Validate the shape you depend on; a build bug should give a clear message, not `undefined` errors.

## Cancelling

```js
const controller = new AbortController();
fetch(url, { signal: controller.signal });   // controller.abort() -> promise rejects with AbortError
```
"If the request is aborted after the `fetch()` call has been fulfilled but before the response body has
been read, then attempting to read the response body will reject with an `AbortError` exception."

## Cache modes (Request.cache)

| Mode | Behavior (MDN, condensed) |
|---|---|
| `default` | fresh cached copy is used; stale -> conditional request |
| `no-cache` | always revalidates with the server (conditional request) before using the cache |
| `no-store` | bypasses the cache and does not store the response |
| `reload` | bypasses the cache but stores the new response |
| `force-cache` | uses any cached copy, fresh or stale |
| `only-if-cached` | cache only (504 if missing); requires `mode: "same-origin"` |

Recommendation: `no-cache` for `tickets.json` (a new deploy changes it; revalidation is cheap with ETags);
default caching for versioned Pyodide/NLTK assets, which never change at a given path.

## Gotchas

- A 404 does NOT reject: always check `res.ok`.
- `response.json()` on an HTML error page throws a `SyntaxError` - the content-type check gives a clearer error.
- Relative URLs resolve against the page (main thread) or the worker script (inside a worker); use
  `new URL(path, base)` to be explicit.
- Opening `index.html` from `file://` breaks fetch; serve over HTTP locally (`python -m http.server`).
- Never `innerHTML` anything that came from the JSON (ticket subjects/bodies are client-written text);
  see safe-html.md.
- Show a loading state while the fetch is pending and an error state on failure (ui-patterns-for-triage.md).
