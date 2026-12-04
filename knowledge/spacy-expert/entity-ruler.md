# EntityRuler: rule-based entities (TICKET_ID, ORDER_ID, PRODUCT)

Source:
- https://spacy.io/api/entityruler (official source `website/docs/api/entityruler.mdx`)
- https://spacy.io/usage/rule-based-matching#entityruler and the token-pattern sections #adding-patterns-attributes, #adding-patterns-attributes-extended, #regex, #quantifiers, #pattern-validation (`website/docs/usage/rule-based-matching.mdx`)
- https://spacy.io/api/matcher (`website/docs/api/matcher.mdx`)

Fetch note: spacy.io was blocked by the sandbox proxy (403); pages were read from the official .mdx sources in explosion/spaCy master.
Every pattern below was **run and verified** with spaCy 3.8.18 + en_core_web_sm 3.8.0 on 2026-12-04.

## Adding it and configuring it
```python
ruler = nlp.add_pipe("entity_ruler", before="ner", config={
    "phrase_matcher_attr": "LOWER",  # phrase patterns match case-insensitively (default None = exact ORTH)
    "validate": True,                # validate patterns against the JSON schema (default False)
    "overwrite_ents": True,          # replace overlapping existing ents (default False)
    "ent_id_sep": "||",              # internal separator for label||id
})
```
- **Before `ner`**: the statistical NER "respects the existing entity spans and adjusts its predictions around them". This is the recommended setup for IDs.
- **After `ner`**: the ruler only adds spans that don't overlap model entities, unless `overwrite_ents=True`.
- Overlapping matches inside the ruler: the **longest** match wins; on equal length the one that occurs **first** in the Doc wins.
- `phrase_validation` is **not** a config option in spaCy v3. Passing it raises `ConfigValidationError` (verified). Use `validate`.
- Other API: `len(ruler)`, `"LABEL" in ruler`, `ruler.labels`, `ruler.ent_ids`, `ruler.patterns`, `ruler.remove(id)` (v3.2.1+), `to_bytes`/`from_bytes`.

## Pattern formats
```python
{"label": "ORG", "pattern": "Apple"}                                        # phrase pattern (string, PhraseMatcher)
{"label": "GPE", "pattern": [{"LOWER": "san"}, {"LOWER": "francisco"}]}     # token pattern (list of dicts, Matcher)
{"label": "GPE", "pattern": [...], "id": "san-francisco"}                   # id -> ent.ent_id_ / ent.id_
```
Several patterns can share one `id`, so variants map to one canonical entity (`ent.ent_id_ == "san-francisco"`).

### Token attributes (keys are case-insensitive: `LOWER` == `lower`)
`ORTH`/`TEXT`, `NORM`, `LOWER`, `LENGTH`, `IS_ALPHA`, `IS_ASCII`, `IS_DIGIT`, `IS_LOWER`, `IS_UPPER`, `IS_TITLE`, `IS_PUNCT`, `IS_SPACE`, `IS_STOP`,
`IS_SENT_START`, `LIKE_NUM`, `LIKE_URL`, `LIKE_EMAIL`, `SPACY`, `POS`, `TAG`, `MORPH`, `DEP`, `LEMMA`, `SHAPE`, `ENT_TYPE`, `_` (custom extensions), `OP`.
### Extended values
`{"IN": [...]}`, `{"NOT_IN": [...]}`, `{"REGEX": "..."}`, `{"FUZZY": ...}` (v3.5), `IS_SUBSET`/`IS_SUPERSET`/`INTERSECTS`, and `==, >=, <=, >, <` for numeric attributes (for example `"LENGTH": {">=": 4}`).
**REGEX runs on a single token**, never across tokens. For multi-token regex, use `re.finditer(doc.text)` + `doc.char_span`.
### OP quantifiers
`!` (0 times), `?` (0 or 1), `+` (1 or more), `*` (0 or more), `{n}`, `{n,m}`, `{n,}`, `{,m}`. No nested quantifiers. `{}` is a wildcard token.

## How the tokenizer splits our IDs (verified, en_core_web_sm)
| Text | Tokens |
|---|---|
| `#48213` | `#`, `48213` (2 tokens) |
| `ticket#48213` | `ticket#48213` (1 token; no space, so no split) |
| `TKT-10293`, `ORD-99812`, `TKT10293` | **1 token** each (letter-digit hyphen is not split) |
| `123-4567`, `555-1234` | `123`, `-`, `4567` (3 tokens) |
| `no.` | `no`, `.` |
| `2026-11-30` | `2026`, `-`, `11`, `-`, `30` |

