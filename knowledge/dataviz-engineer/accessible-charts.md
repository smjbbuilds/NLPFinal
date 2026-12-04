# Accessible charts: WCAG 2.2 rules that apply to our SVG charts

Source (read 2026-12-04 via Firecrawl; WebFetch to www.w3.org was blocked by this session's network policy):
- https://www.w3.org/TR/WCAG22/ (normative text of SC 1.1.1, 1.4.1, 1.4.3, 1.4.11)
- https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html
- https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html (Graphical Objects, "Required for understanding", pie/line chart figures)
- https://www.w3.org/WAI/tutorials/images/complex/
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/img_role

## The four success criteria (quoted from WCAG 2.2)
| SC | Level | Normative text (abridged only where marked ...) |
|---|---|---|
| 1.1.1 Non-text Content | A | "All non-text content that is presented to the user has a text alternative that serves the equivalent purpose, except for the situations listed below." |
| 1.4.1 Use of Color | A | "Color is not used as the only visual means of conveying information, indicating an action, prompting a response, or distinguishing a visual element." |
| 1.4.3 Contrast (Minimum) | AA | Text and images of text have a contrast ratio of at least **4.5:1**; large-scale text (at least 18 pt, or 14 pt bold) at least **3:1**. |
| 1.4.11 Non-text Contrast | AA | "The visual presentation of the following have a contrast ratio of at least 3:1 against adjacent color(s): User Interface Components ... Graphical Objects: Parts of graphics required to understand the content, except when a particular presentation of graphics is essential to the information being conveyed." |

Contrast ratio (WCAG definition) = (L1 + 0.05) / (L2 + 0.05), L = relative luminance of the lighter/darker colour.
The Understanding doc says 3:1 is a **threshold, do not round** (2.999:1 fails).

## What the Understanding docs say about charts
- **Graphical object** = "the important parts of a more complex diagram such as each line in a graph".
  Lines/bars need 3:1 **against their background**; if they barely overlap they do not need 3:1 against
  each other (line-chart figure 20).
- **Pie chart** (figure 21): slices must be distinguishable from each other; small white gaps between slices and
  a dark outline around light slices are the shown passing technique.
- **Not "required for understanding"** (so 1.4.11 does not bite) when: text labels *and* values are drawn on the
  chart; the graphic is decorative; **the information is available in another form, such as a table**; or the
  essential exception applies. Text inside the graphic must still meet 1.4.3.
- **Hover/focus**: the un-hovered default state must already have sufficient contrast or text; extra detail may
  appear on hover/focus.
- **Infographics** often fail 1.1.1, 1.4.1, 1.4.3 and 1.4.5; using real text for values and providing a long
  description reduces the number of graphical objects that need contrast.
- **Use of Color note**: colours that differ in lightness count as an extra visual cue *if* they reach 3:1
  against each other; but if the user must identify a **specific hue** (e.g. "green = valid"), an additional
  indicator is required regardless. 1.4.1 targets sighted colour-blind users and requires a **visible** alternative
  to colour, so an `aria-label` alone does not satisfy it.

## Text alternatives for complex images (WAI tutorial)
- Complex images such as charts need a **two-part** alternative: a short description (the accessible name) plus a
  **long description** with "scales, values, relationships and trends".
- Ways to provide the long description: (1) a text link next to the image to a section/page with it; (2) say where it
  is in the short alt; (3) wrap image + description in `<figure>`/`<figcaption>` (add `role="group"` for old browsers);
  (4) `aria-describedby` pointing at on-page text. **Caveat**: `aria-describedby` content is read as one flat paragraph,
  so headings and tables inside it lose their structure; use it only for text-only descriptions.
- Make long descriptions visible to everyone, and summarise the point in the surrounding text
  ("The chart shows that high-priority tickets score higher on urgency").

## Checklist for every chart in the app
1. `<svg role="img" aria-labelledby="t d">` with `<title>` (what) and `<desc>` (main takeaway). (MDN img role: name required.)
2. A real `<table>` with the same numbers directly after the chart (visible, or in a `<details>` disclosure), with
   `<caption>`, `<th scope="col">` headers. This satisfies 1.1.1 and takes the chart out of 1.4.11's "required" scope.
3. Direct text labels on bars (category + value) so colour is never the only key (1.4.1).
4. Fills/strokes that carry meaning: >= 3:1 against the background (1.4.11). All text >= 4.5:1 (1.4.3).
5. Categorical series: also vary pattern/shape/position or label directly; legends are a last resort.
6. Never rely on hover tooltips (`<title>`) for information that is not also in the table/labels.

```html
<figure role="group" aria-labelledby="cap-urg">
  <svg role="img" aria-labelledby="u-t u-d" viewBox="0 0 480 120">...</svg>
  <figcaption id="cap-urg">Mean urgency score by labelled priority (n = 300).</figcaption>
  <details><summary>Show data table</summary>
    <table><caption>Mean urgency score by priority</caption>
      <tr><th scope="col">Priority</th><th scope="col">n</th><th scope="col">Mean score</th></tr>
      <tr><td>high</td><td>125</td><td>0.41</td></tr>  <!-- example numbers -->
    </table>
  </details>
</figure>
```

## Gotchas
- `role="img"` makes all SVG children presentational: per-bar `<title>`s are invisible to screen readers; the table is the accessible data.
- Light sequential fills (e.g. ColorBrewer OrRd light end, about 1.1:1 on white) fail 1.4.11: add a dark 1px stroke or rely on text labels + table.
- Grey axis text: `#767676` on white is about 4.54:1 (just passes 4.5); anything lighter fails 1.4.3.
- Thin lines render fainter due to anti-aliasing; the Understanding doc encourages avoiding very thin meaningful lines.
- Colour-only "red = high priority" badges fail 1.4.1. Always print the word ("High").
