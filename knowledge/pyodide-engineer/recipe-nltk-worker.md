# Recipe: NLTK analyzer in a Pyodide module worker (tested)

Source: built from the notes in this folder (webworker.html, js-api.html, file-system.html,
loading-packages.html, downloading-and-deploying.html - all fetched 2026-12-04).
Written: 2026-12-04. **PROJECT-SPECIFIC.**

**What was verified (2026-12-04):** `analyze.py` under CPython 3.13 + nltk 3.9.4; `worker.mjs` under
Pyodide 314.0.8 in Node 22 (browser globals shimmed) incl. the 404 -> `fatal` path; the full
`index.html + main.js + worker.mjs` in **headless Google Chrome** via puppeteer-core, served by
`python -m http.server`: boot + first answer in ~3 s from localhost, `<img onerror>` input did not execute.
Not tested: Netlify serving, Safari/Firefox, slow networks. Layout: see downloading-and-deploying.md.

## py/analyze.py (fetched by the worker; same code can run at build time)

```python
import re
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

URGENCY_TERMS = {"urgent": 3, "asap": 3, "immediately": 3, "emergency": 3, "outage": 3,
                 "critical": 3, "down": 2, "deadline": 2, "blocked": 2, "broken": 2,
                 "escalate": 2, "today": 1, "now": 1}   # placeholder: real lexicon = nltk-expert
_sia = _stop = None

def _init():
    global _sia, _stop
    if _sia is None:
        _sia = SentimentIntensityAnalyzer()      # needs sentiment/vader_lexicon.zip (zipped!)
        _stop = set(stopwords.words("english"))

def analyze(text):
    _init()
    text = (text or "")[:5000]
    s = _sia.polarity_scores(text)
    words = [t for t in (w.lower() for w in word_tokenize(text)) if re.fullmatch(r"[a-z][a-z-]+", t)]
    hits = sorted({w for w in words if w in URGENCY_TERMS})
    urgency = min(1.0, sum(URGENCY_TERMS[w] for w in words if w in URGENCY_TERMS) / 6)
    caps = sum(1 for w in re.findall(r"[A-Za-z]{3,}", text) if w.isupper())
    frustration = min(1.0, 2 * s["neg"] + 0.5 * max(0.0, -s["compound"])
                      + 0.1 * min(text.count("!"), 3) + 0.1 * min(caps, 3))
    freq = {}
    for w in words:
        if w not in _stop and len(w) > 2:
            freq[w] = freq.get(w, 0) + 1
    keywords = [w for w, _ in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:8]]
    return {"compound": round(s["compound"], 4), "frustration": round(frustration, 3),
            "urgency": round(urgency, 3), "urgency_hits": hits, "keywords": keywords}
```

## worker.mjs

```js
import { loadPyodide } from "./pyodide/pyodide.mjs";   // or the v314.0.8 CDN pyodide.mjs
const NLTK_DATA = [ // [file, dir under /nltk_data, unpack?]  VADER must stay zipped
  ["vader_lexicon.zip", "sentiment", false],
  ["stopwords.zip", "corpora", true],
  ["punkt_tab.zip", "tokenizers", true],          // English-only re-zip, 103 KB
];
const status = (stage) => self.postMessage({ type: "status", stage });
async function fetchOk(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`GET ${url} -> HTTP ${res.status}`);
  return res;
}
async function init() {
  status("runtime");
  const pyodide = await loadPyodide();             // indexURL = folder of pyodide.mjs
  status("packages");
  await pyodide.loadPackage("nltk");               // + regex, from pyodide-lock.json
  status("data");
  const here = (p) => new URL(p, import.meta.url);
  const [bufs, src] = await Promise.all([
    Promise.all(NLTK_DATA.map(([f]) => fetchOk(here(`./nltk_data/${f}`))
      .then(async (r) => new Uint8Array(await r.arrayBuffer())))),
    fetchOk(here("./py/analyze.py")).then((r) => r.text()),
  ]);
  NLTK_DATA.forEach(([file, sub, unpack], i) => {
    const dir = `/nltk_data/${sub}`;
    pyodide.FS.mkdirTree(dir);
    if (unpack) pyodide.unpackArchive(bufs[i], "zip", { extractDir: dir });
    else pyodide.FS.writeFile(`${dir}/${file}`, bufs[i]);
  });
  pyodide.runPython('import nltk; nltk.data.path[:] = ["/nltk_data"]');
  pyodide.runPython(src);                          // defines analyze(), _init()
  pyodide.runPython("_init()");                    // load lexicon/stopwords once
  status("ready");
  return pyodide.globals.get("analyze");
}
const ready = init();
ready.catch((e) => self.postMessage({ type: "fatal", error: String(e?.message ?? e) }));

self.onmessage = async ({ data }) => {
  const { id, type, text } = data ?? {};
  if (type !== "analyze") return;
  try {
    const analyze = await ready;
    const proxy = analyze(String(text ?? "").slice(0, 5000));
    let result;
    try { result = proxy.toJs({ dict_converter: Object.fromEntries }); } finally { proxy.destroy(); }
    self.postMessage({ type: "result", id, ok: true, result });
  } catch (e) {
    self.postMessage({ type: "result", id, ok: false, error: String(e?.message ?? e) });
  }
};
```

## main.js (core; full UI wiring in knowledge/frontend-engineer/ui-patterns-for-triage.md)

```js
let worker, nextId = 1;
const pending = new Map();
function getWorker() {
  if (worker) return worker;
  worker = new Worker(new URL("./worker.mjs", import.meta.url), { type: "module" });
  worker.onmessage = ({ data: m }) => {
    if (m.type === "status") statusEl.textContent = STAGE_TEXT[m.stage];   // role="status" region
    else if (m.type === "fatal") { for (const p of pending.values()) p.reject(new Error(m.error)); pending.clear(); }
    else if (m.type === "result") {
      const p = pending.get(m.id); pending.delete(m.id);
      m.ok ? p?.resolve(m.result) : p?.reject(new Error(m.error));
    }
  };
  worker.onerror = (e) => { statusEl.textContent = `Analyzer crashed: ${e.message}`; }; // 404/MIME
  return worker;
}
const analyze = (text) => new Promise((resolve, reject) => {
  const id = nextId++; pending.set(id, { resolve, reject });
  getWorker().postMessage({ id, type: "analyze", text });
});
input.addEventListener("focus", () => getWorker(), { once: true });   // lazy boot on intent
```

Tested outputs: "This is URGENT!!! Our checkout has been down since 9am and customers are furious..."
-> compound 0.2521, frustration 0.704, urgency 1.0, hits [down, immediately, urgent].

## Gotchas

- VADER rated that angry message *positive* (0.25: "please", "fix"); urgency must come from the
  lexicon, not sentiment. "all good now" scored urgency 0.17 via "now" - tune the lexicon.
- `fatal` must reject every pending promise, or the UI spins forever.
- docs/04 plans one shared `triage_core.py` for build and browser: serve that instead of `analyze.py`
  and pin `nltk==3.9.4` at build time so inbox scores and live scores match.
- Never pass user text into `runPython` source; only as a function argument (as above).
- Render results with `textContent` only (safe-html.md in frontend-engineer).
