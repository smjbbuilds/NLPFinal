# 02 - spaCy research: what spaCy does best for Client Inbox Triage

_Researched 2026-12-04 against spacy.io, PyPI and pyodide.org. Code below was run with
spaCy 3.8.18 + en_core_web_sm 3.8.0 on Python 3.13 (see "Verified output")._

## Summary

- spaCy is our **structured-extraction engine**: who / which company / which product / when /
  how much / which ticket or order. NLTK (in the browser) handles tone: frustration, urgency,
  sentiment, keyword scoring.
- `en_core_web_sm` 3.8.0 (12 MB, CPU) gives tokens, POS tags, lemmas, a dependency parse,
  sentence boundaries and 18 OntoNotes entity labels, with entity F-score 0.84.
- An **EntityRuler** placed `before="ner"` adds the labels the model doesn't have
  (`TICKET_ID`, `ORDER_ID`, our product names) and fixes cases the model gets wrong. In our
  test, `order 123-4567` came out as CARDINAL without the ruler and ORDER_ID with it.
- **Noun chunks + lemmas** give normalised issue topics ("billing portal", "password",
  "order"). **Dependency labels** (`dobj`, `neg`) give the main request ("refund order",
  "reset password") and catch negated complaints ("does not load").
- spaCy is **not in Pyodide** and needs compiled extensions (thinc, cymem, preshed, blis),
  so it runs **only at build time**. It writes static JSON and displaCy HTML, and the browser
  never loads spaCy.

## What spaCy does best for triage

| Capability | spaCy API | How we use it | Source |
|---|---|---|---|
| Named entities | `doc.ents`, `ent.label_` (`ner` component) | PERSON->clients, ORG->companies, PRODUCT->products, DATE/TIME->dates, MONEY->amounts, GPE->locations, CARDINAL->counts | https://spacy.io/models/en , https://spacy.io/usage/linguistic-features |
| Custom IDs and product list | `nlp.add_pipe("entity_ruler", before="ner")`, token patterns with `REGEX`, `IN`, `OP` | TICKET_ID, ORDER_ID, PRODUCT from our catalogue | https://spacy.io/usage/rule-based-matching#entityruler , https://spacy.io/api/entityruler |
| Issue topics | `doc.noun_chunks`, `token.lemma_`, `token.is_stop`, `token.pos_` | "the billing page" -> `billing page`; drop pronoun chunks ("I", "it") | https://spacy.io/api/doc#noun_chunks |
| Grouping issues | `token.lemma_` | "crashes/crashed/crashing" -> `crash`, so counts group correctly | https://spacy.io/usage/linguistic-features |
| Main request | `sent.root`, `token.dep_ == "dobj"`, `token.head` | verb + object pairs: `refund order`, `reset password` | https://spacy.io/usage/linguistic-features |
| Negation | `token.dep_ == "neg"` | "does **not** load", "ca**n't** reset" mark the verb as failing | https://spacy.io/models/en (parser labels) |
| Sentences | `doc.sents` | per-sentence request extraction; snippet display | https://spacy.io/api/doc |
| Highlighted HTML | `displacy.render(doc, style="ent", jupyter=False, page=...)` | static `tickets/<id>.html` with coloured entities | https://spacy.io/usage/visualizers |
| Fast batch processing | `nlp.pipe(texts, batch_size=..., disable=[...])` | a few hundred tickets in seconds at build time | https://spacy.io/api/language#pipe |

## Facts verified from the docs

