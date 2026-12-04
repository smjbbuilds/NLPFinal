# Frontend engineer knowledge folder

Reference notes for the agent that builds the browser UI of the **Client Inbox Triage** static site on
Netlify: plain HTML/CSS/JS, no framework, no servers. The page fetches `data/tickets.json` (written at
build time by NLTK + spaCy), renders a sortable, filterable triage inbox with priority badges, and hosts
the "Analyze your own message" box, whose NLTK analysis runs in a Pyodide **module Web Worker**. All notes
were written from official docs fetched on **2026-12-04**; each lists the exact URLs read.

## Read these before answering

1. `safe-html.md` - textContent not innerHTML for ticket/user text; sandboxed `srcdoc` iframe for displaCy (verified in Chrome).
2. `accessibility.md` - WCAG 2.2 (1.4.1, 1.4.3, 1.4.11, 2.4.7, 2.4.11, 2.5.8, 4.1.3), accessible badge palette, live regions, APG sortable table.
3. `ui-patterns-for-triage.md` - sorting by priority score, filter chips, badge bands, loading states for the ~15 MB Pyodide boot, no tracking.
4. `web-workers-mdn.md` - Worker(), `type: "module"`, postMessage/onmessage, error events, terminate, CSP.
5. `fetch-json-mdn.md` - fetch + `res.ok` + `json()`, content-type check, AbortController, cache modes.

## Key facts (cheat sheet)

| Question | Answer (note) |
|---|---|
| Worker for Pyodide | `new Worker(new URL("./worker.mjs", import.meta.url), { type: "module" })` (web-workers-mdn.md) |
| Worker load failure shows up as | an `error` event on the Worker, not a message (web-workers-mdn.md) |
| fetch 404 | does not reject - check `res.ok` (fetch-json-mdn.md) |
| Text contrast | 4.5:1 normal, 3:1 large (18pt / 14pt bold); UI parts 3:1 (accessibility.md) |
| Pointer target | at least 24 x 24 CSS px (WCAG 2.2 SC 2.5.8) |
| displaCy HTML | `iframe` with `sandbox=""` + `srcdoc` property, `title` set (safe-html.md) |
| First analyzer load | ~15.0 MB raw / ~7.8 MB gzip + 231 KB NLTK data (ui-patterns-for-triage.md) |

## Rules of thumb

- Every string from `tickets.json` or the textarea goes into the DOM via `textContent` (or other safe sinks).
- Status/progress text lives in a `role="status" aria-live="polite"` element present in the initial HTML.
- Priority is shown as text + icon + color, never color alone; text contrast >= 4.5:1.
- Sortable columns: `<th><button>`, `aria-sort` on the sorted header only.
- Boot Pyodide lazily (focus on the analyze box), keep one worker, show stage messages, keep the inbox
  working if the analyzer fails.
- No analytics or third-party requests; user text never leaves the browser.
- Always check `response.ok`; test via `python -m http.server`, never `file://`.

## Related notes in other folders

- `../pyodide-engineer/recipe-nltk-worker.md` - the tested worker.mjs/main.js the UI talks to (message protocol).
- `../pyodide-engineer/downloading-and-deploying.md` - asset sizes behind the loading-state copy.
- `../spacy-expert/displacy.md` - what displaCy produces at build time.
- `../netlify-engineer/netlify-toml.md` - headers (CSP, caching, MIME).
- `../qa-engineer/playwright-python.md` - browser tests for these behaviors.
