---
name: data-visualization
description: Design and build dependency-free, accessible SVG/CSS charts for Client Inbox Triage (priority bands, top issues, top terms and key phrases, entity counts, score vs. label) with clear NLTK / spaCy / NLTK + spaCy provenance. Use when choosing, building or reviewing charts.
---

# Charts for the triage app

Reference: `knowledge/dataviz-engineer/`.

## Charts to build
| Chart | Form | Source badge |
|---|---|---|
| Tickets by priority band | horizontal bars in band order | NLTK + spaCy |
| Top issues | sorted horizontal bars | NLTK + spaCy |
| Top terms | sorted bars | NLTK |
| Key phrases | sorted bars | NLTK |
| Entities by group | sorted bars | spaCy |
| Frustration distribution | strip or histogram | NLTK |
| Priority score by dataset label | strip/dot plot per label, with the Spearman value in the caption | evaluation |

## Rules
- **No chart library from a CDN.** Generate inline SVG with a small `site/js/charts.js`.
- Every chart has a `<title>`/`aria-label`, visible axis or value labels, and a "view as table" fallback.
- **Palette:** band colors form an ordered ramp and always pair with text. Entity groups use Okabe–Ito colors. Provenance uses three distinct badge styles, each with its text label.
- **Be honest:**
  - Bars start at zero.
  - Show counts (n).
  - Captions say what the data is: "300 synthetic tickets; label = dataset's priority field".