- **en_core_web_sm 3.8.0** ([models/en](https://spacy.io/models/en)). English pipeline "optimized for CPU", 12 MB, trained on
  web-style written text (blogs, news, comments) from OntoNotes 5, with no word vectors.
  - Components: `tok2vec, tagger, parser, senter, attribute_ruler, lemmatizer, ner`. The
    active pipeline is the same list without `senter`, which is disabled; the parser sets
    sentence boundaries instead.
  - Accuracy: TAG_ACC 0.97, DEP_UAS 0.92, DEP_LAS 0.90, SENTS_F 0.91, **ENTS_P/R/F
    0.84/0.84/0.84**. For comparison, md scores 0.85 F, lg 0.86 and trf 0.90.
  - NER labels: `CARDINAL, DATE, EVENT, FAC, GPE, LANGUAGE, LAW, LOC, MONEY, NORP, ORDINAL,
    ORG, PERCENT, PERSON, PRODUCT, QUANTITY, TIME, WORK_OF_ART`.
  - Parser labels include `ROOT, dobj, neg, nsubj, prt, compound, poss, det, xcomp`, among
    others.
- **spaCy version.** PyPI's latest is **3.8.18** (`pip index versions spacy`). The changelog on
  spacy.io/usage also lists a GitHub tag `release-v3.8.20` (2026-11-21) that had not reached
  PyPI when we checked. The installed wheel's metadata says `Requires-Python: >=3.10,<3.16`.
  The prose on /usage still says "64-bit CPython 3.7+", but the changelog shows 3.9 support
  was dropped in 3.8.8 and 3.14 support was added in 3.8.9, so the wheel metadata is the
  reliable answer. Pin Netlify's Python to 3.11-3.13.
- **EntityRuler** ([api/entityruler](https://spacy.io/api/entityruler)). Its config keys are
  `phrase_matcher_attr` (e.g. `"LOWER"`), `validate`, `overwrite_ents` (default `False`),
  `ent_id_sep` (default `"||"`) and `scorer`.
  - Placement ([usage](https://spacy.io/usage/rule-based-matching#entityruler)): "If it's added
    **before the "ner" component**, the entity recognizer will respect the existing entity spans
    and adjust its predictions around it." If it's added after `ner`, it "will only add spans …
    if they don't overlap with existing entities", unless `overwrite_ents=True`.
  - Overlaps: the longest match wins, and among equal lengths the earliest one wins.
- **Token patterns.** `REGEX` works on any string attribute (`{"TEXT": {"REGEX": "..."}}`). `SHAPE`
  maps digits to `d` and letters to `x`/`X`. Operators include `"OP": "?"`, and `IN` takes a
  list. A regex that spans several tokens has to run on `doc.text` with `re.finditer` plus
  `doc.char_span` instead.
- **Doc.noun_chunks** yields "base noun phrases": flat NPs with no nested NPs, PPs or relative
  clauses. It needs the parser.
- **nlp.pipe** ([api/language#pipe](https://spacy.io/api/language#pipe)) takes the keyword-only
  arguments `as_tuples`, `batch_size`, `disable`, `component_cfg` and `n_process` (default 1).
  `spacy.load(name, exclude=[...])` doesn't load a component at all; `disable=[...]` loads it
  but switches it off.
- **displaCy** ([usage/visualizers](https://spacy.io/usage/visualizers)). `displacy.render`
  returns a markup string. `page=True` wraps it in a full HTML page, `minify=True` compacts it,
  and `style="dep"` returns SVG. The `ent` options are `ents` (list of labels to show) and
  `colors` (label -> CSS value). The `dep` options include `compact`, `color`, `bg`, `font`
  and `offset_x`. To add a heading, set `doc.user_data["title"]`. Custom labels render fine
  but need their own colours.
- **Pyodide 314.0.8 package list.** It includes `nltk 3.9.4`, `regex` and `numpy`, but **no
  `spacy`, `thinc`, `cymem`, `preshed`, `blis` or `srsly`**. `micropip` can only install
  pure-Python wheels from PyPI, while spaCy and thinc ship compiled Cython extensions. That is
  why spaCy stays at build time: on top of the missing packages, the browser would also have
  to download about 12 MB of model plus a large runtime.

## Tokenization: why the patterns look the way they do

We ran the English tokenizer on our ID formats first (real output):

```
'#48213'          -> '#' | '48213'              (prefix '#' is split off)
'TKT-10293'       -> 'TKT-10293'                (one token, shape 'XXX-dddd')
'order 123-4567'  -> 'order' | '123' | '-' | '4567'   (hyphen between digits splits)
'$49.99'          -> '$' | '49.99'
```

Two consequences for the patterns:

1. A ticket written with `#` needs **two token dicts**, one for `#` and one for the digits.
2. `SHAPE` caps runs of the same character type at 4, so `48213` and `4821` both have shape
   `dddd`. Use `REGEX` with `{n,m}` when the length matters.

## EntityRuler for TICKET_ID, ORDER_ID, PRODUCT (verified)

```python
import spacy

nlp = spacy.load("en_core_web_sm")
ruler = nlp.add_pipe(
    "entity_ruler", before="ner",
    config={"phrase_matcher_attr": "LOWER", "overwrite_ents": True},
)
PRODUCTS = ["Acme Billing Portal", "SyncPro", "CloudVault"]   # from data/products.txt
patterns = [
    # "#48213" -> tokens "#", "48213"
    {"label": "TICKET_ID", "pattern": [{"ORTH": "#"}, {"TEXT": {"REGEX": r"^\d{4,8}$"}}]},
    # "TKT-10293" is a single token
    {"label": "TICKET_ID", "pattern": [{"TEXT": {"REGEX": r"^(?i:tkt|ticket)-\d{3,8}$"}}]},
    # "ORD-55821" is a single token
    {"label": "ORDER_ID", "pattern": [{"TEXT": {"REGEX": r"^(?i:ord)-\d{3,10}$"}}]},
    # "order 123-4567" / "order #123-4567" -> multi-token
    {"label": "ORDER_ID", "pattern": [
        {"LOWER": {"IN": ["order", "po"]}}, {"ORTH": "#", "OP": "?"},
        {"TEXT": {"REGEX": r"^\d{3}$"}}, {"ORTH": "-"}, {"TEXT": {"REGEX": r"^\d{4}$"}}]},
    # optional: keep the currency symbol inside MONEY (the model returns "49.99")
    {"label": "MONEY", "pattern": [{"ORTH": {"IN": ["$", "€", "£"]}}, {"LIKE_NUM": True}]},
] + [{"label": "PRODUCT", "pattern": p} for p in PRODUCTS]   # string = phrase pattern
ruler.add_patterns(patterns)
```

Notes:
- String patterns go to the internal `PhraseMatcher`. With `phrase_matcher_attr="LOWER"`,
  "acme billing portal" matches the catalogue name "Acme Billing Portal".
- The ruler sits before `ner`, so the model respects our spans and predicts around them.
  `overwrite_ents=True` only matters if a span already exists when the ruler runs.
- The `order 123-4567` span includes the word "order". To store only the number, strip it when
  exporting (`ent.text.split()[-1]`) or put `"id"` on the pattern and read `ent.ent_id_`.
- During development, use `config={"validate": True}` to catch typos in pattern keys.

## Entities -> app fields

```python
FIELD = {"PERSON": "clients", "ORG": "companies", "PRODUCT": "products",
         "DATE": "dates", "TIME": "dates", "MONEY": "amounts",
         "GPE": "locations", "CARDINAL": "counts",
         "TICKET_ID": "ticket_ids", "ORDER_ID": "order_ids"}

def entities(doc):
    out = {}
    for ent in doc.ents:
        if ent.label_ in FIELD:
            out.setdefault(FIELD[ent.label_], []).append(
                {"text": ent.text, "start": ent.start_char, "end": ent.end_char})
    return out
```

PERSON is "a person mentioned". It can be the client, a colleague, or the agent being
replied to. Treat it as "people mentioned". If we need the actual sender, take it from the
email header.

## Noun chunks -> request topics (lemma-normalised)

```python
def topics(doc):
    out = []
    for chunk in doc.noun_chunks:
        if chunk.root.pos_ == "PRON":          # "I", "it", "we"
            continue
        if any(t.ent_type_ in ("TICKET_ID", "ORDER_ID", "MONEY", "DATE") for t in chunk):
            words = [t for t in chunk if not t.ent_type_]   # keep the noun, drop the ID
        else:
            words = list(chunk)
        key = " ".join(t.lemma_.lower() for t in words
                       if not (t.is_stop or t.is_punct or t.pos_ in ("DET", "PRON")))
        if key:
            out.append(key)
    return out          # "the billing pages" -> "billing page"; "my invoice" -> "invoice"
```

`Counter` over `topics()` across all tickets gives the "top issues" list. Dropping determiners
and possessives (`the`, `my`) and lemmatising makes "my invoices" and "the invoice" count as
the same topic.

## Dependency parse -> main request and negation

```python
def requests(doc):
    reqs = []
    for tok in doc:
        if tok.dep_ == "dobj" and tok.head.pos_ == "VERB":
            verb = tok.head
            prt = [c.text for c in verb.children if c.dep_ == "prt"]   # "log in", "set up"
            neg = any(c.dep_ == "neg" for c in verb.children)
            reqs.append({"verb": " ".join([verb.lemma_] + prt), "object": tok.lemma_,
                         "negated": neg})
    failing = [t.head.lemma_ for t in doc if t.dep_ == "neg"]  # "does not load" -> load
    return reqs, failing
```

The root of each sentence (`sent.root`) is the main verb. For imperatives like "Please refund
my order", the root is the request itself. For "Ticket #48213 is still open", the root is
`be`. That is why we collect every `dobj` rather than only the one under the root.

## Batch processing at build time

```python
docs = nlp.pipe((t["body"] for t in tickets), batch_size=64)
for ticket, doc in zip(tickets, docs):
    ticket["spacy"] = {"entities": entities(doc), "topics": topics(doc),
                       "requests": requests(doc)[0]}
```

Every component is needed here (lemmatizer, parser, ner), so nothing gets disabled. If a pass
only needs NER, use `nlp.pipe(texts, disable=["parser", "lemmatizer"])`. A few hundred
tickets on CPU take seconds, so `n_process` stays at 1.

## Installing en_core_web_sm via requirements.txt

`python -m spacy download` can't run inside a pip install step, so use pip's direct-URL
syntax. spacy.io/usage/models documents this format, and the wheel URL comes from the
"Download Link" on spacy.io/models/en:

```text
# requirements.txt
spacy>=3.8,<3.9
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```

The URL format is
`https://github.com/explosion/spacy-models/releases/download/{name}-{ver}/{name}-{ver}-py3-none-any.whl`.
The model package pins `spacy>=3.8.0,<3.9.0` (checked in `nlp.meta["spacy_version"]`), so
keep spaCy on 3.8.x. We installed this exact line in a fresh venv, and
`spacy.load("en_core_web_sm")` worked.

## displaCy -> static HTML files

```python
from spacy import displacy
COLORS = {"TICKET_ID": "#f6c177", "ORDER_ID": "#9ccfd8", "PRODUCT": "#c4a7e7"}
doc.user_data["title"] = f"Ticket {ticket['id']}"
html_fragment = displacy.render(doc, style="ent", jupyter=False,
                                options={"ents": list(FIELD), "colors": COLORS})
html_page = displacy.render(doc, style="ent", jupyter=False, page=True,
                            options={"ents": list(FIELD), "colors": COLORS})
Path(f"site/ent/{ticket['id']}.html").write_text(html_page, encoding="utf-8")
svg = displacy.render(doc, style="dep", jupyter=False, options={"compact": True})
```

- `jupyter=False` always returns a string, even when the build happens to run inside
  IPython.
- Without `page=True`, the output is a `<div class="entities" ...>` fragment that can go
  straight into JSON and then into `innerHTML`. If `user_data["title"]` is set, an
  `<h2>` title comes first. With `page=True`, it is a full `<!DOCTYPE html>` page. Both
  were verified.
- `style="dep"` returns `<svg ...>`. Render one sentence (`list(doc.sents)`) per SVG for long
  tickets.
- The docs advise against serving displaCy from a live server in a web app. Our pre-rendered
  static output avoids that.
- The entity text in this HTML comes from client emails. Sanitise it or render it into a
  sandboxed element if any of it could be untrusted markup.

## Verified output (real run)

Environment: Python 3.13, `spacy==3.8.18`, `en_core_web_sm==3.8.0`, ruler as above (without the
MONEY pattern), pipeline
`['tok2vec','tagger','parser','attribute_ruler','lemmatizer','entity_ruler','ner']`.

```
TEXT: Hi, this is Maria Lopez from Globex Corp. Ticket #48213 is still open and SyncPro keeps crashing since Monday.
ENTS: [('Maria Lopez','PERSON'), ('Globex Corp.','ORG'), ('#48213','TICKET_ID'), ('SyncPro','PRODUCT'), ('Monday','DATE')]

TEXT: I was charged $49.99 twice for order 123-4567 on March 3rd. Please refund my order today!
ENTS: [('49.99','MONEY'), ('order 123-4567','ORDER_ID'), ('March 3rd','DATE'), ('today','DATE')]
ROOT='refund' dobj=('order','my order')   VERB+DOBJ: [('refund','order')]

TEXT: Re: TKT-10293 - the acme billing portal does not load and I can't reset my password. We have 3 users in Chicago.
ENTS: [('TKT-10293','TICKET_ID'), ('acme billing portal','PRODUCT'), ('3','CARDINAL'), ('Chicago','GPE')]
VERB+DOBJ: [('reset','password'), ('have','users')]   NEG: [('load','not'), ('reset',"n't")]
CHUNKS: ['tkt-10293 acme billing portal', 'password', '3 user', 'chicago']
```

Without the ruler, sentence 2 gives `('123-4567', 'CARDINAL')`. Adding the `$` MONEY pattern
changes `'49.99'` to `'$49.99'`. Both checks were run.

What the run shows:
- The regex and multi-token patterns work on the real tokenization, and the case-insensitive
  product phrase match works.
- `neg` catches both "not" and "n't".
- The noun chunker merged the ticket ID into "tkt-10293 acme billing portal". That's why
  `topics()` removes entity tokens from chunks.
- The sentence splitter broke after "Corp." The root of the second sentence is `be` ("is
  still open"), which is why we collect all `dobj` pairs.

## Recommended spaCy responsibilities (build time only)

1. Load `en_core_web_sm` once and add the EntityRuler (`before="ner"`). Generate the
   patterns from `data/products.txt` plus the ID regexes.
2. Run `nlp.pipe` over the sampled tickets (a few hundred) with `batch_size=64`.
3. For each ticket, write to `data/tickets.json`:
   - entities grouped by app field, with char offsets for highlighting;
   - lemma-normalised topics;
   - verb-object requests plus negated verbs;
   - sentence offsets, which NLTK in the browser can reuse.
4. Write aggregates to `data/summary.json`: top topics, top requests, entity counts per
   company and product, and ID lists.
5. Write `ent/<id>.html` (or an `ent_html` field) from displaCy with custom colours.
6. Leave sentiment, frustration and urgency scoring (VADER, keyword lexicons, punctuation and
   caps cues) to **NLTK in Pyodide**, so the user can paste a new email and score it live.
   Pasted emails get NLTK-only analysis and no spaCy entities, unless we add a regex fallback
   for IDs in JS.

## Limitations (honest)

- **Small-model accuracy.** Entity F is about 0.84 on OntoNotes (news and web text). On terse
  support emails, expect lower: product names often come out as ORG or nothing at all, and
  lowercase names get missed. The EntityRuler is how we make the labels that matter
  dependable.
- **No sentiment or emotion in spaCy core.** spaCy has no frustration, urgency or sentiment
  component. `textcat` exists, but we would have to train it on labelled data. NLTK's VADER
  covers this.
- **The parser is wrong on informal text.** Run-ons, missing punctuation, quoted replies and
  signatures all confuse it (see the "Corp." split). Strip quoted history and signatures
  before parsing, and treat the request output as a hint.
- **The PERSON label doesn't tell us who is the client.** It only marks a name.
- **MONEY drops the currency symbol** in some cases (`49.99`). Fix it with a ruler pattern.
- **Dates are surface strings** ("Monday", "today"), not normalised dates. Converting them
  needs `dateutil` and the email's sent date.
- **Build-time only.** The browser can't re-run spaCy on new text (it isn't in Pyodide), so
  spaCy results exist only for the pre-processed sample.
- **Version coupling.** Model 3.8.0 requires spaCy `>=3.8.0,<3.9.0`. Pin both.

## Sources (fetched and read)

- https://spacy.io/models/en (en_core_web_sm size, components, accuracy, labels, wheel URL)
- https://spacy.io/usage/rule-based-matching (REGEX, SHAPE, operators, EntityRuler placement, overwrite_ents, validate)
- https://spacy.io/api/entityruler (config: phrase_matcher_attr, validate, overwrite_ents, ent_id_sep, scorer)
- https://spacy.io/usage/linguistic-features (noun chunks, NER, lemmas, dependency parse)
- https://spacy.io/api/doc (Doc.noun_chunks, Doc.sents)
- https://spacy.io/usage/processing-pipelines (nlp.pipe, disable vs exclude, select_pipes)
- https://spacy.io/api/language (Language.pipe arguments)
- https://spacy.io/usage/visualizers (displacy.render, page, minify, jupyter, ent/dep options)
- https://spacy.io/usage (install, Python support, changelog incl. v3.8.8-v3.8.20)
- https://spacy.io/usage/models (pipeline packages in requirements.txt via direct URL)
- https://pypi.org/project/spacy/ (latest 3.8.18), plus `pip index versions spacy` and wheel metadata `Requires-Python`
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html (Pyodide 314.0.8 list: nltk present, spaCy absent)
