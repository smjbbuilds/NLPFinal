# NER evaluation: P/R/F, exact vs partial spans, spaCy Scorer, manual spot-check with Wilson CI

Source (read 2026-12-04 via Firecrawl):
- https://spacy.io/api/scorer (Scorer.score, Scorer.score_spans, get_ner_prf)
- https://spacy.io/models/en (en_core_web_sm 3.8.0 accuracy table and label scheme)
- https://web.stanford.edu/~jurafsky/slp3/18.pdf (SLP3 Aug 2026 draft, ch. 18 "Evaluation of Named Entity Recognition")
- https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval (Wilson score interval section)
  (NIST e-Handbook https://www.itl.nist.gov/ was tried as an alternative source but blocked by the network proxy.)

## Definitions (SLP3 ch. 18)
- NER is evaluated with **recall, precision and F1**; "the *entity* rather than the word is the unit of response".
- Segmentation makes this harsh: labelling *Jane* instead of *Jane Villanueva* "would cause two errors, a false positive
  for O and a false negative for I-PER". To compare two systems' F1, SLP3 points to the paired bootstrap or randomization test.

## spaCy's Scorer (spaCy v3 API)
- `Scorer.score(examples)` returns, for NER, `ents_p`, `ents_r`, `ents_f`, `ents_per_type`.
- `Scorer.score_spans(examples, attr, *, getter, has_annotation, labeled=True, allow_overlap=False)` -> `{attr}_p/_r/_f`
  and `{attr}_per_type`. With `labeled=False` "two spans will be considered equal if their start and end match,
  irrespective of their label". So spaCy scores **exact boundary** matches; there is no built-in partial-overlap credit.
- `get_ner_prf(examples)`: micro-PRF and per-entity PRF.

Tested (spaCy 3.8.18, blank `en` + EntityRuler, 2026-12-04):
```python
import spacy
from spacy.training import Example
from spacy.scorer import Scorer
nlp = spacy.blank("en")
ruler = nlp.add_pipe("entity_ruler")
ruler.add_patterns([{"label": "TICKET_ID", "pattern": [{"TEXT": {"REGEX": r"^TCK-\d{4}$"}}]},
                    {"label": "PRODUCT", "pattern": "MacBook Pro"}])
text = "Ticket TCK-0042 about my MacBook Pro and Dell XPS."
gold = {"entities": [(7, 15, "TICKET_ID"), (25, 36, "PRODUCT"), (41, 49, "PRODUCT")]}
ex = Example(nlp(text), Example.from_dict(nlp.make_doc(text), gold).reference)
Scorer.score_spans([ex], "ents")
# {'ents_p': 1.0, 'ents_r': 0.667, 'ents_f': 0.8,
#  'ents_per_type': {'PRODUCT': {'p': 1.0, 'r': 0.5, 'f': 0.667}, 'TICKET_ID': {'p': 1.0, 'r': 1.0, 'f': 1.0}}}
```

## Reported model scores: en_core_web_sm 3.8.0 (spacy.io/models/en)
`ENTS_P 0.84, ENTS_R 0.84, ENTS_F 0.84` (md: 0.84/0.85/0.85; lg: 0.85/0.86/0.86; trf: 0.90/0.90/0.90). Training sources:
OntoNotes 5 (+ ClearNLP conversion, WordNet 3.0). Genre: "written text (blogs, news, comments)". 18 labels: CARDINAL DATE
EVENT FAC GPE LANGUAGE LAW LOC MONEY NORP ORDINAL ORG PERCENT PERSON PRODUCT QUANTITY TIME WORK_OF_ART.
=> These are **in-domain** (OntoNotes) numbers. Do not quote 0.84 as our accuracy on support emails.

## Exact vs partial matching (pure Python)
Exact = same boundaries and label (spaCy's labeled behaviour). Partial = same label and any character overlap - a
lenient project convention (not a spaCy feature); always report exact first and partial second.
```python
def span_prf(gold, pred, mode="exact"):
    """gold/pred: lists of (doc_id, start_char, end_char, label).
    exact  : same doc, same boundaries, same label (what spaCy's labeled score_spans counts).
    partial: same doc, same label, character overlap > 0 (lenient; each gold matched at most once)."""
    if mode == "exact":
        g, p = set(gold), set(pred)
        tp = len(g & p)
    else:
        used, tp = set(), 0
        for (d, s, e, l) in pred:
            for i, (gd, gs, ge, gl) in enumerate(gold):
                if i not in used and d == gd and l == gl and s < ge and gs < e:
                    used.add(i); tp += 1; break
    P = tp / len(pred) if pred else 0.0
    R = tp / len(gold) if gold else 0.0
    F = 2 * P * R / (P + R) if P + R else 0.0
    return {"tp": tp, "p": P, "r": R, "f": F}
# gold=[(1,0,14,'PERSON'),(1,20,30,'ORG'),(2,5,9,'PRODUCT')]; pred=[(1,0,4,'PERSON'),(1,20,30,'ORG'),(2,40,45,'PRODUCT')]
# exact -> p=r=f=0.333 ; partial -> p=r=f=0.667   (tested 2026-12-04)
```

## Manual spot-check protocol (we have no gold NER annotations)
1. Freeze the pipeline version and the 300-ticket output. Fix a seed.
2. **Stratify** by source and label: model NER (ORG, PRODUCT, GPE, PERSON, DATE...) vs EntityRuler (TICKET_ID, ORDER_ID,
   product list). Sample N = 50 per stratum where available (all if fewer), without replacement.
3. Show each entity in context (sentence) to the annotator, blind to stratum if possible. Mark **correct** (span and label
   right), **boundary error** (label right, span wrong), **label error**, or **not an entity**.
4. Precision = correct / N, with a **95% Wilson interval**; also report the lenient precision (correct + boundary).
5. Recall needs gold: annotate all entities in a random 20-30 tickets and compute exact/partial P/R/F with `span_prf`.
6. Report per-stratum tables; give 3-5 error examples per stratum.

Wilson score interval (Wikipedia): w = [p + z^2/(2n) +/- z*sqrt(p(1-p)/n + z^2/(4n^2))] / (1 + z^2/n). It is asymmetric,
has no overshoot or zero-width problem, "can be safely employed with small samples and skewed observations", unlike
the normal-approximation (Wald) interval which is unreliable for small n or p near 0 or 1.
```python
import math
def wilson(successes, n, z=1.959963984540054):     # z for 95%
    p = successes / n; denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return centre - half, centre + half
wilson(42, 50)   # (0.7149, 0.9166) - identical to statsmodels proportion_confint(42, 50, method="wilson")
```
Report as: "PRODUCT precision 0.84 (42/50; 95% Wilson CI 0.71-0.92)".

## Gotchas
- Our sample has **masked IDs** (`<acc_num>`, `<tel_num>`, `<name>`, `<email>`) and no money/dates (docs/03-dataset-research.md):
  EntityRuler ID patterns will find little; test them on a hand-made fixture and say so.
- Rule-based entities are not automatically correct: regexes over-match (e.g. version numbers as order IDs). Spot-check them too.
- spaCy's ruler and the statistical NER can overlap; decide (and document) whether the ruler runs before `ner` (ruler wins) or after.
- Exact-match F punishes boundary errors twice (SLP3). Present exact and partial side by side rather than only the kinder number.
- With N = 50 the 95% Wilson interval is roughly +/- 0.1 wide; do not over-interpret differences between strata.
