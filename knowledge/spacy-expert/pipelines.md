# spaCy processing pipelines: `Language`, `nlp.pipe`, `add_pipe`, `spacy.load`

Source:
- https://spacy.io/usage/processing-pipelines (sections: Processing text, Multiprocessing, Pipelines and built-in components, Disabling/excluding)
- https://spacy.io/api/language (Language.pipe, add_pipe, select_pipes, attributes)
- https://spacy.io/api/top-level#spacy.load

Fetch note (2026-12-04): direct requests to spacy.io were refused by this sandbox's network proxy (HTTP 403 on CONNECT).
The text was read from the official source of those pages, `website/docs/usage/processing-pipelines.mdx`,
`website/docs/api/language.mdx` and `website/docs/api/top-level.mdx` in github.com/explosion/spaCy (master), which spacy.io is built from.
Behaviour marked "verified" was run locally with spaCy 3.8.18 + en_core_web_sm 3.8.0.

## Concepts
- `nlp = spacy.load(...)` returns a `Language` object. Calling `nlp(text)` **tokenizes**, then **calls each component in order** on the `Doc`.
- On load spaCy reads the package's `config.cfg` + `meta.json`: (1) builds the language class (vocab, tokenizer rules),
  (2) creates each component listed in `[nlp] pipeline` via its `factory` (that is, `add_pipe`), (3) loads weights via `from_disk`.
- The tokenizer is not in `pipe_names`; it always runs.
- Built-in factory names include: `tagger`, `parser`, `ner`, `entity_ruler`, `lemmatizer`, `attribute_ruler`, `senter`, `sentencizer`, `tok2vec`, `textcat`, `entity_linker`, `morphologizer`.

## spacy.load
```python
spacy.load(name, *, vocab=True, disable=[], enable=[], exclude=[], config={}) -> Language
nlp = spacy.load("en_core_web_sm")                          # installed package
nlp = spacy.load("en_core_web_sm", exclude=["parser", "tagger"])  # not loaded at all
nlp = spacy.load("en_core_web_sm", disable=["tagger", "parser"])  # loaded but not run
nlp.enable_pipe("tagger")                                   # re-enable later
nlp = spacy.load("en_core_web_sm", enable=["tok2vec", "tagger"])  # v3.4+: everything else disabled
```
- **disable**: component and data are loaded, not run; can be re-enabled; saved with the pipeline as disabled.
- **exclude**: component is never loaded; no reference remains. Faster load, less memory.
- Changed in v3.0: `disable` no longer means "don't load"; use `exclude` for that.
- Passing the same name to `enable` and `disable` raises an error.

## Language attributes
| Attribute | Meaning |
|---|---|
| `nlp.pipe_names` | names of components that currently run, in order |
| `nlp.pipeline` | list of `(name, component)` that run |
| `nlp.component_names` / `nlp.components` | all components incl. disabled (v3) |
| `nlp.disabled` | names currently disabled (v3) |
| `nlp.batch_size` | default batch size for `nlp.pipe` |

Verified for en_core_web_sm 3.8.0:
```
pipe_names      ['tok2vec', 'tagger', 'parser', 'attribute_ruler', 'lemmatizer', 'ner']
component_names ['tok2vec', 'tagger', 'parser', 'senter', 'attribute_ruler', 'lemmatizer', 'ner']
disabled        ['senter']
batch_size      256
```

## nlp.pipe (batch processing)
```python
Language.pipe(texts, *, as_tuples=False, batch_size=None, disable=[], component_cfg=None, n_process=1)  # yields Doc
docs = list(nlp.pipe(texts, batch_size=50))
for doc, ctx in nlp.pipe([(t["body"], t["id"]) for t in tickets], as_tuples=True):
    ...
docs = nlp.pipe(texts, n_process=2, batch_size=2000)   # multiprocessing
```
- Stream texts through `nlp.pipe` instead of `[nlp(t) for t in texts]`; batching is done internally and is usually much faster.
- Returns a **generator**: `nlp.pipe(texts)[0]` fails; wrap it in `list()`.
- `as_tuples=True` lets you pass `(text, context)` through and get `(doc, context)` back. This is the clean way to keep ticket IDs attached.
- `n_process=-1` uses all CPUs ("use with caution"). On `spawn` platforms (macOS, Windows) every process copies the model, so for
  short jobs fewer processes with a larger `batch_size` can be faster.
- Inputs may also be `Doc` objects; tokenization is skipped then.

## add_pipe
```python
Language.add_pipe(factory_name, name=None, *, before=None, after=None, first=None, last=None,
                  source=None, config=None, validate=True) -> component
ruler = nlp.add_pipe("entity_ruler", before="ner")              # rules win over the statistical NER
ruler = nlp.add_pipe("entity_ruler", after="ner", config={"overwrite_ents": True})
nlp.add_pipe("sentencizer", first=True)
nlp.add_pipe("ner", source=spacy.load("en_core_web_sm"))         # copy a trained component
```
- `before` / `after` take a component name or index. Use only one positional option.
- `config` is merged with the factory's `default_config`.
- Custom functions: decorate them with `@Language.component("name")`, then `nlp.add_pipe("name")`.

## Temporarily switching components off
```python
with nlp.select_pipes(disable=["tagger", "parser", "lemmatizer"]):
    doc = nlp("...")              # restored after the block
with nlp.select_pipes(enable="ner"):
    ...
disabled = nlp.select_pipes(disable="ner"); ...; disabled.restore()
for doc in nlp.pipe(texts, disable=["lemmatizer"]): ...
nlp.remove_pipe("parser"); nlp.rename_pipe("ner", "x"); nlp.replace_pipe("tagger", "my_tagger")
```
`nlp.disable_pipes` was renamed to `nlp.select_pipes` in v3.

## For the triage build
We need entities, noun chunks (parser), lemmas (tagger + attribute_ruler + lemmatizer) and the root verb (parser), so keep the full sm pipeline.
Load once, add the `entity_ruler` before `ner`, then run `nlp.pipe(..., as_tuples=True)` over all tickets. A few hundred tickets take
seconds with `n_process=1`; multiprocessing is not worth the overhead.

## Gotchas
- `nlp.pipe` has **no `exclude`** argument (verified: `TypeError: Language.pipe() got an unexpected keyword argument 'exclude'`). Use `disable`, or `exclude` in `spacy.load`.
- `nlp.batch_size` for en_core_web_sm is **256** (verified), even though the usage page says "typically 1000".
- Disabling `tagger` while keeping `lemmatizer` gives warning **W108** ("did not find POS annotation") and degraded lemmas (verified: "was" stayed "was").
- Excluding/disabling `parser` breaks `doc.noun_chunks` (**E029**) and `doc.sents` (**E030**) (verified). Enable `senter` or add `sentencizer` if you only need sentences.
- `senter` ships **disabled** in en_core_web_sm; the parser does sentence segmentation.
- Generator: consume `nlp.pipe` once; convert to `list` if you need random access.
- With `n_process>1`, custom components and extension attributes must be importable in the worker processes (define them at module top level).
