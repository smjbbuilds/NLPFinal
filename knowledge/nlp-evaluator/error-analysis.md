# Error analysis: how to do it and report it honestly

Source (read 2026-12-04 via Firecrawl):
- https://web.stanford.edu/~jurafsky/slp3/ (book index, Aug 19 2026 release) and chapter PDF
  https://web.stanford.edu/~jurafsky/slp3/4.pdf (sections 4.9 Evaluation: Precision, Recall, F-measure; 4.10 Test sets and
  Cross-validation; 4.11 Statistical Significance Testing)
- https://developers.google.com/machine-learning/crash-course/overfitting/dividing-datasets
- https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall (only a page summary
  was retrieved, not the full text)

## Principles from the sources
- **Accuracy is misleading with unbalanced classes** (SLP3 4.9: a "no pie" classifier gets 99.99% accuracy and finds nothing).
  Our labels are skewed (high 125 / medium 129 / low 46), so lead with per-class recall/precision and ranking metrics.
- **Confusion matrix** = system output vs gold labels; for multi-class, **macroaverage** (mean over classes; "more appropriate
  when performance on all the classes is equally important") vs **microaverage** (pooled; "dominated by the more frequent
  class"). SLP3's own 3-class example is Urgent / Normal / Spam - the same shape as our task.
- **Dev vs test** (SLP3 4.10): tune on the **devset**, then run once on the "hitherto unseen" test set. Looking at test data
  to design features is "peeking ... such cheating would cause us to overestimate the performance". Common practice: fixed
  test set, cross-validation inside the training/dev data.
- **Google MLCC**: repeatedly using test results to change hyperparameters/features makes the model "implicitly fit the
  peculiarities of the test set"; use train/validation/test and expect validation and test sets to "wear out". Remove
  test examples that duplicate training/dev examples. A good test set is large enough, representative of the dataset and of
  real-world data, and has zero duplicates of training examples.
- **Significance** (SLP3 4.11, ch. 18): compare systems with a paired bootstrap or randomization test, not by eyeballing F1.

## Our setting: rules, not a trained model - the dev/test discipline still applies
The urgency keyword list, VADER thresholds and score->band cut-offs are "hyperparameters". Fix the split **before** looking:
```python
import random, csv
rows = list(csv.DictReader(open("data/sample_tickets.csv", encoding="utf-8")))
ids = sorted(r["ticket_id"] for r in rows)
random.Random(43).shuffle(ids)                       # seed 43 as planned in docs/03-dataset-research.md
dev, test = set(ids[:100]), set(ids[100:])           # tune keywords/thresholds on dev only; report on test (n=200)
```
Run on 2026-12-04: dev 100 / test 200; test class counts high 83, medium 86, low 31 (so AUC high-vs-low on test uses
114 tickets). No exact duplicate subject+body-prefix pairs were found in the 300-row sample.
Write the split to a file and commit it, so nobody re-draws until the numbers look good.

## Procedure
1. **Global numbers** on test: Spearman, AUC high vs low, confusion matrix + per-class report (metrics.md).
2. **Confusion slices**: for each off-diagonal cell (e.g. label=high, band=low) list n and 3-5 ticket ids.
3. **Worst errors by score**: top-10 false negatives (label high, lowest score) and top-10 false positives (label low,
   highest score). Show subject + first sentence + score components (keyword hits, VADER compound).
4. **Attribute each error**: `our_error` (missed keyword, negation, polite phrasing), `label_noise` (label contradicts text,
   e.g. "Urgent:" subject labelled medium), `ambiguous`. Two people label if possible; report the split.
5. **Sub-group slices**: by `type` (Incident vs Request/Change/Problem), `queue`, empty subject (34 rows), text length.
6. **Fix on dev only**, re-run, then report test once. Log every change made after seeing dev results.

```python
def worst_errors(rows, score, k=10):
    hi = sorted((r for r in rows if r["priority"] == "high"), key=score)[:k]          # missed urgent tickets
    lo = sorted((r for r in rows if r["priority"] == "low"), key=score, reverse=True)[:k]  # false alarms
    return hi, lo
```

## Reporting checklist (honest write-up)
- Data: source, licence, n per class, synthetic nature, label provenance (generator-assigned, weak).
- Split: how/when it was fixed, seed, n dev / n test; state that test was used once (or say how often).
- Metrics with uncertainty: n, permutation p-values or bootstrap CIs; baseline (random AUC = 0.5; majority class accuracy = 129/300 = 0.43 for "medium").
- Per-class results, not only accuracy/macro-F1.
- Concrete error examples, including ones that make the system look bad, and the share attributed to label noise.
- Limitations: weak labels, synthetic polite text, VADER out-of-domain, no gold NER, small `low` class (46).
- What was **not** evaluated (e.g. frustration has no label; live Pyodide path assumed identical to build-time path - test it).

## Gotchas
- "Label noise" is not a free excuse: count it with a second annotator, and show examples where *we* are wrong.
- Tuning thresholds to maximise test kappa/accuracy and then reporting that number is test-set leakage.
- Near-duplicate synthetic tickets across dev and test inflate results (MLCC duplicate warning); check by exact/normalised subject+body.
- Report the medium class honestly: tercile bands force a third of tickets into "medium" whatever the score distribution.
