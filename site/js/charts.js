// charts.js - dependency-free inline-SVG charts for Client Inbox Triage.
// Exports: renderInsights(root, summary, tickets), barChart(container, rows, opts),
//          stripPlot(container, groups, opts), histogram(container, values, opts), barChartSVG(rows, opts).
// Styling lives in site/css/charts.css. Every chart: role="img" + aria-labelledby, table fallback,
// provenance badge (NLTK / spaCy / NLTK + spaCy / Evaluation), bars start at zero.

const BAND_ORDER = ["critical", "high", "medium", "low"];
const BAND_FILL = { critical: "#b30000", high: "#e34a33", medium: "#fc8d59", low: "#fdcc8a" };
const BAND_LABEL = { critical: "Critical", high: "High", medium: "Medium", low: "Low" };
// Okabe-Ito (fallback entity-group colours)
let GROUP_COLORS = {
  person: "#0072B2", company: "#D55E00", product: "#009E73", date: "#CC79A7",
  money: "#E69F00", ticket_id: "#56B4E9", order_id: "#000000", place: "#7a6a00", other: "#767676",
};
const BADGES = {
  nltk: { cls: "badge-nltk", text: "NLTK", glyph: "■" },
  spacy: { cls: "badge-spacy", text: "spaCy", glyph: "●" },
  both: { cls: "badge-both", text: "NLTK + spaCy", glyph: "◆" },
  eval: { cls: "badge-eval", text: "Evaluation", glyph: "▲" },
};
const NS = "http://www.w3.org/2000/svg";
let uid = 0;

export function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}
const fmtDefault = (v) => (Number.isInteger(v) ? String(v) : String(Math.round(v * 100) / 100));
const isArr = (a) => Array.isArray(a) && a.length > 0;

// Normalise [[label,value]] | [{label,value}] | {label:value} to [{label,value,color?,cls?}]
function normRows(rows) {
  if (!rows) return [];
  if (!Array.isArray(rows)) rows = Object.entries(rows);
  return rows
    .map((r) => (Array.isArray(r) ? { label: r[0], value: Number(r[1]) } : { ...r, value: Number(r.value) }))
    .filter((r) => r.label !== undefined && Number.isFinite(r.value));
}

function wrapLabel(s, max) {
  s = String(s);
  return s.length <= max ? s : s.slice(0, max - 1) + "…";
}

// ---- SVG generators (pure string functions; testable in Node) ----
// Narrow screens: draw the SVG at its real pixel width so text stays 11-13px instead of shrinking with the viewBox.
let narrowWidth = null;
function defaultWidth(wide) { return narrowWidth ? Math.min(wide, narrowWidth) : wide; }

export function barChartSVG(rowsIn, opts = {}) {
  const {
    title, desc = "", width = defaultWidth(420), barHeight = 22, gap = 7, labelChars = narrowWidth ? 19 : 26, color = "#0072B2",
    sort = true, format = fmtDefault, max: forcedMax, outline = false,
  } = opts;
  const rows = normRows(rowsIn);
  if (sort) rows.sort((a, b) => b.value - a.value || String(a.label).localeCompare(String(b.label)));
  const labelWidth = Math.min(narrowWidth ? 138 : 170, Math.max(80, Math.max(0, ...rows.map((r) => Math.min(String(r.label).length, labelChars))) * 7 + 12));
  const valueWidth = 54;
  const plotW = width - labelWidth - valueWidth;
  const max = forcedMax ?? Math.max(0, ...rows.map((r) => r.value));
  const height = rows.length * (barHeight + gap) + gap;
  const id = `ch${++uid}`;
  const body = rows.map((r, i) => {
    const y = gap + i * (barHeight + gap), cy = y + barHeight / 2;
    const w = max > 0 ? Math.max(r.value > 0 ? 1.5 : 0, (r.value / max) * plotW) : 0;
    const fill = r.color || color;
    return `<g class="bar-row"><title>${esc(r.label)}: ${esc(format(r.value))}</title>` +
      `<text class="bar-label" x="${labelWidth - 8}" y="${cy}" text-anchor="end" dominant-baseline="middle">${esc(wrapLabel(r.label, labelChars))}</text>` +
      `<rect x="${labelWidth}" y="${y}" width="${w.toFixed(1)}" height="${barHeight}" fill="${fill}"${outline || r.outline ? ' stroke="#1a1a1a" stroke-width="1"' : ""}/>` +
      `<text class="bar-value" x="${(labelWidth + w + 5).toFixed(1)}" y="${cy}" dominant-baseline="middle">${esc(format(r.value))}</text></g>`;
  }).join("");
  return `<svg xmlns="${NS}" class="chart-svg" viewBox="0 0 ${width} ${height}" width="100%" role="img" aria-labelledby="${id}-t${desc ? ` ${id}-d` : ""}">` +
    `<title id="${id}-t">${esc(title || "Bar chart")}</title>${desc ? `<desc id="${id}-d">${esc(desc)}</desc>` : ""}` +
    `<line class="axis" x1="${labelWidth}" y1="0" x2="${labelWidth}" y2="${height}"/>${body}</svg>`;
}

