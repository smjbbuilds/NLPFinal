// Page-side wrapper around the NLTK worker. The worker boots lazily on the first analyze()/ready access.
// createAnalyzer({onStatus}) -> { analyze(text): Promise<result>, ready: Promise<void> }
export function createAnalyzer({ onStatus = () => {} } = {}) {
  let worker = null;
  let nextId = 1;
  const pending = new Map();
  let resolveReady, rejectReady;
  const readyPromise = new Promise((res, rej) => { resolveReady = res; rejectReady = rej; });
  readyPromise.catch(() => {}); // avoid unhandled-rejection noise; analyze() still rejects

  function failAll(message) {
    for (const p of pending.values()) p.reject(new Error(message));
    pending.clear();
  }

  function boot() {
    if (worker) return;
    worker = new Worker(new URL("./nltk-worker.js", import.meta.url), { type: "module" });
    worker.onmessage = ({ data: m }) => {
      if (m.type === "status") {
        onStatus(m.text, m.stage);
        if (m.stage === "ready") resolveReady();
      } else if (m.type === "result") {
        const p = pending.get(m.id);
        pending.delete(m.id);
        p?.resolve(m.result);
      } else if (m.type === "error") {
        if (m.fatal) {
          onStatus(`Analyzer failed: ${m.message}`, "error");
          rejectReady(new Error(m.message));
          failAll(m.message);
        } else {
          const p = pending.get(m.id);
          pending.delete(m.id);
          p?.reject(new Error(m.message));
        }
      }
    };
    worker.onerror = (e) => {
      const msg = e.message || "worker failed to load";
      onStatus(`Analyzer failed: ${msg}`, "error");
      rejectReady(new Error(msg));
      failAll(msg);
    };
  }

  return {
    analyze(text) {
      boot();
      return new Promise((resolve, reject) => {
        const id = nextId++;
        pending.set(id, { resolve, reject });
        worker.postMessage({ type: "analyze", id, text: String(text ?? "") });
      });
    },
    get ready() { boot(); return readyPromise; },
  };
}
