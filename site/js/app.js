// Client Inbox Triage UI. All untrusted text is inserted with textContent.
const BAND_LABEL = { critical: "Critical", high: "High", medium: "Medium", low: "Low" };
const GROUP_LABEL = { person: "People / clients", company: "Companies", product: "Products", date: "Dates", money: "Money", ticket_id: "Ticket numbers", order_id: "Order numbers", place: "Places" };
const BADGE = { nltk: ["NLTK", "b-nltk"], spacy: ["spaCy", "b-spacy"], both: ["NLTK + spaCy", "b-both"] };
const CHIP_GROUPS = ["person", "company", "product", "money", "ticket_id", "order_id", "date"];

const EXAMPLES = {
  outage: "URGENT!! Our checkout has been DOWN for two hours and we are losing orders every minute. This is unacceptable. Fix it ASAP or we will cancel our contract today!",
  polite: "Hello, hope you are well. When you have a moment, could you please send me a copy of last month's report? There is no rush. Thank you so much!",
  billing: "I was charged twice on my invoice this month and my last two emails were ignored. I am very disappointed. Please refund the duplicate payment before Friday.",
};

const $ = (id) => document.getElementById(id);
function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") e.className = v;
    else if (k === "text") e.textContent = v;
    else e.setAttribute(k, v);
  }
  for (const kid of kids) if (kid != null) e.append(kid);
  return e;
}
function badge(kind) { const [t, c] = BADGE[kind]; return el("span", { class: "badge " + c, text: t }); }
function bandBadge(band) { return el("span", { class: "band band-" + band, text: BAND_LABEL[band] || band }); }
function pct(x) { return Math.round(x * 100); }

let tickets = [];
let selectedId = null;

async function loadJson(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(path + ": HTTP " + res.status);
  return res.json();
}

async function init() {
  setupAnalyze();
  let tdata, summary;
  try {
    [tdata, summary] = await Promise.all([loadJson("data/tickets.json"), loadJson("data/summary.json")]);
  } catch (err) {
    const s = $("load-status");
    s.textContent = "Could not load the ticket data (" + err.message + "). Run the build, then reload.";
    s.className = "error";
    $("insights-status").textContent = "Charts need the data files, which did not load.";
    return;
  }
  tickets = (tdata.tickets || []).slice().sort((a, b) => b.both.priority_score - a.both.priority_score || a.id.localeCompare(b.id));
  if (tdata.mock || summary.mock) $("mock-notice").hidden = false;
  $("load-status").hidden = true;
  $("inbox-body").hidden = false;
  fillQueues();
  for (const id of ["f-search", "f-band", "f-queue", "f-group"]) $(id).addEventListener("input", renderQueue);
  $("filters").addEventListener("submit", (e) => e.preventDefault());
  renderQueue();
  renderCharts(summary, tickets);
}

async function renderCharts(summary, list) {
  const status = $("insights-status");
  try {
    const mod = await import("./charts.js");
    status.remove();
    mod.renderInsights($("insights-root"), summary, list);
  } catch (err) {
    status.textContent = "Charts are not available yet (" + (err && err.message ? err.message : "failed to load") + ").";
  }
}

function fillQueues() {
  const sel = $("f-queue");
  for (const q of [...new Set(tickets.map((t) => t.queue))].sort()) sel.append(el("option", { value: q, text: q }));
}

function matches(t) {
  const band = $("f-band").value, queue = $("f-queue").value, group = $("f-group").value;
  const q = $("f-search").value.trim().toLowerCase();
  if (band && t.both.band !== band) return false;
  if (queue && t.queue !== queue) return false;
  if (group && !t.spacy.entities.some((e) => e.group === group)) return false;
  if (q && !(t.subject + " " + t.body + " " + t.id).toLowerCase().includes(q)) return false;
  return true;
}

function entityChips(t) {
  const seen = new Set(), out = [];
  for (const e of t.spacy.entities) {
    if (!CHIP_GROUPS.includes(e.group) || seen.has(e.text)) continue;
    seen.add(e.text);
    out.push(e);
  }
  out.sort((a, b) => CHIP_GROUPS.indexOf(a.group) - CHIP_GROUPS.indexOf(b.group));
  return out.slice(0, 4);
}