export function stripPlotSVG(groups, opts = {}) {
  const { title, desc = "", width = defaultWidth(480), rowHeight = 64, xMax = 100, xLabel = "Priority score (0–100)", color = "#0072B2" } = opts;
  const left = 96, right = 16, top = 8, axisH = 44;
  const plotW = width - left - right;
  const height = top + groups.length * rowHeight + axisH;
  const id = `ch${++uid}`;
  const x = (v) => left + (Math.max(0, Math.min(xMax, v)) / xMax) * plotW;
  let g = "";
  for (let t = 0; t <= xMax; t += xMax / 5) {
    g += `<line class="grid" x1="${x(t)}" y1="${top}" x2="${x(t)}" y2="${height - axisH}"/>` +
      `<text class="tick" x="${x(t)}" y="${height - axisH + 15}" text-anchor="middle">${Math.round(t)}</text>`;
  }
  groups.forEach((grp, i) => {
    const cy = top + i * rowHeight + rowHeight / 2;
    const vals = [...grp.values].sort((a, b) => a - b);
    g += `<text class="bar-label" x="${left - 8}" y="${cy - 6}" text-anchor="end" dominant-baseline="middle">${esc(grp.label)}</text>` +
      `<text class="tick" x="${left - 8}" y="${cy + 10}" text-anchor="end" dominant-baseline="middle">n = ${vals.length}</text>`;
    if (!vals.length) return;
    const q = (p) => { const k = (vals.length - 1) * p, f = Math.floor(k), c = Math.ceil(k); return vals[f] + (vals[c] - vals[f]) * (k - f); };
    const q1 = q(0.25), med = q(0.5), q3 = q(0.75);
    g += `<rect class="iqr" x="${x(q1).toFixed(1)}" y="${cy - 14}" width="${Math.max(1, x(q3) - x(q1)).toFixed(1)}" height="28"><title>${esc(grp.label)} IQR ${fmtDefault(q1)}–${fmtDefault(q3)}</title></rect>` +
      `<line class="median" x1="${x(med).toFixed(1)}" y1="${cy - 18}" x2="${x(med).toFixed(1)}" y2="${cy + 18}"><title>${esc(grp.label)} median ${fmtDefault(med)}</title></line>`;
    // deterministic jitter in 5 lanes by rank
    vals.forEach((v, k) => {
      const lane = (k * 7) % 5 - 2;
      g += `<circle class="dot" cx="${x(v).toFixed(1)}" cy="${(cy + lane * 5).toFixed(1)}" r="2.6" fill="${color}"/>`;
    });
  });
  g += `<text class="tick" x="${left + plotW / 2}" y="${height - 6}" text-anchor="middle">${esc(xLabel)}</text>`;
  return `<svg xmlns="${NS}" class="chart-svg" viewBox="0 0 ${width} ${height}" width="100%" role="img" aria-labelledby="${id}-t${desc ? ` ${id}-d` : ""}">` +
    `<title id="${id}-t">${esc(title || "Strip plot")}</title>${desc ? `<desc id="${id}-d">${esc(desc)}</desc>` : ""}${g}</svg>`;
}

