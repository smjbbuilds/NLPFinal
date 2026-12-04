# NLP evaluator knowledge folder

Reference notes for the agent that evaluates the **Client Inbox Triage** NLP outputs: NLTK (VADER frustration, urgency
keyword score, FreqDist, bigram collocations) and spaCy (`en_core_web_sm` NER, EntityRuler for ticket/order IDs and
products, noun-chunk topics), run at build time over the 300-row synthetic sample `data/sample_tickets.csv`, whose
`priority` label (low/medium/high) is **weak ground truth**. NLTK also runs in the browser via Pyodide.

All notes were written from official/authoritative sources fetched on **2026-12-04**; each lists the exact URLs. Code was
run locally (Python 3, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, spaCy 3.8.18, NLTK 3.10.4 in a scratch venv).

## Read these before answering
1. `weak-labels-note.md` - PROJECT-SPECIFIC: why `priority` is noisy and what that means for every number we report.
2. `metrics.md` - Spearman, ROC AUC high vs low, confusion matrix, classification_report, quadratic kappa; pure-Python equivalents.
3. `error-analysis.md` - dev/test split (seed 43), confusion slices, worst FN/FP, honest reporting checklist.
4. `vader-validity.md` - what VADER was validated on (social media etc.), output semantics, limits for support emails.
5. `ner-evaluation.md` - entity-level P/R/F, exact vs partial spans, spaCy Scorer, en_core_web_sm scores, spot-check with Wilson CI.

## Cheat sheet
| Question | Answer (note) |
|---|---|
| Main urgency metric | Spearman rho score vs low=0/medium=1/high=2 + ROC AUC high vs low (metrics) |
| p-value for Spearman, n=300 | Permutation test; SciPy says asymptotic p is accurate only for > 500 obs (metrics) |
| AUC without sklearn | Mann-Whitney U1/(n1*n0) with average ranks (metrics, tested to match) |
| Ordinal agreement | `cohen_kappa_score(..., labels=["low","medium","high"], weights="quadratic")` - pass labels! (metrics) |
| Is VADER validated for emails? | No: tweets, NYT editorials, movie and Amazon review snippets (vader-validity) |
| VADER neutral band | compound in (-0.05, 0.05); README convention (vader-validity) |
| en_core_web_sm NER scores | P/R/F 0.84/0.84/0.84 on its OntoNotes-based eval, not our domain (ner-evaluation) |
| Partial-match NER | Not in spaCy Scorer; use our `span_prf(mode="partial")`, report exact first (ner-evaluation) |
| Precision CI for a spot-check | 95% Wilson interval, e.g. 42/50 -> 0.71-0.92 (ner-evaluation) |
| Where to tune thresholds | Dev split only (100 tickets, seed 43); report on test (200) once (error-analysis) |

## Fetch log (what worked, what failed)
- WebFetch could not resolve any external host in this session (developer.mozilla.org, www.w3.org first; others not retried).
  All web pages were read with the Firecrawl scrape tool; GitHub raw files via curl.
- Worked: docs.scipy.org, scikit-learn.org (API pages + User Guide), nltk.org howto, spacy.io (scorer, models/en),
  raw.githubusercontent.com (VADER README), ojs.aaai.org (paper page), web.stanford.edu SLP3 index + ch. 4 and 18 PDFs,
  developers.google.com MLCC (dividing-datasets full text; accuracy-precision-recall only as a summary), Wikipedia (Firecrawl).
- Failed: curl to en.wikipedia.org and www.itl.nist.gov (proxy 403); NIST e-Handbook not used. Firecrawl with an
  `includeTags` filter on the Wikipedia page errored once; a plain scrape worked.
- NLTK 3.10.4 `nltk.download()` refused to download through the container proxy (see vader-validity.md gotchas).

## Related folders
- `../qa-engineer/evaluation-metrics.md` - overlapping metric recipe for tests.
- `../nltk-expert/vader.md`, `../spacy-expert/en-core-web-sm.md`, `../spacy-expert/entity-ruler.md` - how the features are built.
- `../dataviz-engineer/` - how to chart score-by-label distributions and confusion matrices accessibly.
