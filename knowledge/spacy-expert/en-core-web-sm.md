# en_core_web_sm: the small English pipeline

Source:
- https://spacy.io/models/en (read in full via Firecrawl scrape on 2026-12-04)
- https://spacy.io/models (read from its official source `website/docs/models/index.mdx`, explosion/spaCy master)
- https://spacy.io/usage/models#download and #production (official source `website/docs/usage/models.mdx`)
- https://spacy.io/usage#installation (official source `website/docs/usage/index.mdx`)
- https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0
- https://raw.githubusercontent.com/explosion/spacy-models/master/compatibility.json

Fetch note: the sandbox proxy refused direct `curl` to spacy.io (403). /models/en was scraped with Firecrawl; the other pages were read from their official .mdx sources.

## Facts from the model page (en_core_web_sm, latest 3.8.0)
| Field | Value |
|---|---|
| Description | "English pipeline optimized for CPU" |
| Type | core: vocabulary, syntax, entities |
| Genre | web: written text (blogs, news, comments) |
| Size | 12 MB download (about 15 MB installed, measured) |
| Components | tok2vec, tagger, parser, senter, attribute_ruler, lemmatizer, ner |
| Active pipeline | tok2vec, tagger, parser, attribute_ruler, lemmatizer, ner (`senter` is disabled by default) |
| Vectors | 0 keys, 0 unique vectors (no word vectors, so `similarity()` is not meaningful) |
| Training sources | OntoNotes 5, ClearNLP constituent-to-dependency conversion, WordNet 3.0 |
| License | MIT. Author: Explosion |

Accuracy on the model page:
| Metric | sm | (md / lg / trf for comparison) |
|---|---|---|
| TOKEN_ACC | 1.00 | 1.00 |
| TAG_ACC (fine-grained POS) | 0.97 | 0.97 / 0.97 / 0.98 |
| SENTS_F | 0.91 | 0.91 / 0.91 / 0.89 |
| DEP_UAS / DEP_LAS | 0.92 / 0.90 | lg 0.92/0.90, trf 0.95/0.94 |
| ENTS_P / ENTS_R / ENTS_F | 0.84 / 0.84 / 0.84 | md 0.85 F, lg 0.86 F, trf 0.90 F |

These scores come from OntoNotes-style news/web text. Expect lower NER quality on terse support emails, which is why we add an EntityRuler.

## NER label scheme (18 OntoNotes labels)
Descriptions are from `spacy.explain(label)` (verified locally, spaCy 3.8.18).
| Label | Meaning | Triage relevance |
|---|---|---|
| PERSON | People, including fictional | **client / agent names** |
| NORP | Nationalities or religious or political groups | low |
| FAC | Buildings, airports, highways, bridges, etc. | low |
| ORG | Companies, agencies, institutions, etc. | **client companies** (also catches product brands) |
| GPE | Countries, cities, states | shipping location |
| LOC | Non-GPE locations, mountain ranges, bodies of water | low |
| PRODUCT | Objects, vehicles, foods, etc. (not services) | weak; use the ruler for our catalogue |
| EVENT | Named hurricanes, battles, wars, sports events, etc. | low |
| WORK_OF_ART | Titles of books, songs, etc. | false positives on quoted text |
| LAW | Named documents made into laws. | low |
| LANGUAGE | Any named language | low |
| DATE | Absolute or relative dates or periods | **due dates, "last Tuesday"** |
| TIME | Times smaller than a day | "3pm", "this morning" |
| PERCENT | Percentage, including "%" | discounts |
| MONEY | Monetary values, including unit | **refund / charge amounts** |
| QUANTITY | Measurements, as of weight or distance | low |
| ORDINAL | "first", "second", etc. | low |
| CARDINAL | Numerals that do not fall under another type | bare ticket numbers often end up here |

Other label sets: tagger uses Penn Treebank tags (NN, VB, VBD, NNP, CD, HYPH, NFP, XX, _SP, ...); the parser uses ClearNLP labels
(ROOT, nsubj, dobj, xcomp, aux, neg, compound, prep, pobj, ...). See noun-chunks-lemmas-deps.md.

## Versioning and compatibility
- Package version `a.b.c` = spaCy major `a`, spaCy minor `b`, model version `c`. So en_core_web_sm **3.8.x works with spaCy 3.8.x only**.
- compatibility.json (2026-12-04): spaCy `3.8` maps to `en_core_web_sm` `["3.8.0"]`.
- `python -m spacy validate` reports: `en_core_web_sm  >=3.8.0,<3.9.0  3.8.0 ✔` with spaCy 3.8.18 (verified).
- The `py3-none-any` wheel is pure data and installs on any Python 3 that spaCy itself supports (verified on Python 3.13).

## Install methods
```bash
python -m spacy download en_core_web_sm                 # best match for the installed spaCy; installs via pip
python -m spacy download en_core_web_sm-3.8.0 --direct  # exact version
spacy info en_core_web_sm --url                         # prints the wheel URL (needs internet)
pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```
For automated builds the docs recommend a **direct URL in requirements.txt** rather than `spacy download`:
```text
# requirements.txt  (Netlify build)
spacy>=3.8,<3.9
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```
In Python, `spacy.cli.download("en_core_web_sm")` also works, but the process must be restarted or reloaded before `spacy.load` finds it.
Loading: `nlp = spacy.load("en_core_web_sm")` or `import en_core_web_sm; nlp = en_core_web_sm.load()`.

## Gotchas
- Shortcut names (`spacy.load("en")`, `spacy download en`) were removed in v3. Always use the full package name.
- The 3.8.0 wheel's METADATA has **no `Requires-Dist` on spacy** (verified), so pip will not pull or pin spaCy for you. Pin `spacy>=3.8,<3.9` yourself.
- The usage page's requirements.txt example still shows `en_core_web_sm-3.7.1`; use the 3.8.0 URL with spaCy 3.8.
- A spaCy minor upgrade (for example to 3.9) needs a new model release. Pin both.
- `sm` has no static vectors: `doc.similarity` gives warning W007 and poor results.
- v3 components depend on each other (tagger/parser listen to the shared `tok2vec`; the lemmatizer needs POS from tagger + attribute_ruler). Disabling or reordering them degrades output.
- NER is trained on news/web text: lowercase names, ticket IDs, SKUs and product names are often missed or mislabelled (ORG/PRODUCT/CARDINAL). Use rules for anything with a known format.