export function histogramSVG(values, opts = {}) {
  const { title, desc = "", width = 270, height = 170, bins = 10, color = "#0072B2", xLabel = "Score (0–1)" } = opts;
  const counts = new Array(bins).fill(0);
  values.forEach((v) => { counts[Math.min(bins - 1, Math.max(0, Math.floor(v * bins)))]++; });
  const left = 34, right = 8, top = 16, bottom = 36;
  const pw = width - left - right, ph = height - top - bottom;
  const max = Math.max(1, ...counts);
  const id = `ch${++uid}`;
  const bw = pw / bins;
  let g = `<line class="axis" x1="${left}" y1="${top + ph}" x2="${left + pw}" y2="${top + ph}"/><line class="axis" x1="${left}" y1="${top}" x2="${left}" y2="${top + ph}"/>`;
  g += `<text class="tick" x="${left - 5}" y="${top + ph}" text-anchor="end" dominant-baseline="middle">0</text><text class="tick" x="${left - 5}" y="${top}" text-anchor="end" dominant-baseline="middle">${max}</text>`;
  counts.forEach((c, i) => {
    const h = (c / max) * ph, x0 = left + i * bw;
    g += `<rect x="${(x0 + 1).toFixed(1)}" y="${(top + ph - h).toFixed(1)}" width="${(bw - 2).toFixed(1)}" height="${h.toFixed(1)}" fill="${color}"><title>${(i / bins).toFixed(1)}–${((i + 1) / bins).toFixed(1)}: ${c} tickets</title></rect>`;
    if (c > 0) g += `<text class="bar-value small" x="${(x0 + bw / 2).toFixed(1)}" y="${(top + ph - h - 4).toFixed(1)}" text-anchor="middle">${c}</text>`;
  });
  [0, 0.5, 1].forEach((t) => { g += `<text class="tick" x="${left + t * pw}" y="${top + ph + 14}" text-anchor="middle">${t}</text>`; });
  g += `<text class="tick" x="${left + pw / 2}" y="${height - 5}" text-anchor="middle">${esc(xLabel)}</text>`;
  return { svg: `<svg xmlns="${NS}" class="chart-svg hist" viewBox="0 0 ${width} ${height}" width="100%" role="img" aria-labelledby="${id}-t${desc ? ` ${id}-d` : ""}"><title id="${id}-t">${esc(title)}</title>${desc ? `<desc id="${id}-d">${esc(desc)}</desc>` : ""}${g}</svg>`, counts, bins };
}

// ---- DOM helpers ----
function tableHTML(caption, headers, rows) {
  return `<table class="chart-table"><caption>${esc(caption)}</caption><thead><tr>${headers.map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>` +
    rows.map((r) => `<tr>${r.map((c, i) => (i === 0 ? `<th scope="row">${esc(c)}</th>` : `<td>${esc(c)}</td>`)).join("")}</tr>`).join("") + `</tbody></table>`;
}
export function badgeHTML(kind) {
  const b = BADGES[kind];
  return `<span class="badge ${b.cls}"><span class="badge-glyph" aria-hidden="true">${b.glyph}</span> ${b.text}</span>`;
}
function figureShell(container, { title, badge, caption, inner, table, note }) {
  const id = `fig${++uid}`;
  const fig = document.createElement("figure");
  fig.className = "chart-figure";
  fig.setAttribute("aria-labelledby", `${id}-h`);
  fig.innerHTML =
    `<div class="chart-head"><h3 id="${id}-h" class="chart-title">${esc(title)}</h3>${badge ? badgeHTML(badge) : ""}</div>` +
    (note ? `<p class="chart-note">${esc(note)}</p>` : "") +
    `<div class="chart-body">${inner}</div>` +
    `<figcaption class="chart-caption">${caption}</figcaption>` +
    (table ? `<details class="chart-details"><summary>Show as table</summary>${table}</details>` : "");
  container.appendChild(fig);
  return fig;
}
function skipped(container, title, why) {
  const p = document.createElement("p");
  p.className = "chart-skipped";
  p.textContent = `${title}: not shown. ${why}`;
  container.appendChild(p);
}

