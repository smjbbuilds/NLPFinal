# Recipes for triage: tested EntityRuler + NER + noun chunks + root verb/dobj extraction

Source:
- https://spacy.io/usage/rule-based-matching#entityruler, https://spacy.io/api/entityruler, https://spacy.io/usage/linguistic-features (noun chunks, navigating the parse), https://spacy.io/usage/visualizers (read from official .mdx sources; see the other notes)
- Run for real on 2026-12-04: venv `/tmp/claude-0/s/713019337326/scratchpad/spacyvenv` (Python 3.13.18, `pip install spacy` gave **3.8.18**, plus the
  en_core_web_sm-3.8.0 wheel from https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl).
  Script: `/tmp/claude-0/s/713019337326/scratchpad/recipe/triage_demo.py`. It also wrote `triage.json` and `e1.html` to `e3.html` (displaCy fragments).

## Script (exactly as run)
```python
import json, re, warnings
import spacy
from spacy import displacy
warnings.filterwarnings("ignore", message=r"\[W006\]")

nlp = spacy.load("en_core_web_sm")
PRODUCTS = ["SmartHub Pro", "SmartHub Pro 2", "CloudSync", "Acme Router X1"]
NUM_PREFIX = {"LOWER": {"IN": ["no", "no.", ".", "number", "#", ":"]}, "OP": "*"}
PATTERNS = [
    {"label": "TICKET_ID", "id": "ticket", "pattern": [{"ORTH": "#"}, {"IS_DIGIT": True, "LENGTH": {">=": 4}}]},
    {"label": "TICKET_ID", "id": "ticket", "pattern": [{"TEXT": {"REGEX": r"^TKT-?\d{4,}$"}}]},
    {"label": "TICKET_ID", "id": "ticket", "pattern": [{"LOWER": {"IN": ["ticket", "case"]}}, NUM_PREFIX, {"IS_DIGIT": True, "LENGTH": {">=": 4}}]},
    {"label": "ORDER_ID", "id": "order", "pattern": [{"TEXT": {"REGEX": r"^ORD-?\d{4,}$"}}]},
    {"label": "ORDER_ID", "id": "order", "pattern": [{"LOWER": "order"}, NUM_PREFIX, {"SHAPE": "ddd"}, {"ORTH": "-"}, {"IS_DIGIT": True, "LENGTH": 4}]},
] + [{"label": "PRODUCT", "id": p.lower().replace(" ", "-"), "pattern": p} for p in PRODUCTS]
ruler = nlp.add_pipe("entity_ruler", before="ner", config={"phrase_matcher_attr": "LOWER", "validate": True})
with nlp.select_pipes(enable=[]):
    ruler.add_patterns(PATTERNS)
print("pipeline:", nlp.pipe_names)

ID_RE = re.compile(r"(?:TKT|ORD)-?\d+|\d{3}-\d{4}|\d{4,}")
KEEP = {"PERSON", "ORG", "PRODUCT", "DATE", "MONEY", "TICKET_ID", "ORDER_ID"}

def ent_record(e):
    rec = {"text": e.text, "label": e.label_, "start": e.start_char, "end": e.end_char, "src": "rule" if e.ent_id_ else "model"}
    if e.label_ in ("TICKET_ID", "ORDER_ID"):
        rec["value"] = ID_RE.search(e.text).group()
    elif e.label_ == "MONEY" and e.start > 0 and e.doc[e.start - 1].text in "$€£":
        rec["value"] = e.doc[e.start - 1].text + e.text        # NER span excludes the currency symbol
    elif e.label_ == "PRODUCT" and e.ent_id_:
        rec["value"] = e.ent_id_
    return rec

def phrase(tok):  # entity or noun chunk containing tok
    return next((s.text for s in list(tok.doc.ents) + list(tok.doc.noun_chunks) if s.start <= tok.i < s.end), tok.text)

def requests(doc):
    out = []
    for sent in doc.sents:
        root = sent.root
        verb = next((c for c in root.children if c.dep_ == "xcomp" and c.pos_ == "VERB"), root)  # "want to upgrade"
        if verb.pos_ != "VERB":          # skip copulas ("this is Maria") and fragments ("Good morning.")
            continue
        neg = any(c.dep_ == "neg" for c in list(verb.children) + list(root.children))
        obj = next((c for c in verb.children if c.dep_ in ("dobj", "attr")), None) or \
              next((c for c in root.children if c.dep_ in ("nsubj", "nsubjpass") and c.pos_ != "PRON"), None)
        out.append({"verb": verb.lemma_.lower(), "neg": neg, "object": phrase(obj) if obj is not None else None})
    return out

def topics(doc):
    skip = {"PERSON", "DATE", "TIME", "MONEY", "TICKET_ID", "ORDER_ID"}
    res = [" ".join(t.lemma_.lower() for t in nc if not (t.is_stop or t.is_punct or t.like_num))
           for nc in doc.noun_chunks if nc.root.pos_ != "PRON" and nc.root.ent_type_ not in skip]
    return [t for t in res if t]

EMAILS = [
    {"id": "e1", "body": "Hi team, this is Maria Lopez from Brightline Logistics. Our SmartHub Pro stopped syncing on November 28. "
                         "Ticket #48213 is still open. Please refund the $149.99 we paid for order 123-4567."},
    {"id": "e2", "body": "Hello, I'm David Chen at Northwind Traders. We were charged $2,400 twice for ORD-99812 on 12/01/2026. "
                         "Can you cancel the duplicate invoice? Reference TKT-10293."},
    {"id": "e3", "body": "Good morning. Priya Shah here (Acme Corp). I want to upgrade our CloudSync plan before January 15th. "
                         "We can't access the admin dashboard since Monday, see ticket 50122."},
]
results = []
for doc, meta in nlp.pipe(((e["body"], e) for e in EMAILS), as_tuples=True, batch_size=64):
    r = {"id": meta["id"], "entities": [ent_record(e) for e in doc.ents if e.label_ in KEEP],
         "topics": topics(doc), "requests": requests(doc)}
    results.append(r)
    print(f"=== {r['id']}"); [print("  ENT", json.dumps(e)) for e in r["entities"]]
    print("  TOPICS", r["topics"]); [print("  REQ", json.dumps(q)) for q in r["requests"]]
    doc.user_data["title"] = meta["id"]
    html = displacy.render(doc, style="ent", jupyter=False, options={"ents": sorted(KEEP),
                           "colors": {"TICKET_ID": "#ffd166", "ORDER_ID": "#f4a261", "PRODUCT": "#bfe1d9"}})
    open(f"{meta['id']}.html", "w", encoding="utf-8").write(html)
json.dump(results, open("triage.json", "w"), indent=1)
```

