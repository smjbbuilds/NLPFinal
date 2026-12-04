# spacy-expert knowledge base: Client Inbox Triage

Date fetched: **2026-12-04**. These notes cover spaCy 3.8.18 (latest non-yanked on PyPI) and en_core_web_sm 3.8.0.

**Read these before answering.** For any spaCy question on this project, open the relevant note(s) below first and prefer
their verified facts and code over memory. Notes cite the exact official URLs they were built from. Lines marked "verified"
were executed locally in `/tmp/claude-0/s/713019337326/scratchpad/spacyvenv`.

Project context: a static Netlify site (no servers). spaCy runs in Python at **build time** over a few hundred support tickets/emails,
extracting PERSON, ORG, PRODUCT, DATE, MONEY and TICKET_ID/ORDER_ID entities plus noun-chunk request topics, and writes static JSON +
displaCy HTML. NLTK handles sentiment separately.

## Index
- [pipelines.md](pipelines.md): `spacy.load` (exclude/disable/enable), `Language` attributes, `nlp.pipe` (batch_size, n_process, as_tuples, disable), `add_pipe(before/after)`, `select_pipes`.
- [en-core-web-sm.md](en-core-web-sm.md): the model's components, size, accuracy table, all 18 NER labels with meanings, versioning/compatibility, install via `spacy download` or the GitHub wheel URL in requirements.txt.
- [entities.md](entities.md): `doc.ents`, Span `label_`/`start_char`/`end_char`, `ent_iob`, `set_ents`/`char_span`/`filter_spans`, `spacy.explain`, JSON export.
- [entity-ruler.md](entity-ruler.md): EntityRuler config (`overwrite_ents`, `phrase_matcher_attr`, `validate`), phrase vs token patterns, ids, REGEX/SHAPE/LOWER/IN/OP, JSONL `to_disk`, and verified TICKET_ID / ORDER_ID / PRODUCT patterns.
- [noun-chunks-lemmas-deps.md](noun-chunks-lemmas-deps.md): `noun_chunks` (root, dep, head), lemmas, dependency labels for requests (ROOT, dobj, nsubj, neg, xcomp, aux), token flags, with verified parses.
- [displacy.md](displacy.md): `displacy.render` vs `serve`, ent/dep options and colours, `page`/`minify`/`jupyter=False`, manual mode, writing static HTML files.
- [install-and-versions.md](install-and-versions.md): current versions from PyPI (3.8.18; 3.8.20 yanked), Python 3.10 to 3.15, pinned requirements.txt, Pyodide status (no spaCy), why spaCy stays at build time.
- [recipes-for-triage.md](recipes-for-triage.md): the full tested script (ruler + NER + topics + root-verb/dobj + displaCy) on 3 sample emails, its real output, and tokenization surprises.

## Quick facts (details in the notes)
- Pipeline: `tok2vec, tagger, parser, attribute_ruler, lemmatizer, ner` (+ `senter` disabled). Add `entity_ruler` **before `ner`**.
- Batch with `nlp.pipe(((text, meta) ...), as_tuples=True)`. Keep the parser (noun_chunks/sents need it) and the tagger (the lemmatizer needs POS).
- `#48213` is 2 tokens, `TKT-10293`/`ORD-99812` are 1 token, `123-4567` is 3 tokens, `12/01/2026` is 1 token (not DATE). MONEY spans drop the `$`.
- Use `displacy.render(..., jupyter=False)`; never `serve` in a static build.

## Fetch log and failures
- **spacy.io was not directly reachable** from this sandbox: `curl` got `CONNECT tunnel failed, response 403` from the network proxy for every spacy.io URL.
  - https://spacy.io/models/en was read in full via the Firecrawl scraper (it worked).
  - All other spacy.io pages were read from their **official source files** in github.com/explosion/spaCy, `website/docs/**.mdx` (master branch), which spacy.io is generated from:
    usage/processing-pipelines, api/language, api/top-level, usage/index (=/usage), usage/models, models/index (=/models), usage/linguistic-features,
    api/entityruler, usage/rule-based-matching, api/matcher, api/token, api/span, api/doc, usage/visualizers.
  - `website/docs/models.mdx` returned 404; the correct path was `website/docs/models/index.mdx`, which was used.
- https://pypi.org/pypi/spacy/json: fetched OK (version, Requires-Python, yanked flags).
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html: direct curl was blocked (403); read via Firecrawl (Pyodide 314.0.8 list).
- GitHub release wheel and compatibility.json: fetched OK.

## Known doc-vs-reality differences (verified)
- The install page says "CPython 3.7+"; PyPI 3.8.18 requires `>=3.10,<3.16`.
- The usage page says `nlp.batch_size` is "typically 1000"; en_core_web_sm 3.8.0 has `256`.
- The production requirements.txt example uses the en_core_web_sm-**3.7.1** URL; use **3.8.0** with spaCy 3.8.
- `phrase_validation` is not an EntityRuler option in v3 (ConfigValidationError); use `validate`.