function renderQueue() {
  const list = $("queue");
  list.replaceChildren();
  const rows = tickets.filter(matches);
  $("count").textContent = rows.length + " of " + tickets.length + " tickets shown";
  if (!rows.length) list.append(el("li", { class: "empty", text: "No tickets match these filters." }));
  for (const t of rows) {
    const btn = el("button", { type: "button", class: "item", "data-id": t.id });
    if (t.id === selectedId) btn.setAttribute("aria-current", "true");
    const top = el("span", { class: "top" }, bandBadge(t.both.band), el("span", { class: "score", text: "Score " + t.both.priority_score }), el("span", { class: "meta", text: t.id + " · " + t.queue }));
    const chips = el("span", { class: "chips" });
    for (const e of entityChips(t)) chips.append(el("span", { class: "chip g-" + e.group, text: e.text, title: GROUP_LABEL[e.group] || e.group }));
    for (const topic of t.spacy.topics.slice(0, 2)) chips.append(el("span", { class: "chip topic", text: topic }));
    btn.append(top, el("span", { class: "subject", text: t.subject }), chips);
    btn.addEventListener("click", () => openDetail(t.id));
    list.append(el("li", {}, btn));
  }
}

function meter(label, value) {
  const fill = el("div", { class: "fill" });
  fill.style.width = pct(value) + "%";
  return el("div", { class: "meter" }, el("span", { text: label }), el("div", { class: "track", role: "img", "aria-label": label + " " + pct(value) + " percent" }, fill), el("span", { text: pct(value) + "%" }));
}

function block(kind, title, ...content) {
  return el("section", { class: "block" }, el("h4", {}, title, badge(kind)), ...content);
}

function bulletList(items, emptyText) {
  if (!items.length) return el("p", { class: "empty", text: emptyText });
  const ul = el("ul", { class: "plain" });
  for (const i of items) ul.append(el("li", { text: i }));
  return ul;
}

function vaderBlock(n) {
  const v = n.vader;
  const dl = el("dl", { class: "kv" });
  for (const [k, l] of [["compound", "Compound"], ["neg", "Negative"], ["neu", "Neutral"], ["pos", "Positive"]]) {
    dl.append(el("dt", { text: l }), el("dd", { text: Number(v[k]).toFixed(3) }));
  }
  return dl;
}

function displacyFrame(t) {
  const style = "<style>body{margin:0;padding:.6rem;font:15px/2.2 system-ui,sans-serif;color:#1b1f24;background:#fff}mark{color:#1b1f24}</style>";
  const f = el("iframe", { sandbox: "", title: "Entity highlights for " + t.id });
  f.srcdoc = style + (t.spacy.html || "");
  return f;
}

function openDetail(id) {
  selectedId = id;
  const t = tickets.find((x) => x.id === id);
  if (!t) return;
  for (const b of $("queue").querySelectorAll("button.item")) {
    if (b.dataset.id === id) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
  }
  const d = $("detail");
  d.replaceChildren();
  const n = t.nltk, s = t.spacy;
  d.append(
    el("h3", { text: t.subject }),
    el("p", { class: "top" }, bandBadge(t.both.band), " ", el("span", { class: "score", text: "Score " + t.both.priority_score + " / 100" }), " ", badge("both")),
    el("p", { class: "meta", text: t.id + " · " + t.queue + " · " + t.type + " · Dataset label: " + t.label_priority }),
  );

  // Small screens: the detail sits below the queue, so jump to it and offer a way back.
  const back = el("button", { type: "button", class: "back-to-list", text: "← Back to list" });
  back.addEventListener("click", () => {
    const item = $("queue").querySelector('button.item[data-id="' + CSS.escape(id) + '"]');
    (item || $("queue")).scrollIntoView({ block: "center" });
    if (item) item.focus();
  });
  d.prepend(back);

  d.append(block("spacy", "Message with entities", displacyFrame(t)));

  d.append(block("both", "Why this priority", bulletList(t.both.reasons, "No reasons recorded.")));

  d.append(block("nltk", "Tone (VADER)", vaderBlock(n), meter("Frustration", n.frustration), meter("Urgency", n.urgency),
    el("p", { class: "meta", text: "ALL-CAPS words: " + n.signals.caps_words + " · exclamation marks: " + n.signals.exclamations })));

  d.append(block("nltk", "Urgency keywords",
    bulletList(n.urgency_hits.map((h) => h.term + " (weight " + h.weight + ")"), "No urgency keywords found.")));

  d.append(block("nltk", "Top terms", chipRow(n.top_terms, "chip")));

  const groups = el("dl", { class: "groups" });
  const byGroup = {};
  for (const e of s.entities) (byGroup[e.group] ||= []).push(e.text);
  for (const g of Object.keys(GROUP_LABEL)) {
    if (!byGroup[g]) continue;
    groups.append(el("dt", { text: GROUP_LABEL[g] }), el("dd", {}, chipRow([...new Set(byGroup[g])], "chip g-" + g)));
  }
  d.append(block("spacy", "Entities", groups.children.length ? groups : el("p", { class: "empty", text: "No entities found." })));

  const reqs = s.requests.map((r) => (r.negated ? "not " : "") + r.verb + " " + r.object);
  d.append(block("spacy", "Topics and requests",
    el("p", { class: "meta", text: "Topics" }), chipRow(s.topics, "chip topic"),
    el("p", { class: "meta", text: "Requests" }), bulletList(reqs, "No requests found.")));

  const full = el("details", {}, el("summary", { text: "Show plain text" }), el("p", { text: t.body }));
  d.append(el("section", { class: "block" }, full));
  if (window.matchMedia("(max-width:760px)").matches) { d.scrollIntoView({ block: "start" }); d.focus({ preventScroll: true }); }
}

