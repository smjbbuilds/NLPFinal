# Chart choice for the Triage dashboard

Source (read 2026-12-04):
- https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary (README read as raw text from
  https://raw.githubusercontent.com/Financial-Times/chart-doctor/main/visual-vocabulary/README.md)
- https://academy.datawrapper.de/article/127-what-to-consider-when-creating-a-pie-chart (redirects to
  https://www.datawrapper.de/blog/pie-charts, "What to consider when creating pie charts")
- https://observablehq.com/plot/marks/box (redirects to observablehq.github.io/plot/marks/box)

We use these as design guidance only. Observable Plot is NOT loaded (no CDN rule); its box-mark definition is the
reference for what our hand-built SVG box/strip plot should show.

## FT Visual Vocabulary: pick by the relationship you want to show
| FT category | FT definition (quoted/paraphrased) | Recommended forms (FT wording) | Our use |
|---|---|---|---|
| **Magnitude** | "Show size comparisons ... Usually these show a 'counted' number" | Bar: "Good when the data are not time series and labels have long category names"; Column: "Must always start at 0 on the axis" | Ticket count per topic / entity type / queue |
| **Ranking** | "Use where an item's position in an ordered list is more important than its absolute or relative value" | Ordered bar: "Standard bar charts display the ranks of values much more easily when sorted into order"; Lollipop; Dot strip plot | Top keywords (FreqDist), top bigram collocations, top noun-chunk topics |
| **Distribution** | "Show values in a dataset and how often they occur" | Histogram: "keep the gaps between columns small to highlight the 'shape'"; Boxplot: "Summarise multiple distributions by showing the median (centre) and range"; Dot strip plot: "Good for showing individual values ... can be a problem when too many dots have the same value"; Violin | VADER compound / frustration and urgency score distributions |
| **Part-to-whole** | "Show how a single entity can be broken down into its component elements. If the reader's interest is solely in the size of the components, consider a magnitude-type chart instead." | Pie: "difficult to accurately compare the size of the segments"; Stacked column: "difficult to read with more than a few components" | Priority mix (3 classes) at most |
| **Correlation** | "Show the relationship between two or more variables ... readers will assume the relationships ... to be causal" | Scatterplot | Frustration vs urgency score |
| **Deviation** | variations (+/-) from a reference point; "Can also be used to show sentiment" | Diverging bar | VADER compound (neg <-> pos) per ticket or per queue |

## Pie charts (Datawrapper)
- "Pie charts work best if you only have a few values - five max." More than five: use stacked bar/column.
- "Pie charts are not the best choice if you want readers to compare the size of shares" - use bars instead.
- Only two values: just state the number. One pie = one total; to compare two totals, use a stacked bar.
- Use one highlight colour and shades of one hue for the rest, not rainbow colours.
=> For our topic/entity counts (10+ categories) **never use pie**; use a sorted horizontal bar.

## Box / strip plot of score by priority label (Observable Plot box mark definition)
The box mark is "a rule representing the extreme values (not including outliers), a bar representing the
interquartile range (trimmed to the data), a tick representing the median value, and a dot representing
outliers". The secondary (grouping) dimension must be ordinal. Our dependency-free version: one row per
priority (low/medium/high, in that order, not alphabetical), IQR box, median tick, plus jittered dots
(strip plot) because n per group is small (46/129/125 in our sample) and every ticket can be shown.

```js
// Quartiles with linear interpolation (same as numpy's default 'linear' method).
function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q, lo = Math.floor(pos), hi = Math.ceil(pos);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}
function boxStats(values) {
  const s = [...values].sort((a, b) => a - b);
  const q1 = quantile(s, 0.25), med = quantile(s, 0.5), q3 = quantile(s, 0.75), iqr = q3 - q1;
  const inside = s.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr); // Tukey 1.5*IQR whiskers
  return { q1, med, q3, lo: inside[0], hi: inside[inside.length - 1],
           outliers: s.filter((v) => v < q1 - 1.5 * iqr || v > q3 + 1.5 * iqr), n: s.length };
}
```
(The 1.5 x IQR whisker rule is the conventional Tukey choice; the Observable page fetched does not state the factor.)

## Decision table for this project
| Question on the dashboard | Chart | Why |
|---|---|---|
| Which topics/entities are most common? | Sorted horizontal bar, value labels | Ranking + magnitude, long labels (FT) |
| How are frustration / urgency scores distributed? | Histogram (fixed bins, e.g. 0.1 width) | Distribution shape (FT) |
| Does urgency score rise with labelled priority? | Box + jittered strip per priority, ordered low->high | Compare distributions by group; shows label noise honestly |
| Confusion of score bands vs labels | 3x3 table/heat-map with numbers in each cell | Numbers carry the info; colour is secondary |
| NLTK vs spaCy vs Both provenance counts | Grouped/stacked bar with text labels | <= 3 parts, comparisons across topics |
| Share of high/medium/low | Single 100% stacked bar or plain numbers | 3 parts only; pie acceptable but bars compare better |

## Gotchas
- Bars must start at zero (FT: "Must always start at 0"); dot/lollipop/box plots need not.
- Sort categorical bars by value unless the categories are ordinal (priority, score bins), which keep their natural order.
- Histograms: state the bin width and keep it fixed between panels; varying bins change the apparent shape.
- Strip plots: jitter vertically and use semi-transparent dots; FT warns many identical values overplot (VADER returns 0.0 for many neutral texts).
- With n = 46 in `low`, quartiles are noisy; print n per group next to each box.