// ---- reusable public charts ----
// opts: {title, badge, caption, desc, color, format, valueHeader, labelHeader, max, sort, outline, note}
export function barChart(container, rows, opts = {}) {
  const norm = normRows(rows);
  if (!norm.length) { skipped(container, opts.title || "Chart", "no data available."); return null; }
  const o = { sort: true, ...opts };
  const sorted = o.sort ? [...norm].sort((a, b) => b.value - a.value) : norm;
  const desc = o.desc || `${sorted[0].label} is highest (${(o.format || fmtDefault)(sorted[0].value)}). ${sorted.length} items.`;
  const svg = barChartSVG(norm, { ...o, desc });
  return figureShell(container, {
    title: o.title, badge: o.badge, note: o.note,
    caption: o.caption || "",
    inner: svg,
    table: tableHTML(o.title, [o.labelHeader || "Item", o.valueHeader || "Value"], sorted.map((r) => [r.label, (o.format || fmtDefault)(r.value)])),
  });
}

export function stripPlot(container, groups, opts = {}) {
  const gs = (groups || []).filter((g) => g && Array.isArray(g.values));
  if (!gs.some((g) => g.values.length)) { skipped(container, opts.title || "Strip plot", "no data available."); return null; }
  const q = (vals, p) => { const v = [...vals].sort((a, b) => a - b); if (!v.length) return NaN; const k = (v.length - 1) * p, f = Math.floor(k), c = Math.ceil(k); return v[f] + (v[c] - v[f]) * (k - f); };
  const desc = opts.desc || gs.map((g) => `${g.label}: n=${g.values.length}, median ${fmtDefault(q(g.values, 0.5))}`).join("; ");
  return figureShell(container, {
    title: opts.title, badge: opts.badge, note: opts.note, caption: opts.caption || "",
    inner: stripPlotSVG(gs, { ...opts, desc }),
    table: tableHTML(opts.title, ["Group", "n", "Q1", "Median", "Q3", "Min", "Max"], gs.map((g) => [
      g.label, g.values.length, ...[0.25, 0.5, 0.75].map((p) => fmtDefault(q(g.values, p))),
      fmtDefault(Math.min(...g.values)), fmtDefault(Math.max(...g.values))])),
  });
}

export function histogram(container, valueSets, opts = {}) {
  // valueSets: [{label, values, color?}] drawn as small multiples in one figure
  const sets = (valueSets || []).filter((s) => isArr(s.values));
  if (!sets.length) { skipped(container, opts.title || "Distribution", "no data available."); return null; }
  const parts = sets.map((s) => histogramSVG(s.values, { title: `${s.label} distribution`, color: s.color, desc: `Histogram of ${s.values.length} tickets, 10 bins.` }));
  const inner = `<div class="hist-grid">` + parts.map((p, i) => `<div class="hist-cell"><div class="hist-label">${esc(sets[i].label)}</div>${p.svg}</div>`).join("") + `</div>`;
  const rows = [];
  for (let b = 0; b < parts[0].bins; b++) rows.push([`${(b / parts[0].bins).toFixed(1)}–${((b + 1) / parts[0].bins).toFixed(1)}`, ...parts.map((p) => p.counts[b])]);
  return figureShell(container, {
    title: opts.title, badge: opts.badge, note: opts.note, caption: opts.caption || "", inner,
    table: tableHTML(opts.title, ["Score range", ...sets.map((s) => `${s.label} (tickets)`)], rows),
  });
}

// ---- Insights page ----
const GROUP_LABEL = { person: "Person", company: "Company", product: "Product", date: "Date", money: "Money", ticket_id: "Ticket ID", order_id: "Order ID", place: "Place", other: "Other" };
const cap = (s) => String(s);

// Entity-group colours default to Okabe-Ito; callers may override with the spaCy displaCy colours.
export function setGroupColors(map) {
  for (const [k, v] of Object.entries(map || {})) if (typeof v === "string" && k in GROUP_COLORS) GROUP_COLORS[k] = v;
}

