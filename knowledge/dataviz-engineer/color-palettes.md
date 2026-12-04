# Colour palettes (colour-blind safe, WCAG-checked)

Source (read 2026-12-04):
- https://jfly.uni-koeln.de/color/ (Okabe & Ito, "Color Universal Design (CUD) - How to make figures and presentations
  that are friendly to Colorblind people", via Firecrawl). The page shows the palette only as an image (Fig. 16), so the
  hex values were taken from R's reference implementation, which cites Okabe & Ito:
  https://github.com/wch/r-source/blob/7fd1e320e14176c110fbd33331ac11bcf606f82d/src/library/grDevices/R/colorstuff.R (lines 277-281)
- https://colorbrewer2.org - the site itself was NOT fetched (not attempted after other hosts were blocked); scheme values and
  colour-blind flags were read from ColorBrewer's own data file in the official repo:
  https://raw.githubusercontent.com/axismaps/colorbrewer/master/colorbrewer_schemes.js
- Contrast ratios below were computed locally with the WCAG 2.2 relative-luminance formula (see accessible-charts.md).

## Okabe-Ito categorical palette (R `palette.colors(palette = "Okabe-Ito")`)
| Name | Hex | Contrast vs white | Use as bar fill on white? |
|---|---|---|---|
| black | #000000 | 21.0 | yes |
| orange | #E69F00 | 2.25 | only with dark outline or direct labels |
| sky blue | #56B4E9 | 2.31 | only with outline/labels |
| bluish green | #009E73 | 3.42 | yes (>= 3:1) |
| yellow | #F0E442 | 1.32 | no (backgrounds/highlights only) |
| blue | #0072B2 | 5.19 | yes; also OK for text (>= 4.5) |
| vermillion | #D55E00 | 3.87 | yes for shapes; NOT for small text (< 4.5) |
| reddish purple | #CC79A7 | 3.06 | yes, barely |
| grey | #999999 | 2.85 | no for meaningful marks |

Okabe & Ito's design notes (jfly page): vermilion instead of pure red (visible to protanopes); bluish green so it is not
confused with red/brown; reddish purple instead of violet; yellow-green avoided; "For thin lines and small objects, use
darker blue and orange ... [rather] than sky blue and yellow"; alternate warm and cool colours; avoid low-saturation /
low-brightness combinations; don't refer to objects only by colour name ("this red cell") - also say shape/position.

## ColorBrewer options (from colorbrewer_schemes.js)
- **Dark2** (qualitative): #1B9E77 #D95F02 #7570B3 #E7298A ... `blind` flags `[1,2,2,2,0,0]` = colour-blind safe at
  3 classes, "maybe" at 4-6. **Set2** has the same 3-class-only safety. So for > 3 categories prefer Okabe-Ito + labels.
- **OrRd** (sequential, `blind: [1]` = safe for all class counts). 4-class: #fef0d9 #fdcc8a #fc8d59 #d7301f.
- **Reds** 4-class: #fee5d9 #fcae91 #fb6a4a #cb181d (also sequential, blind-safe).

## Priority bands (ordinal): critical > high > medium > low
Our sample has only low/medium/high, but other datasets add critical, so define 4. Use a **single-hue sequential**
ramp so order is readable by lightness, and always print the word. Fills = the darkest 4 steps of
**OrRd 5-class** (`#fef0d9 #fdcc8a #fc8d59 #e34a33 #b30000`, skipping the near-white first step).

| Band | Fill | Contrast vs white | Text on fill | Extra cue |
|---|---|---|---|---|
| critical | #b30000 | 7.20 | white (7.20) | "Critical" label, `!!` icon |
| high | #e34a33 | 3.97 | put label outside the fill (white 3.97, #1a1a1a 4.39: both < 4.5; OK only as large/bold text) | "High" label |
| medium | #fc8d59 | 2.31 | #1a1a1a (7.54) | "Medium" label + 1px #1a1a1a outline |
| low | #fdcc8a | 1.48 | #1a1a1a (11.75) | "Low" label + 1px outline |

The two light bands fail 3:1 vs white on their own, so 1.4.11 is met by the outline and by the text label (the label makes
the fill non-essential). Never encode priority by colour alone (1.4.1).

## Provenance badges: NLTK / spaCy / Both
Text label is mandatory; colour is a secondary cue. Recommended badge = light tint background + dark text + coloured
left border (border must be >= 3:1 vs white), plus a distinct glyph so it also works in greyscale:

| Badge text | Border colour (Okabe-Ito) | Border vs white | Tint bg | #1a1a1a text on tint | Glyph |
|---|---|---|---|---|---|
| `NLTK` | blue #0072B2 | 5.19 | #E6F1F8 | 15.2 | square |
| `spaCy` | vermillion #D55E00 | 3.87 | #FBE9DD | 14.8 | circle |
| `NLTK + spaCy` | bluish green #009E73 | 3.42 | #E0F3EE | 15.1 | diamond |

```css
.badge { display:inline-block; padding:0 .4em; border-left:4px solid; color:#1a1a1a; font-size:.8rem; }
.badge--nltk  { border-color:#0072B2; background:#E6F1F8; }
.badge--spacy { border-color:#D55E00; background:#FBE9DD; }
.badge--both  { border-color:#009E73; background:#E0F3EE; }
```
```html
<span class="badge badge--spacy"><span aria-hidden="true">&#9679;</span> spaCy</span>
```

## Gotchas
- Do not put small white text on vermillion (3.87:1) or bluish green (3.42:1); they fail 1.4.3's 4.5:1.
- Okabe-Ito yellow and sky blue are too light for marks on white; keep them for highlights behind dark text.
- ColorBrewer "blind" safety is per class count: Dark2/Set2 are only certified at 3 classes.
- Sequential ramps encode order; do not use them for unordered categories (topics, entity labels).
- The hex values came from R's source, not the jfly page text (image only) - cite both.
