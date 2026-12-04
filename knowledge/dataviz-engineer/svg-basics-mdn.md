# SVG basics for hand-built charts (MDN)

Source (read 2026-12-04 via Firecrawl; direct WebFetch to developer.mozilla.org was blocked by this session's network policy):
- https://developer.mozilla.org/en-US/docs/Web/SVG/Tutorials/SVG_from_scratch/Positions (the old `/Web/SVG/Tutorial` path now lives under `/Web/SVG/Tutorials/SVG_from_scratch/`)
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/title (old path `/Web/SVG/Element/title` moved under `/Reference/`)
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/text
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/rect
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/g
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/viewBox
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/img_role

Context: the Triage app is a static Netlify site with no chart library CDN, so every chart is inline SVG
(or CSS) built by our own JS. See `recipe-svg-bar-chart.md` for a tested generator.

## Coordinate system and viewBox
- Origin (0,0) is the **top-left**; x grows to the right, **y grows downward** (MDN "Positions"). A bar chart
  therefore computes `y` per row from the top; a vertical column chart must compute `y = baseline - height`.
- Values in `x`, `y`, `width`, `height` are unitless **user units**. Without `viewBox`, 1 user unit = 1 CSS px.
- `viewBox="min-x min-y width height"` defines the user coordinate system that is mapped onto the viewport.
  MDN example: `<svg width="200" height="200" viewBox="0 0 100 100">` renders each user unit as 2x2 CSS px.
- Practical pattern: draw in a fixed coordinate space (e.g. `viewBox="0 0 480 H"`) and let CSS set the
  rendered size (`width="100%"`), so the chart scales with its container without recomputing coordinates.

## Elements we use
| Element | What it does (MDN) | Chart use |
|---|---|---|
| `<rect x y width height rx ry>` | basic shape; `rx`/`ry` round the corners | bars, legend swatches, heat-map cells |
| `<text x y>` | draws text as a graphics element; text **must** be inside `<text>` to render; no automatic wrapping | category labels, value labels, axis ticks |
| `<g>` | container that groups elements; presentation attributes (fill, font-size...) are inherited by children; `transform` applies to all children | one `<g>` per bar (rect + labels + tooltip), axis groups |
| `<title>` | "accessible, short-text description" of a container or graphics element; not rendered, **browsers usually show it as a tooltip** | per-bar tooltip "Billing: 42" and the chart's accessible name |
| `<desc>` | longer description (see also link on the title page) | key takeaway sentence |

Text alignment attributes (`text-anchor="end"` to right-align labels against the bar start, and
`dominant-baseline="middle"` to vertically centre on a row) are standard SVG presentation attributes.

## Accessible naming
- MDN `<title>`: "For backward compatibility with SVG 1.1, `<title>` elements should be the first child
  element of their parent." If visible text already names the element, MDN recommends referencing it with
  `aria-labelledby` instead of a `<title>`.
- MDN ARIA `img` role: put `role="img"` on the outer `<svg>` and give it a label, so screen readers treat the
  chart as **one** image rather than reading every child node. An accessible name is **required**: use
  `aria-labelledby` if a visible label exists, otherwise `aria-label`.
- With `role="img"` **all descendants become presentational**, so per-bar `<title>` tooltips are for mouse
  users only; screen-reader users need the data in a table or text (see `accessible-charts.md`).

```html
<figure>
  <svg viewBox="0 0 480 98" width="100%" role="img" aria-labelledby="c1-t c1-d">
    <title id="c1-t">Top issues by ticket count</title>
    <desc id="c1-d">Billing is the most common issue (42 tickets).</desc>
    <g>
      <title>Billing: 42</title>
      <text x="134" y="19" text-anchor="end" dominant-baseline="middle">Billing</text>
      <rect x="140" y="8" width="292" height="22" fill="#0072B2"></rect>
    </g>
  </svg>
  <figcaption>Ticket counts by issue (300-ticket sample). Data table below.</figcaption>
</figure>
```

## Gotchas
- **Tooltip display via `<title>` is marked "Non-standard"** in MDN's compat table (though supported in all
  major browsers). Do not put information *only* in the tooltip; hover is unavailable on touch and keyboard.
- `<title>` must be the **first child** of its parent element, or older UAs may ignore it.
- `id`s used by `aria-labelledby` must be **unique per page**; generate a prefix per chart instance.
- SVG text does not wrap. Truncate long labels (and keep the full label in `<title>`) or widen the label gutter.
- Escape `& < > " '` in any label inserted into SVG markup; ticket subjects and entity text are user data.
- Creating SVG via DOM requires `document.createElementNS("http://www.w3.org/2000/svg", "rect")`;
  `createElement("rect")` produces an inert HTML element. String templates + `innerHTML` avoid this.
- `role="img"` hides children from assistive tech, so do not put focusable/interactive controls inside it.