## Real output
```text
pipeline: ['tok2vec', 'tagger', 'parser', 'attribute_ruler', 'lemmatizer', 'entity_ruler', 'ner']
=== e1
  ENT {"text": "Maria Lopez", "label": "PERSON", "start": 17, "end": 28, "src": "model"}
  ENT {"text": "Brightline Logistics", "label": "ORG", "start": 34, "end": 54, "src": "model"}
  ENT {"text": "SmartHub Pro", "label": "PRODUCT", "start": 60, "end": 72, "src": "rule", "value": "smarthub-pro"}
  ENT {"text": "November 28", "label": "DATE", "start": 92, "end": 103, "src": "model"}
  ENT {"text": "Ticket #48213", "label": "TICKET_ID", "start": 105, "end": 118, "src": "rule", "value": "48213"}
  ENT {"text": "149.99", "label": "MONEY", "start": 153, "end": 159, "src": "model", "value": "$149.99"}
  ENT {"text": "order 123-4567", "label": "ORDER_ID", "start": 172, "end": 186, "src": "rule", "value": "123-4567"}
  TOPICS ['brightline logistics', 'smarthub pro']
  REQ {"verb": "sync", "neg": false, "object": "SmartHub Pro"}
  REQ {"verb": "refund", "neg": false, "object": "149.99"}
=== e2
  ENT {"text": "David Chen", "label": "PERSON", "start": 11, "end": 21, "src": "model"}
  ENT {"text": "2,400", "label": "MONEY", "start": 61, "end": 66, "src": "model", "value": "$2,400"}
  ENT {"text": "ORD-99812", "label": "ORDER_ID", "start": 77, "end": 86, "src": "rule", "value": "ORD-99812"}
  ENT {"text": "TKT-10293", "label": "TICKET_ID", "start": 150, "end": 159, "src": "rule", "value": "TKT-10293"}
  TOPICS ['northwind traders', 'duplicate invoice']
  REQ {"verb": "charge", "neg": false, "object": "2,400"}
  REQ {"verb": "cancel", "neg": false, "object": "the duplicate invoice"}
=== e3
  ENT {"text": "Priya Shah", "label": "PERSON", "start": 14, "end": 24, "src": "model"}
  ENT {"text": "Acme Corp", "label": "ORG", "start": 31, "end": 40, "src": "model"}
  ENT {"text": "CloudSync", "label": "PRODUCT", "start": 65, "end": 74, "src": "rule", "value": "cloudsync"}
  ENT {"text": "January 15th", "label": "DATE", "start": 87, "end": 99, "src": "model"}
  ENT {"text": "Monday", "label": "DATE", "start": 143, "end": 149, "src": "model"}
  ENT {"text": "ticket 50122", "label": "TICKET_ID", "start": 155, "end": 167, "src": "rule", "value": "50122"}
  TOPICS ['good morning', 'acme corp', 'cloudsync plan', 'admin dashboard']
  REQ {"verb": "upgrade", "neg": false, "object": "our CloudSync plan"}
  REQ {"verb": "access", "neg": true, "object": "the admin dashboard"}
```