function chipRow(items, cls) {
  const row = el("span", { class: "chips" });
  if (!items.length) row.textContent = "None";
  for (const i of items) row.append(el("span", { class: cls, text: i }));
  return row;
}

// ---------- Analyze ----------
let analyzerPromise = null;

function setupAnalyze() {
  const go = $("a-go"), text = $("a-text");
  for (const b of document.querySelectorAll("[data-ex]")) {
    b.addEventListener("click", () => { text.value = EXAMPLES[b.dataset.ex]; text.focus(); });
  }
  go.addEventListener("click", async () => {
    const value = text.value.trim();
    if (!value) { $("a-status").textContent = "Type or paste a message first."; return; }
    go.disabled = true;
    $("a-result").replaceChildren();
    try {
      const a = await getAnalyzer();
      $("a-status").textContent = "Analyzing...";
      const r = await a.analyze(value);
      renderAnalysis(r);
      $("a-status").textContent = "Done. The analysis ran in your browser.";
    } catch (err) {
      analyzerPromise = null;
      $("a-status").textContent = "The analyzer could not run: " + (err && err.message ? err.message : String(err)) + ". The inbox still works.";
    } finally {
      go.disabled = false;
      $("a-progress").hidden = true;
    }
  });
}

function getAnalyzer() {
  if (!analyzerPromise) {
    const status = $("a-status");
    $("a-progress").hidden = false;
    status.textContent = "Starting the analyzer (first load is about 8 MB)...";
    analyzerPromise = import("./analyzer.js").then((m) => m.createAnalyzer({
      onStatus: (msg) => { status.textContent = typeof msg === "string" ? msg : (msg && msg.message) || "Loading..."; },
    }));
  }
  return analyzerPromise;
}

function renderAnalysis(r) {
  const out = $("a-result");
  out.replaceChildren();
  const n = r.nltk, p = r.priority;
  out.append(
    block("nltk", "Priority (NLTK only, no entities)",
      el("p", {}, bandBadge(p.band), " ", el("span", { class: "score", text: "Score " + p.priority_score + " / 100" })),
      bulletList(p.reasons, "No reasons recorded.")),
    block("nltk", "Tone (VADER)", vaderBlock(n), meter("Frustration", n.frustration), meter("Urgency", n.urgency),
      el("p", { class: "meta", text: "ALL-CAPS words: " + n.signals.caps_words + " · exclamation marks: " + n.signals.exclamations })),
    block("nltk", "Urgency keywords", bulletList(n.urgency_hits.map((h) => h.term + " (weight " + h.weight + ")"), "No urgency keywords found.")),
    block("nltk", "Top terms", chipRow(n.top_terms || [], "chip")),
  );
}

init();
