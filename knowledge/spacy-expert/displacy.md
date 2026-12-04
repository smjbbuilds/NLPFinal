# displaCy: entity and dependency visualisation as static HTML

Source:
- https://spacy.io/usage/visualizers (official source `website/docs/usage/visualizers.mdx`: dep, ent, titles, Jupyter, Rendering HTML, manual mode, web app)
- https://spacy.io/api/top-level#displacy (`website/docs/api/top-level.mdx`: displacy.serve, displacy.render, parse_deps, parse_ents, parse_spans, visualizer options)

Fetch note: spacy.io was blocked by the sandbox proxy (403); the pages were read from the official .mdx sources in explosion/spaCy master.
Lines marked "verified" were run with spaCy 3.8.18 + en_core_web_sm 3.8.0 (2026-12-04).

## serve vs render
| | `displacy.serve` | `displacy.render` |
|---|---|---|
| What it does | starts a simple web server (blocks) | **returns the markup as a str** |
| `page` default | `True` | `False` (a fragment: `<div class="entities">` or `<svg>`) |
| Extra args | `port=5000`, `host="0.0.0.0"`, `auto_select_port` (v3.5) | `jupyter=None` (auto-detect) |
| Use in our build | never (Netlify has no server) | **always** |

```python
displacy.render(docs, style="dep", page=False, minify=False, options={}, manual=False, jupyter=None) -> str
displacy.serve(docs, style="dep", page=True, minify=False, options={}, manual=False, port=5000, host="0.0.0.0", auto_select_port=False)
```
- `docs`: a Doc, a Span, or a list of them (or dicts with `manual=True`). `style`: `"dep"` (default), `"ent"`, `"span"` (v3.3).
- **Pass `jupyter=False` in build scripts**, so detection never returns IPython display objects instead of a string.

## Entity view options (`style="ent"`)
| Option | Meaning |
|---|---|
| `ents` | list of labels to show; `None` = all |
| `colors` | `{label: css background}`; any CSS background value works, including `linear-gradient(...)` |
| `template` | format string with `{bg}`, `{text}`, `{label}` for each span |
| `kb_url_template` | (v3.2.1) link template for kb ids |
Titles: `doc.user_data["title"] = "Ticket 48213"` renders as `<h2>` above the doc (verified).

## Dependency view options (`style="dep"`)
`fine_grained` (use `tag_`), `add_lemma`, `collapse_punct` (default True), `collapse_phrases`, `compact`, `color`, `bg`, `font` ("Arial"),
`offset_x`, `arrow_stroke`, `arrow_width`, `arrow_spacing`, `word_spacing`, `distance` (175, or 150 when compact).
The output is SVG. To export `.svg`, render **one doc at a time** (each visualisation is a standalone graphic). For long emails, render sentence by sentence (`for sent in doc.sents`).

## Writing static HTML files (our build)
```python
from pathlib import Path
from spacy import displacy

COLORS = {"TICKET_ID": "#ffd166", "ORDER_ID": "#f4a261", "PRODUCT": "#bfe1d9"}
OPTIONS = {"ents": ["PERSON", "ORG", "PRODUCT", "DATE", "MONEY", "TICKET_ID", "ORDER_ID"], "colors": COLORS}

out = Path("site/ents"); out.mkdir(parents=True, exist_ok=True)
for doc, meta in nlp.pipe(((t["body"], t) for t in tickets), as_tuples=True):
    doc.user_data["title"] = f'{meta["id"]}: {meta["subject"]}'
    frag = displacy.render(doc, style="ent", options=OPTIONS, jupyter=False)       # fragment to inline
    (out / f'{meta["id"]}.html').write_text(frag, encoding="utf-8")
page = displacy.render(all_docs, style="ent", page=True, minify=True, options=OPTIONS, jupyter=False)
Path("site/ents/all.html").write_text(page, encoding="utf-8")
```
Verified `page=True` output starts `<!DOCTYPE html><html lang="en"><head><title>displaCy</title></head><body style="font-size: 16px; ...`
and contains **no `<link>` or `<script>` tags**. Styles are inline, so the HTML works offline and under a strict CSP.

## Manual mode (render data without a Doc)
```python
ex = [{"text": "But Google is starting from behind.",
       "ents": [{"start": 4, "end": 10, "label": "ORG"}],   # CHARACTER offsets
       "title": None}]
html = displacy.render(ex, style="ent", manual=True)
dep = {"words": [{"text": "This", "tag": "DT"}, ...], "arcs": [{"start": 0, "end": 1, "label": "nsubj", "dir": "left"}, ...]}
html = displacy.render(dep, style="dep", manual=True)
```
Helpers: `displacy.parse_ents(doc)`, `displacy.parse_deps(doc_or_span)`, `displacy.parse_spans(doc, options={"spans_key": ...})`.
Useful for us: save `parse_ents(doc)` output in the JSON, then re-render or post-process at build time (for example to merge ruler entities computed elsewhere).
Verified `parse_ents` record: `{'start': 47, 'end': 53, 'label': 'TICKET_ID', 'kb_id': '', 'kb_url': '#'}` plus `'title'` and `'settings': {'lang': 'en', 'direction': 'ltr'}`.

## Gotchas
- `render` returns a fragment unless `page=True`. Fragments from many docs on one page are fine; full pages nested in each other are not.
- Custom labels with no entry in `colors` fall back to grey **`#ddd`** (verified). Give TICKET_ID, ORDER_ID and PRODUCT explicit colours.
- displaCy **HTML-escapes the text** (verified: `<b>` became `&lt;b&gt;`), so raw email HTML is safe to render. Still strip HTML before NLP, because tags pollute tokens.
- A doc with no (filtered) entities emits warning **W006** and renders plain text. That is harmless; silence it with `warnings.filterwarnings("ignore", message=r"\[W006\]")`.
- **Dependency SVGs contain a random id**, so two renders of the same doc are not byte-identical (verified: `False`); ent HTML is deterministic (verified: `True`). This matters for build caching and diffs.
- `options["ents"]` filters the display only; `doc.ents` is unchanged.
- `serve` blocks the process and needs a port. Never call it in a Netlify build.
- Dependency SVGs of whole emails are huge (`distance` 175px per word). Use `compact=True` and one sentence per SVG, or skip dep views for the site.
