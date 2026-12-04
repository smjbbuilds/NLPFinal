---
name: displacy-rendering
description: Render spaCy entity highlights with displaCy (style "ent", page=False, custom colors for TICKET_ID, ORDER_ID, PRODUCT) as static HTML fragments and embed them safely in the static site. Use when generating or displaying entity-highlighted ticket text.
---

# displaCy entity highlights

Reference: `knowledge/spacy-expert/displacy.md`. Docs: https://spacy.io/usage/visualizers

## Rendering
- Call `displacy.render(doc, style="ent", page=False, jupyter=False, options={"colors": COLORS})`. It returns an HTML string.
- Pass `options["ents"]` to limit the labels to the app's groups.
- Colors must match the frontend entity legend, and they are defined once in `lexicon.json`/CSS variables.
- Store each fragment in the ticket record (`spacy.html`) or in `site/data/displacy/<id>.html`.

## Embedding
- The fragment is built from ticket text. displaCy escapes the text, but treat the fragment as untrusted anyway.
- Render it inside an `<iframe sandbox srcdoc>`, or insert it only after a whitelist sanitizer allows just `mark`, `span`, `div` and `br` with `class`/`style`.
- Never put raw ticket text into `innerHTML`. Use `textContent` everywhere else.