## What worked and what didn't (from this run)
- Rules caught every ID and product: `#48213`, `ticket 50122`, `TKT-10293`, `ORD-99812`, `order 123-4567`, `SmartHub Pro`, `CloudSync`.
- The model found all 3 PERSONs, 2 of 3 ORGs, and the dates "November 28", "January 15th" and "Monday".
- **Missed:** `Northwind Traders` (ORG) in e2. In another phrasing ("I am David Chen at Northwind Traders.") the same model did tag it, so NER is context-sensitive. Fallback: a known-clients phrase list in the ruler (label ORG, `id` = client slug).
- **Missed:** `12/01/2026` is **one token** with POS NUM and no DATE label. Add a regex token pattern, e.g. `{"label": "DATE", "pattern": [{"TEXT": {"REGEX": r"^\d{1,2}/\d{1,2}/\d{2,4}$"}}]}`.
- MONEY spans exclude `$` (`149.99`, `2,400`), so the script re-attaches the symbol from the previous token.
- Topics: "good morning" leaks in from greetings. Keep a small greeting/sign-off stoplist, or drop the first sentence if it has no verb.
- Requests: `refund -> 149.99` shows that the dobj of a money phrase is the amount. Prefer the noun-chunk/entity text and keep the MONEY value separately.

## Tokenization surprises (verified with en_core_web_sm 3.8.0)
| Input | Tokens | Consequence |
|---|---|---|
| `#48213` | `#` + `48213` | pattern needs 2 tokens; the model alone labelled `48213` as MONEY/DATE/CARDINAL |
| `ticket#48213` | one token | no pattern matches; add `{"TEXT": {"REGEX": r"^ticket#\d+$"}}` if this occurs |
| `TKT-10293`, `ORD-99812` | one token each | match with a single-token REGEX; the model tagged `ORD-99812` as NORP or MONEY |
| `123-4567` | `123` `-` `4567` | 3-token pattern; NER called it CARDINAL |
| `no.` | `no` `.` | include `"."` in the prefix list |
| `2026-11-30` | 5 tokens | yet NER still produced the DATE `2026-11-30` |
| `12/01/2026` | 1 token | not tagged DATE (see above) |
| `can't` | `ca` + `n't` | lemmas `can` + `not`; dep `aux` + `neg` |
| `$1,250.00` | `$` + `1,250.00` | MONEY = `1,250.00` |
| `maria.lopez@acme.com` | 1 token | `like_email=True`; never an entity |

## Gotchas
- The ruler must go **before `ner`** (pipeline printed above). Otherwise the model's MONEY/CARDINAL guesses on IDs win, unless `overwrite_ents=True`.
- Run `add_patterns` inside `nlp.select_pipes(enable=[])` when `phrase_matcher_attr="LOWER"` to avoid W012 spam.
- `ent.ent_id_` is set only for ruler matches. That is a cheap "rule vs model" provenance flag for the UI.
- Strip quoted replies (`> ...`, "On Mon, X wrote:") and signatures before `nlp.pipe`. They duplicate entities and confuse the parser.
- Offsets are Python character indices; see entities.md for the JS UTF-16 caveat.
