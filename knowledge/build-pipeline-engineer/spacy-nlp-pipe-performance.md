# spaCy at build time: nlp.pipe, batching, disabling components, memory

Source (fetched 2026-12-04):
- https://spacy.io/usage/processing-pipelines
- https://spacy.io/api/language (sections `Language.__init__` attrs, `Language.pipe`, `Language.memory_zone`)
- https://spacy.io/usage/models (loading/installing `en_core_web_sm`)

## Language.pipe

"Process texts as a stream, and yield `Doc` objects in order. This is usually more efficient than processing texts one-by-one."

| arg | meaning (API table) |
|---|---|
| `texts` | iterable of `str` (or `Doc`; tokenization then skipped) |
| `as_tuples` | if `True`, input `(text, context)` pairs, output `(doc, context)` pairs; default `False` |
| `batch_size` | "The number of texts to buffer." Default is `nlp.batch_size` (Language default `1000`) |
| `disable` | component names to disable for this call |
| `component_cfg` | per-component kwargs dict |
| `n_process` | "Number of processors to use. Defaults to `1`." `-1` = as many as CPUs ("use with caution!") |
| yields | Docs "in the order of the original text" |

Usage docs: "When processing large volumes of text, the statistical models are usually more efficient if you let them work on batches of texts." Replace `[nlp(t) for t in texts]` with `list(nlp.pipe(texts))`.

## Multiprocessing guidance (usage docs)

- Starting many processes "can add a lot of overhead"; with the `spawn` start method (macOS since 3.8, Windows) model data "is copied in memory for each new process".
- "For shorter tasks and in particular with `spawn`, it can be faster to use a smaller number of processes with a larger batch size. The optimal `batch_size` setting will depend on the pipeline components, the length of your documents, the number of processes and how much memory is available."

For 300 tickets with `en_core_web_sm` on a shared Netlify builder: **`n_process=1`** (default). Multiprocessing overhead outweighs gains at this size and memory is limited.

## Disable vs exclude (usage docs)

- **Disable**: component loaded but not run; can be re-enabled with `nlp.enable_pipe(name)`.
- **Exclude**: component not loaded at all ("no reference to the excluded component") -> saves load time and memory.
- `spacy.load(name, exclude=[...])`, `spacy.load(name, disable=[...])`, `spacy.load(name, enable=[...])` (conflicting enable/disable raises).
- Temporary: `with nlp.select_pipes(disable=[...]):` ... or `nlp.pipe(texts, disable=[...])`.
- Docs example for entities only: `disable=["tok2vec", "tagger", "parser", "attribute_ruler", "lemmatizer"]`.

Check what the installed model actually has with `nlp.pipe_names` before hard-coding names.

## What this project needs

- NER (`ents`) for entities + displaCy `style="ent"`.
- `noun_chunks` require the **dependency parser** (`parser`) - keep it if noun chunks are used.
- Lemmas need `lemmatizer` (+ `tagger`/`attribute_ruler` for rule lemmatizer) - exclude if not used.

```python
import spacy
from spacy import displacy

nlp = spacy.load("en_core_web_sm", exclude=["lemmatizer"])   # keep ner, parser
print(nlp.pipe_names)                                         # log it for the deploy log

pairs = [(t["subject"] + "\n\n" + t["body"], t["ticket_id"]) for t in tickets]
out = {}
for doc, tid in nlp.pipe(pairs, as_tuples=True, batch_size=64, n_process=1):
    out[tid] = {
        "entities": sorted({(e.text, e.label_) for e in doc.ents}),
        "noun_chunks": [c.text for c in doc.noun_chunks],
        "displacy_html": displacy.render(doc, style="ent", page=False),
    }
```
`as_tuples` carries the ticket id through the stream so results never get misaligned.

## Memory

- `Language.max_length`: "Maximum number of characters allowed in a single text. Defaults to `10 ** 6`." Tickets are far below it; don't raise it.
- `Language.memory_zone()` (v3.8): context manager; resources allocated inside are freed at the end; accessing them afterwards is undefined; don't nest. Meant for "large volumes of text with a defined memory budget". Not needed for 300 docs; if used, convert everything to plain Python values **inside** the block:
  ```python
  with nlp.memory_zone():
      for doc in nlp.pipe(texts):
          rows.append(to_plain_dict(doc))   # no Doc/Span objects escape
  ```

## Loading the model

`spacy.load("en_core_web_sm")` or `import en_core_web_sm; nlp = en_core_web_sm.load()`. The import form fails immediately with `ImportError` if the package is missing - good for a build. Install it via a pinned direct-URL line in `requirements.txt` (see `pip-requirements.md`), not `spacy download`.

## Gotchas

- `n_process=-1` on a shared CI box can OOM; Netlify guarantees only modest CPU/RAM.
- Disabling `parser` silently breaks `doc.noun_chunks` / `doc.sents` (sentences then need `senter`/`sentencizer`).
- Output must be deterministic: sort entity lists; NER itself is deterministic for a fixed model + input.
- Pin spaCy and model to matching minor versions (model packages "specify their spaCy dependency").
