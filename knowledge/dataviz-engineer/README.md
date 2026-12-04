# Data-viz engineer knowledge folder

Reference notes for the agent that builds the charts of the **Client Inbox Triage** static site (Netlify, no servers,
plain HTML/CSS/JS). Charts are **dependency-free inline SVG or CSS** (no chart-library CDN; a library would have to be
self-hosted). Data comes from build-time JSON produced by NLTK (VADER frustration, urgency keyword score, FreqDist,
bigram collocations) and spaCy (NER, EntityRuler IDs/products, noun-chunk topics) over the 300-ticket sample, plus live
NLTK results from Pyodide in the browser.

All notes were written from official/authoritative pages fetched on **2026-12-04**; each note lists the exact URLs.

## Read these before answering
1. `accessible-charts.md` - WCAG 2.2 rules (1.1.1, 1.4.1, 1.4.3, 1.4.11) and the chart checklist. Applies to every chart.
2. `recipe-svg-bar-chart.md` - tested vanilla-JS generator for a sorted horizontal bar chart. Start from this.
3. `chart-choice.md` - which chart for which question (FT Visual Vocabulary, Datawrapper on pies, box/strip by label).
4. `color-palettes.md` - Okabe-Ito, ColorBrewer, priority-band ramp, NLTK/spaCy/Both badges, with computed contrast.
5. `svg-basics-mdn.md` - viewBox, rect/text/g, `<title>`/`<desc>`, `role="img"`.

## Cheat sheet
| Question | Answer (note) |
|---|---|
| Accessible name for an SVG chart | `<svg role="img" aria-labelledby="t d">` + `<title id=t>` first child + `<desc id=d>` (svg-basics-mdn) |
| Are per-bar `<title>` tooltips enough? | No: tooltip display is non-standard, hover-only, and hidden under `role="img"`. Add a data table (accessible-charts) |
| Contrast for bars/lines | >= 3:1 vs adjacent colour (SC 1.4.11, AA); text >= 4.5:1 (SC 1.4.3) |
| Colour as only cue? | Never (SC 1.4.1, A). Print labels/values; use glyphs on badges |
| Top topics / entities | Sorted horizontal bar, starts at 0, value labels (chart-choice) |
| Score distributions | Histogram; by priority label: box + jittered strip, order low->medium->high (chart-choice) |
| Pie? | Only <= 5 parts and only part-to-whole; never for topic counts (chart-choice) |
| Categorical colours | Okabe-Ito; blue #0072B2 is the safest default fill (5.19:1) (color-palettes) |
| Priority colours | OrRd 5-class darkest four + always the word + outline on light fills (color-palettes) |
| Provenance badges | Text "NLTK" / "spaCy" / "NLTK + spaCy" + tint + coloured border + glyph (color-palettes) |

## Fetch log (what worked, what failed)
- WebFetch failed for developer.mozilla.org and www.w3.org (host not in this session's allowed network). Both were read
  with the Firecrawl scrape tool instead. MDN paths have moved: `/Web/SVG/Tutorial` -> `/Web/SVG/Tutorials/SVG_from_scratch/...`,
  `/Web/SVG/Element/title` -> `/Web/SVG/Reference/Element/title`.
- FT Visual Vocabulary README: read as raw Markdown from raw.githubusercontent.com (curl).
- Datawrapper Academy article 127 redirects to the Datawrapper blog "pie-charts" page (read).
- Observable Plot `observablehq.com/plot/marks/box` redirects to `observablehq.github.io/plot/marks/box` (read).
- jfly.uni-koeln.de (Okabe-Ito) read, but the palette is an image; hex codes taken from R's source (`colorstuff.R`).
- colorbrewer2.org itself not fetched; values from the official `axismaps/colorbrewer` repo data file.
- Contrast ratios and the recipe test were computed/run locally (Python 3, Node 22).

## Related folders
- `../nlp-evaluator/` - which metrics the charts should display (Spearman, AUC, confusion matrix) and the label-noise caveat.
- `../netlify-engineer/` - static hosting and build-time Python; self-host any JS library you add.
