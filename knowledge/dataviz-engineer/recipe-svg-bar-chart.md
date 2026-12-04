# Recipe: dependency-free horizontal bar chart as accessible SVG

Source (patterns from, read 2026-12-04):
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/title (title = accessible name / tooltip, first child)
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/img_role (`role="img"` + label on outer `<svg>`)
- https://developer.mozilla.org/en-US/docs/Web/SVG/Tutorials/SVG_from_scratch/Positions (viewBox / user units)
- https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary ("Ordered bar", bars start at 0)
- https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html (3:1 for graphical objects)

**Tested**: the code below was run with Node v22.23.5 on 2026-12-04 against the assertions in the test block
("all assertions passed"), and the output was parsed as well-formed XML with Python's `xml.etree`.
No dependencies; works as a browser `<script>` or a Node module (e.g. to pre-render SVG at build time).

## Code (`chart-bar.js`)
```js
// Dependency-free horizontal bar chart -> SVG string. Works in browser and Node.
function escapeXml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[c]);
}

let _uid = 0;
function horizontalBarChartSVG({
  data,                       // [{label: "Billing", value: 42}, ...]
  title,                      // short accessible name (required)
  desc = "",                  // longer description / key takeaway
  width = 480,
  barHeight = 22,
  gap = 8,
  labelWidth = 140,           // space for category labels on the left
  valueWidth = 48,            // space for value labels on the right
  color = "#0072B2",          // Okabe-Ito blue: >= 3:1 on white
  sort = true,                // sorted bars read faster (FT "ordered bar")
  format = (v) => String(v),
}) {
  if (!title) throw new Error("title is required for an accessible chart");
  const rows = sort ? [...data].sort((a, b) => b.value - a.value) : data;
  const max = Math.max(0, ...rows.map((d) => d.value));
  const plotW = width - labelWidth - valueWidth;
  const height = rows.length * (barHeight + gap) + gap;
  const id = `bar${++_uid}`;
  const scale = (v) => (max > 0 ? (v / max) * plotW : 0);   // axis starts at 0

  const bars = rows.map((d, i) => {
    const y = gap + i * (barHeight + gap);
    const w = Math.max(0, scale(d.value));
    const cy = y + barHeight / 2;
    return `<g>` +
      `<title>${escapeXml(d.label)}: ${escapeXml(format(d.value))}</title>` +
      `<text x="${labelWidth - 6}" y="${cy}" text-anchor="end" dominant-baseline="middle">${escapeXml(d.label)}</text>` +
      `<rect x="${labelWidth}" y="${y}" width="${w.toFixed(1)}" height="${barHeight}" fill="${color}"></rect>` +
      `<text x="${(labelWidth + w + 4).toFixed(1)}" y="${cy}" dominant-baseline="middle">${escapeXml(format(d.value))}</text>` +
      `</g>`;
  }).join("");

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" ` +
    `width="100%" role="img" aria-labelledby="${id}-t${desc ? ` ${id}-d` : ""}" ` +
    `font-family="system-ui, sans-serif" font-size="13" fill="#1a1a1a">` +
    `<title id="${id}-t">${escapeXml(title)}</title>` +
    (desc ? `<desc id="${id}-d">${escapeXml(desc)}</desc>` : "") +
    bars + `</svg>`;
}

if (typeof module !== "undefined") module.exports = { horizontalBarChartSVG, escapeXml };
```

## Usage in the page
```html
<figure>
  <div id="topics-chart"></div>
  <figcaption>Most frequent topics (spaCy noun chunks), 300-ticket sample.</figcaption>
  <!-- plus a <table> with the same numbers: see accessible-charts.md -->
</figure>
<script src="chart-bar.js"></script>
<script>
  document.getElementById("topics-chart").innerHTML = horizontalBarChartSVG({
    title: "Most frequent topics",
    desc: `${topics[0].text} is the most frequent topic (${topics[0].count} tickets).`, // topics pre-sorted
    data: topics.map((t) => ({ label: t.text, value: t.count })),  // topics from the build-time JSON
  });
</script>
```

## Test (`test_chart-bar.js`, run with `node test_chart-bar.js`)
```js
const assert = require("node:assert/strict");
const { horizontalBarChartSVG } = require("./chart-bar.js");
const svg = horizontalBarChartSVG({
  title: "Top issues by ticket count",
  desc: "Billing is the most common issue (42 tickets).",
  data: [{ label: "Login", value: 17 }, { label: "Billing & <refunds>", value: 42 }, { label: "Outage", value: 0 }],
});
assert.match(svg, /^<svg xmlns="http:\/\/www.w3.org\/2000\/svg"/);
assert.match(svg, /role="img"/);
assert.match(svg, /aria-labelledby="bar1-t bar1-d"/);
assert.match(svg, /<title id="bar1-t">Top issues by ticket count<\/title>/);
assert.ok(svg.indexOf("<title") < svg.indexOf("<desc"), "title is first child");
assert.ok(svg.includes("Billing &amp; &lt;refunds&gt;"), "labels escaped");
const order = [...svg.matchAll(/<title>([^:<]+):/g)].map((m) => m[1]);
assert.deepEqual(order, ["Billing &amp; &lt;refunds&gt;", "Login", "Outage"], "sorted desc");
const widths = [...svg.matchAll(/<rect [^>]*width="([\d.]+)"/g)].map((m) => +m[1]);
assert.deepEqual(widths, [292, +(17 / 42 * 292).toFixed(1), 0]);
assert.throws(() => horizontalBarChartSVG({ data: [] }), /title is required/);
const empty = horizontalBarChartSVG({ title: "Empty", data: [{ label: "A", value: 0 }] });
assert.ok(!empty.includes("NaN"));
console.log("all assertions passed");
```

Output generated for the test data (abridged to the first bar):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 98" width="100%" role="img" aria-labelledby="bar1-t bar1-d" font-family="system-ui, sans-serif" font-size="13" fill="#1a1a1a"><title id="bar1-t">Top issues by ticket count</title><desc id="bar1-d">Billing is the most common issue (42 tickets).</desc><g><title>Billing &amp; &lt;refunds&gt;: 42</title><text x="134" y="19" text-anchor="end" dominant-baseline="middle">Billing &amp; &lt;refunds&gt;</text><rect x="140" y="8" width="292.0" height="22" fill="#0072B2"></rect><text x="436.0" y="19" dominant-baseline="middle">42</text></g>...</svg>
```

## Design choices
- Sorted descending by default (FT "ordered bar"); pass `sort: false` for ordinal categories (priority, score bins).
- Linear scale from 0 to max (bars must start at 0). All-zero data gives zero-width bars, never `NaN`.
- Default fill Okabe-Ito blue `#0072B2` (5.19:1 on white) satisfies 1.4.11; text `#1a1a1a` (17.4:1) satisfies 1.4.3.
- Each bar shows its value as text, so colour carries no unique information (1.4.1).
- Labels are XML-escaped: subjects/entities are data, and a raw `<` or `&` would break the SVG.

## Gotchas
- `role="img"` hides per-bar `<title>` from screen readers; still render the HTML table.
- Long labels are not wrapped or truncated; raise `labelWidth` or truncate with an ellipsis before calling.
- The value label is drawn right of the bar; `valueWidth` must fit the widest formatted value or it overflows the viewBox.
- `_uid` is module-level; ids stay unique per page load, but pre-rendered SVGs from Node all start at `bar1`.
  Pass distinct prefixes if you inline several pre-rendered charts into one page.
- Uses `innerHTML`; only safe because every interpolated value goes through `escapeXml` (colour/numbers are ours).
