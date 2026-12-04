# Named entities: `doc.ents`, Span offsets, IOB, setting entities, `spacy.explain`

Source:
- https://spacy.io/usage/linguistic-features#named-entities (official source `website/docs/usage/linguistic-features.mdx`, sections "Accessing entity annotations and labels", "Setting entity annotations", "Built-in entity types")
- https://spacy.io/api/doc#set_ents and https://spacy.io/api/doc#char_span (`website/docs/api/doc.mdx`)
- https://spacy.io/api/top-level#util.filter_spans and #spacy.explain (`website/docs/api/top-level.mdx`)

Fetch note: spacy.io was blocked by the sandbox proxy (403), so these pages were read from the official .mdx sources in explosion/spaCy master.
All outputs marked "verified" come from spaCy 3.8.18 + en_core_web_sm 3.8.0 on 2026-12-04.

## Reading entities
```python
doc = nlp(text)
for ent in doc.ents:                 # tuple of Span, in document order, never overlapping
    ent.text, ent.label_, ent.label  # label_ is a str, label is a hash (int)
    ent.start, ent.end               # TOKEN indices (end exclusive)
    ent.start_char, ent.end_char     # CHARACTER offsets into doc.text (end exclusive)
    ent.ent_id_ / ent.id_            # pattern id set by EntityRuler "id" (see entity-ruler.md)
    ent.root, ent.sent, ent.lemma_
```
Token-level view: `token.ent_type_` (label or `""`), `token.ent_iob_` (`"B"`, `"I"`, `"O"`, or `""` if unset), and `token.ent_iob` as an int
(`3`=B, `1`=I, `2`=O, `0`=no annotation). The docs table: San `3 B GPE`, Francisco `1 I GPE`, considers `2 O ""`.
spaCy stores IOB on tokens. BILUO (B/I/L/U/O) is used for training data conversion (`spacy.training.offsets_to_biluo_tags`).

Verified on a support email:
```text
"Hi, this is Maria Lopez from Acme Corp. I was charged $49.99 twice on March 3rd for ticket #48213."
('Maria Lopez','PERSON',12,23) ('Acme Corp.','ORG',29,39) ('49.99','MONEY',55,60)
('March 3rd','DATE',70,79) ('48213','MONEY',92,97)   <- ticket number mislabelled as MONEY
```

## Setting entities
Entities must be set **at the document level**. You cannot write `token.ent_iob` / `token.ent_type` directly.
```python
from spacy.tokens import Span
span = Span(doc, 0, 1, label="ORG")                 # TOKEN indices, not characters
span = doc.char_span(0, 2, label="ORG")             # character offsets -> Span or None
span = doc.char_span(s, e, label="ORG", alignment_mode="expand")  # "strict" (default) | "contract" | "expand"

doc.set_ents([span], default="unmodified")          # option 1: keep the other entities
doc.ents = list(doc.ents) + [span]                  # option 2: assign the complete list
```
`Doc.set_ents(entities, *, blocked=None, missing=None, outside=None, default="outside")`
- `default` controls tokens outside the given spans: `"outside"` (default; **wipes the other entities**), `"unmodified"`, `"blocked"`, `"missing"`.
- `blocked` spans are never entities for the built-in NER.

Resolve overlaps before assigning:
```python
from spacy.util import filter_spans
doc.ents = filter_spans(list(doc.ents) + my_spans)   # keeps the longest span; on equal length the first one wins
```
Alternatively `doc.from_array([ENT_IOB, ENT_TYPE], arr)`, which needs both attributes.

## spacy.explain
```python
spacy.explain("GPE")      # 'Countries, cities, states'
spacy.explain("dobj")     # works for POS tags and dependency labels too
spacy.explain("TICKET_ID")  # None, plus UserWarning W118 "not found in glossary"
```
The full list of 18 labels with meanings is in en-core-web-sm.md.

## Exporting for the static site
```python
def ents_json(doc):
    return [{"text": e.text, "label": e.label_, "start": e.start_char, "end": e.end_char,
             "id": e.ent_id_ or None} for e in doc.ents]
```
`start_char` / `end_char` are Python string indices (code points). JavaScript `String.slice` counts UTF-16 units, so they diverge after emoji or astral characters.
If the frontend highlights by offset, either normalise the text or ship pre-rendered displaCy HTML.

## Gotchas
- **MONEY spans can exclude the currency symbol**: `$49.99` came out as `49.99` (verified). If you need the symbol, check the preceding token (`doc[ent.start-1].text == "$"`), or keep the amount as-is and parse it.
- Bare numbers such as ticket IDs get random labels (MONEY, CARDINAL, DATE). Put an EntityRuler **before** `ner` so rules claim them first.
- ORG spans can swallow trailing punctuation from abbreviations: `Acme Corp.` includes the period (tokenizer exception for "Corp.").
- `doc.char_span` in `"strict"` mode returns **None** when the offsets don't hit token boundaries (verified with `(0, 4)` on "Hi, this"). Always check for None or use `alignment_mode="expand"`.
- Assigning overlapping spans raises **E1010** ("token ... included in more than one span") (verified). Use `filter_spans`.
- `doc.set_ents([...])` with the default `default="outside"` deletes all other entities. Pass `default="unmodified"` to add to them.
- `Span(doc, start, end)` takes token indices; mixing them up with character offsets is a classic bug.
- Lowercase or unusual names in emails ("maria", "j.smith") are often missed; NER F is about 0.84 even on news text.
- `ent.label_` is empty-string-safe, but `ent.ent_id_` is `""` when no ruler id was given, not None.
