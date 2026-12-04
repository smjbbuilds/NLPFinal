// Module Web Worker: self-hosted Pyodide 314.0.8 + NLTK 3.9.4. The message text never leaves the browser.
// Protocol (worker -> page): {type:"status", stage, text} | {type:"result", id, result} | {type:"error", id?, message, fatal?}
// (page -> worker): {type:"analyze", id, text}
import { loadPyodide } from "../pyodide/pyodide.mjs";

const url = (p) => new URL(p, import.meta.url).href; // resolved against /js/ -> works at any site root
const STAGES = {
  runtime: "Downloading Python runtime…",
  nltk: "Loading NLTK…",
  data: "Loading NLTK data…",
  ready: "Ready",
};
const status = (stage) => self.postMessage({ type: "status", stage, text: STAGES[stage] });

async function fetchOk(path, kind) {
  const res = await fetch(url(path));
  if (!res.ok) throw new Error(`GET ${path} -> HTTP ${res.status}`);
  return kind === "text" ? res.text() : new Uint8Array(await res.arrayBuffer());
}

// [file, dir under /nltk_data, unpack?]  VADER must stay zipped (NLTK reads it from inside the zip).
const NLTK_DATA = [
  ["vader_lexicon.zip", "sentiment", false],
  ["stopwords.zip", "corpora", true],
  ["punkt_tab.zip", "tokenizers", true],
];
const PY_FILES = ["__init__.py", "text.py", "scoring.py"];

async function init() {
  status("runtime");
  const pyodide = await loadPyodide({ indexURL: url("../pyodide/") });
  status("nltk");
  await pyodide.loadPackage("nltk"); // + regex, from /pyodide/pyodide-lock.json
  status("data");
  const [bufs, srcs, lexicon] = await Promise.all([
    Promise.all(NLTK_DATA.map(([f]) => fetchOk(`../nltk_data/${f}`))),
    Promise.all(PY_FILES.map((f) => fetchOk(`../py/triage/${f}`, "text"))),
    fetchOk("../data/lexicon.json", "text"),
  ]);
  NLTK_DATA.forEach(([file, sub, unpack], i) => {
    const dir = `/nltk_data/${sub}`;
    pyodide.FS.mkdirTree(dir);
    if (unpack) pyodide.unpackArchive(bufs[i], "zip", { extractDir: dir });
    else pyodide.FS.writeFile(`${dir}/${file}`, bufs[i]);
  });
  pyodide.FS.mkdirTree("/py/triage");
  PY_FILES.forEach((f, i) => pyodide.FS.writeFile(`/py/triage/${f}`, srcs[i]));
  pyodide.FS.writeFile("/py/lexicon.json", lexicon);
  pyodide.runPython(`
import sys, json, nltk
nltk.data.path[:] = ["/nltk_data"]
sys.path.insert(0, "/py")
import triage.scoring as _scoring
_lexicon = json.load(open("/py/lexicon.json", encoding="utf-8"))
def _analyze(text):
    return _scoring.analyze_message(text, _lexicon)
_analyze("warm up")  # load VADER lexicon, stopwords and tokenizer once
`);
  const fn = pyodide.globals.get("_analyze");
  status("ready");
  return fn;
}

const ready = init();
ready.catch((e) => self.postMessage({ type: "error", fatal: true, message: String(e?.message ?? e) }));

self.onmessage = async ({ data }) => {
  const { id, type, text } = data ?? {};
  if (type !== "analyze") return;
  try {
    const fn = await ready;
    const proxy = fn(String(text ?? "")); // user text is an argument, never part of Python source
    let result;
    try {
      result = proxy.toJs({ dict_converter: Object.fromEntries });
    } finally {
      proxy.destroy?.();
    }
    self.postMessage({ type: "result", id, result });
  } catch (e) {
    self.postMessage({ type: "error", id, message: String(e?.message ?? e) });
  }
};