## Triage patterns (verified)
```python
NUM_PREFIX = {"LOWER": {"IN": ["no", "no.", ".", "number", "#", ":"]}, "OP": "*"}
patterns = [
  # TICKET_ID
  {"label": "TICKET_ID", "id": "ticket", "pattern": [{"ORTH": "#"}, {"IS_DIGIT": True, "LENGTH": {">=": 4}}]},          # "#48213"
  {"label": "TICKET_ID", "id": "ticket", "pattern": [{"TEXT": {"REGEX": r"^TKT-?\d{4,}$"}}]},                         # "TKT-10293", "TKT10293"
  {"label": "TICKET_ID", "id": "ticket", "pattern": [{"LOWER": {"IN": ["ticket", "case"]}}, NUM_PREFIX,
                                                       {"IS_DIGIT": True, "LENGTH": {">=": 4}}]},                     # "ticket 48213", "ticket #48213"
  # ORDER_ID
  {"label": "ORDER_ID", "id": "order", "pattern": [{"TEXT": {"REGEX": r"^ORD-?\d{4,}$"}}]},                           # "ORD-99812"
  {"label": "ORDER_ID", "id": "order", "pattern": [{"LOWER": "order"}, NUM_PREFIX, {"SHAPE": "ddd"}, {"ORTH": "-"},
                                                     {"IS_DIGIT": True, "LENGTH": 4}]},                              # "order 123-4567", "Order no. 555-1234"
]
PRODUCTS = ["SmartHub Pro", "SmartHub Pro 2", "CloudSync", "Acme Router X1"]
patterns += [{"label": "PRODUCT", "id": p.lower().replace(" ", "-"), "pattern": p} for p in PRODUCTS]
with nlp.select_pipes(enable=[]):   # phrase patterns only need the tokenizer; avoids W012 and is faster
    ruler.add_patterns(patterns)
```
Verified results:
```text
'Still waiting on #48213.'        [('#48213', 'TICKET_ID', 'ticket')]
'Re: ticket #48213 still open'    [('ticket #48213', 'TICKET_ID', 'ticket')]
'See TKT-10293 and TKT10293.'     [('TKT-10293','TICKET_ID','ticket'), ('TKT10293','TICKET_ID','ticket')]
'My order 123-4567 was late'      [('order 123-4567', 'ORDER_ID', 'order')]
'Refund for ORD-99812 please'     [('ORD-99812', 'ORDER_ID', 'order')]
'Order no. 555-1234 from Acme Corp.'  [('Order no. 555-1234','ORDER_ID','order'), ('Acme Corp.','ORG','')]
"my smarthub pro 2 and the SmartHub Pro won't pair"  [('smarthub pro 2','PRODUCT','smarthub-pro-2'), ('SmartHub Pro','PRODUCT','smarthub-pro')]
'Call 555-1234 about it'          []     # no "order" keyword -> not an order id (intended)
```
Normalise the ID afterwards: `re.search(r"(?:TKT|ORD)-?\d+|\d{3}-\d{4}|\d{4,}", ent.text).group()` gives `48213`, `TKT-10293`, `123-4567`.

## Saving and loading patterns (JSONL)
```python
ruler.to_disk("build/patterns.jsonl")   # *.jsonl suffix: patterns only, one JSON object per line
ruler.to_disk("build/entity_ruler")     # directory: patterns.jsonl + cfg
ruler = nlp.add_pipe("entity_ruler", before="ner").from_disk("build/patterns.jsonl")
nlp.to_disk("build/pipeline")           # the ruler and its patterns are saved with the pipeline
```
Verified JSONL line: `{"label":"TICKET_ID","pattern":[{"ORTH":"#"},{"IS_DIGIT":true,"LENGTH":{">=":4}}],"id":"ticket"}`.
Verified `cfg`: `{"overwrite":true,"phrase_matcher_attr":"LOWER","ent_id_sep":"||"}`. **`validate` is not stored**; `from_disk("x.jsonl")` uses the config of the ruler you add.

## Matcher (the engine behind token patterns)
`Matcher(vocab, validate=False)`; `matcher.add(key, [pattern, ...], *, on_match=None, greedy=None)` with `greedy` set to `"FIRST"` or `"LONGEST"`;
`matcher(doc, as_spans=False)` returns `(match_id, start, end)` tuples, or `Span`s with `as_spans=True`. Use it for non-entity rules such as urgency phrases.

## Gotchas
- `SHAPE` collapses runs longer than 4: `48213` has shape `dddd`, the same as `4821`. Don't rely on SHAPE for exact length; use `LENGTH`.
- `IS_DIGIT` is False for `1,250.00` and `TKT-10293`, because tokens with punctuation inside are not digits. `LIKE_NUM` is True for `1,250.00` and `four` (verified).
- `to_disk("dir/patterns.jsonl")` raises `FileNotFoundError` if `dir/` doesn't exist (verified). Create it first.
- With `phrase_matcher_attr` set, `add_patterns` runs the whole pipeline over every phrase and emits **W012** for each one (verified). Wrap the call in `nlp.select_pipes(enable=[])`.
- Keyword patterns include the keyword in the span ("ticket #48213"), which is noisy in displaCy. Either accept that or normalise the ID in post-processing.
- A label must be one string; custom labels (`TICKET_ID`) have no `spacy.explain` entry (returns None + W118).
- Statistical ORG/PRODUCT may still tag brand names; check that `PRODUCT` came from the ruler with `ent.ent_id_ != ""`.
- Since v3 the factory name is the string `"entity_ruler"`; `nlp.add_pipe(EntityRuler(...))` (v2 style) is an error.
