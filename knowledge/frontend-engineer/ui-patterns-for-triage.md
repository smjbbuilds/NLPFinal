# UI patterns for the triage inbox (sorting, filters, badges, loading, privacy)

**PROJECT-SPECIFIC** practical notes. Facts are taken from (fetched 2026-12-04):
- https://www.w3.org/WAI/ARIA/apg/patterns/table/examples/sortable-table/ (sortable headers)
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Guides/Live_regions (status updates)
- https://www.w3.org/TR/WCAG22/ (1.4.1 Use of Color, 2.5.8 Target Size, 4.1.3 Status Messages)
- Pyodide sizes measured in `../pyodide-engineer/downloading-and-deploying.md`

Written: 2026-12-04. Plain HTML/CSS/JS, no framework.

## Data assumption

Build writes `data/tickets.json` (docs/04): one record per ticket with scores. Shape used below
(confirm against the real build output): `{ id, received_at, subject, body, priority_score (0-100),
band, urgency, compound, entities: [...] }`.

## Sorting by priority score

```js
const BAND_ORDER = { critical: 0, high: 1, medium: 2, low: 3 };
function sortTickets(list, key = "priority_score", dir = "descending") {
  const sign = dir === "ascending" ? 1 : -1;
  return [...list].sort((a, b) =>
    sign * (a[key] - b[key]) ||                       // numeric, not string, compare
    a.received_at.localeCompare(b.received_at) ||     // tie-break: older first (ISO 8601 strings)
    String(a.id).localeCompare(String(b.id)));        // fully deterministic
}
```
- Default view: priority descending. Header buttons toggle direction; set `aria-sort` on that `<th>` only
  and remove it from the others (APG). Keep arrows in `aria-hidden` spans.
- Re-render the `<tbody>` only; keep focus on the header button that was pressed.

## Filter chips

Use native checkboxes styled as chips - native semantics, keyboard and state for free (APG warns
"No ARIA is better than Bad ARIA").
```html
<fieldset class="chips"><legend>Show priority</legend>
  <label><input type="checkbox" name="band" value="critical" checked> Critical</label>
  <label><input type="checkbox" name="band" value="high" checked> High</label>
  <label><input type="checkbox" name="band" value="medium" checked> Medium</label>
  <label><input type="checkbox" name="band" value="low" checked> Low</label>
</fieldset>
<p id="inbox-count" role="status" aria-live="polite"></p>
```
```js
function applyFilters() {
  const bands = new Set([...document.querySelectorAll("input[name=band]:checked")].map((i) => i.value));
  const shown = tickets.filter((t) => bands.has(t.band));
  renderRows(sortTickets(shown, sortKey, sortDir));
  countEl.textContent = `Showing ${shown.length} of ${tickets.length} tickets`;   // polite, short
}
```
- Chip hit area at least 24 x 24 CSS px (WCAG 2.5.8); make the whole label clickable.
- Selected state must be visible without color (checkmark or bold border), WCAG 1.4.1.
- Empty result: render a row "No tickets match these filters" plus a "Show all" button.

## Badge bands (critical / high / medium / low)

- Thresholds are a product decision; keep them in ONE place shared with the build (e.g. in tickets.json or
  `triage_core.py`), never hard-coded separately in JS and Python.
- Badge = text label + icon + color (accessible palette in accessibility.md). Screen readers read the label.
- Optional: show the numeric score next to the badge (`87`) so sort order is understandable.

## Loading states

1. **Inbox JSON**: show "Loading inbox…" (status region) and a fixed-height placeholder table so layout does
   not jump; on error show a `role="alert"` message with a retry button (fetch-json-mdn.md).
2. **Analyzer (Pyodide)**: the first analysis downloads ~15.0 MB (~7.8 MB if gzip-served) of runtime and
   wheels plus 231 KB NLTK data; it measured ~3 s to first answer from localhost - real networks will be slower.
   - Do not boot on page load; boot when the analyze box gets focus (or on first submit).
   - Say it up front: "First use downloads about 8-15 MB; later visits use your browser cache."
   - Map worker stages to short status texts: runtime -> packages -> data -> ready.
   - Disable the Analyze button while booting *and say why* in the status text; re-enable on ready/error.
   - Indeterminate `<progress>` is fine visually; the status text is what AT users hear.
   - On `fatal`/`error`: "Analyzer could not load (reason). The inbox still works." Keep the inbox usable.

## No tracking / privacy

- No analytics, tag managers, session replay, or third-party fonts/scripts. Self-host Pyodide instead of
  the jsDelivr CDN so no visitor request goes to a third party.
- User text in the analyze box stays in the browser: no `fetch`/beacon with it, no `localStorage`; say so
  next to the box ("Analyzed in your browser. Nothing is sent or stored.").
- Do not put ticket text or user text in URLs (query/hash) - they end up in history and logs.
- Dataset is CC BY-NC 4.0 sample data (docs/README.md): show a small attribution in the footer.

## Gotchas

- `Array.prototype.sort` with string scores sorts "100" before "9" - make sure scores are numbers in JSON.
- Re-announcing the full table on every filter change is noisy; announce only the count.
- Sticky table headers can hide focused rows (WCAG 2.4.11); add `scroll-padding-top`.
- Keep inbox scores (build-time) and live-box scores (Pyodide) from the same Python code and NLTK 3.9.4.
- Never `innerHTML` ticket fields when building rows (safe-html.md).