export function renderInsights(root, summary, tickets) {
  summary = summary || {};
  tickets = Array.isArray(tickets) ? tickets : (tickets && tickets.tickets) || [];
  root.innerHTML = "";
  const cw = root.clientWidth;
  narrowWidth = cw && cw < 600 ? Math.max(260, cw - 36) : null;
  if (!root._chartResize) {
    root._chartResize = true;
    let was = !!narrowWidth, t;
    window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => {
      const w = root.clientWidth, nowNarrow = !!(w && w < 600);
      if (nowNarrow !== was || (nowNarrow && Math.abs(w - 36 - narrowWidth) > 20)) { was = nowNarrow; renderInsights(root, summary, tickets); }
    }, 200); });
  }
  const n = tickets.length || summary.n_tickets || summary.n || 0;
  const nTxt = n ? `n = ${n} tickets` : "n unknown";
  const datasetNote = `${nTxt}; synthetic tickets, dataset priority labels are noisy.`;
  const section = document.createElement("section");
  section.className = "insights";
  section.setAttribute("aria-label", "Dataset insights");
  const grid = document.createElement("div");
  grid.className = "chart-grid";
  section.appendChild(grid);
  root.appendChild(section);

  // 1. bands
  let bandCounts = summary.counts_by_band;
  if (!bandCounts && tickets.length) {
    bandCounts = {};
    tickets.forEach((t) => { const b = t.both && t.both.band; if (b) bandCounts[b] = (bandCounts[b] || 0) + 1; });
  }
  if (bandCounts && Object.keys(bandCounts).length) {
    const rows = BAND_ORDER.map((b) => ({ label: BAND_LABEL[b], value: bandCounts[b] || 0, color: BAND_FILL[b], outline: true }));
    const total = rows.reduce((s, r) => s + r.value, 0);
    const fig = barChart(grid, rows, {
      title: "Tickets by priority band", badge: "both", sort: false, valueHeader: "Tickets",
      labelHeader: "Band", desc: rows.map((r) => `${r.label}: ${r.value}`).join(", "),
      caption: `Count of tickets per computed priority band, ordered critical to low. n = ${total}. Source: NLTK (urgency, tone) + spaCy (entities). Synthetic tickets.`,
    });
    if (fig) fig.classList.add("chart-wide");
  } else skipped(grid, "Tickets by priority band", "summary has no counts_by_band.");

  // 2. top issues
  const issues = summary.both && summary.both.top_issues;
  if (isArr(issues)) {
    // Bars show the ticket count (easy to read); order is the priority-weighted rank (count × mean priority).
    const rows = issues.slice(0, 12).map((r) => (Array.isArray(r) ? { label: r[0], value: Number(r[1]) } : { label: r.topic || r.issue || r.label, value: Number(r.count ?? r.value ?? r.score) }));
    barChart(grid, rows, {
      title: "Top issues", badge: "both", valueHeader: "Tickets", labelHeader: "Issue", color: "#009E73", format: (v) => fmtDefault(v), sort: false,
      desc: issues.slice(0, 12).filter((r) => !Array.isArray(r)).map((r) => `${r.topic}: ${r.count} tickets, mean priority ${r.mean_priority}`).join("; "),
      caption: `Bars = number of tickets with each request topic (spaCy noun chunks). Ordered by priority-weighted rank: ticket count × mean priority score (NLTK + spaCy), so urgent issues rise above merely common ones. ${datasetNote}`,
    });
  } else skipped(grid, "Top issues", "summary has no both.top_issues.");

  // 3. top words
  const terms = summary.nltk && summary.nltk.top_terms;
  if (isArr(terms)) barChart(grid, terms.slice(0, 15), {
    title: "Top words", badge: "nltk", valueHeader: "Occurrences", labelHeader: "Word",
    caption: `Most frequent content words after stopword removal (NLTK FreqDist). ${datasetNote}`,
  }); else skipped(grid, "Top words", "summary has no nltk.top_terms.");

  // 4. key phrases
  const phr = summary.nltk && summary.nltk.key_phrases;
  if (isArr(phr)) barChart(grid, phr.slice(0, 12), {
    title: "Key phrases", badge: "nltk", valueHeader: "Association score", labelHeader: "Phrase", format: (v) => fmtDefault(Math.round(v * 1000) / 1000),
    caption: `Bigram collocations ranked by association score (NLTK collocations). ${datasetNote}`,
  }); else skipped(grid, "Key phrases", "summary has no nltk.key_phrases.");

  // 5. entities
  const ec = summary.spacy && summary.spacy.entity_counts;
  if (ec && Object.keys(ec).length) {
    const rows = (Array.isArray(ec) ? ec : Object.entries(ec)).map((r) => {
      const g = Array.isArray(r) ? r[0] : r.group; const v = Array.isArray(r) ? r[1] : r.count;
      return { label: GROUP_LABEL[g] || g, value: Number(v), color: GROUP_COLORS[g] || GROUP_COLORS.other, outline: true };
    });
    const fig = barChart(grid, rows, {
      title: "Entities by group", badge: "spacy", valueHeader: "Mentions", labelHeader: "Entity group",
      caption: `Entity mentions found by spaCy NER and EntityRuler, by group (each bar has its group name; colour is secondary). ${datasetNote}`,
    });
    const te = summary.spacy.top_entities;
    if (fig && isArr(te)) {
      const items = te.slice(0, 8).map((e) => {
        const text = Array.isArray(e) ? e[0] : e.text, count = Array.isArray(e) ? e[e.length - 1] : e.count, grp = Array.isArray(e) ? "" : (e.group || e.label || "");
        return `<li>${esc(text)}${grp ? ` <span class="ent-group">(${esc(GROUP_LABEL[grp] || grp)})</span>` : ""} <span class="ent-count">${esc(count)}</span></li>`;
      }).join("");
      const d = document.createElement("div");
      d.className = "top-entities";
      d.innerHTML = `<h4>Most-mentioned entities</h4><ul>${items}</ul>`;
      fig.querySelector(".chart-body").appendChild(d);
    }
  } else skipped(grid, "Entities by group", "summary has no spacy.entity_counts.");

  // 6. topics
  const topics = summary.spacy && summary.spacy.top_topics;
  if (isArr(topics)) barChart(grid, topics.slice(0, 12), {
    title: "Request topics", badge: "spacy", valueHeader: "Tickets", labelHeader: "Topic", color: "#D55E00",
    caption: `Noun-chunk topics extracted by spaCy, by ticket count. ${datasetNote}`,
  }); else skipped(grid, "Request topics", "summary has no spacy.top_topics.");

  // 7. frustration / urgency
  const fr = tickets.map((t) => t.nltk && t.nltk.frustration).filter(Number.isFinite);
  const ur = tickets.map((t) => t.nltk && t.nltk.urgency).filter(Number.isFinite);
  if (fr.length || ur.length) {
    const sets = [];
    if (fr.length) sets.push({ label: "Frustration", values: fr, color: "#0072B2" });
    if (ur.length) sets.push({ label: "Urgency", values: ur, color: "#0072B2" });
    const fig = histogram(grid, sets, {
      title: "Frustration and urgency distributions", badge: "nltk",
      caption: `Tickets per score bin (0 to 1). Frustration = VADER negativity, caps and exclamations; urgency = keyword lexicon (NLTK). n = ${fr.length || ur.length}. Synthetic tickets.`,
    });
    if (fig) fig.classList.add("chart-wide");
  } else skipped(grid, "Frustration and urgency distributions", "tickets have no nltk scores.");

  // 8. score by label
  const order = ["low", "medium", "high"];
  const groups = order.map((l) => ({
    label: l[0].toUpperCase() + l.slice(1),
    values: tickets.filter((t) => t.label_priority === l && t.both && Number.isFinite(t.both.priority_score)).map((t) => t.both.priority_score),
  }));
  if (groups.some((g) => g.values.length)) {
    const ev = summary.evaluation || {};
    const sp = ev.spearman ?? (ev.metrics && ev.metrics.spearman), auc = ev.auc ?? ev.roc_auc ?? (ev.metrics && ev.metrics.auc);
    const stats = [Number.isFinite(sp) ? `Spearman ρ = ${sp.toFixed(2)}` : "", Number.isFinite(auc) ? `AUC = ${auc.toFixed(2)}` : ""].filter(Boolean).join(", ");
    const fig = stripPlot(grid, groups, {
      title: "Priority score by dataset label", badge: "eval", xMax: 100,
      caption: `Each dot is one ticket (n = ${groups.reduce((s, g) => s + g.values.length, 0)}); box = interquartile range, line = median. ${stats ? stats + ". " : "Evaluation metrics not available yet. "}Caveat: synthetic tickets; dataset priority labels are noisy.`,
    });
    if (fig) fig.classList.add("chart-wide");
  } else skipped(grid, "Priority score by dataset label", "no tickets with both a dataset label and a priority score.");
  return section;
}
