# Metrics: urgency/frustration score vs the weak `priority` label

Source (read 2026-12-04 via Firecrawl; SciPy 1.18.0 stable docs, scikit-learn 1.9.1 stable docs):
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html
- https://scikit-learn.org/stable/modules/model_evaluation.html (3.4.4.5 Cohen's kappa, 3.4.4.6 Confusion matrix, 3.4.4.7 Classification report, 3.4.4.15.1 ROC AUC binary case)
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_auc_score.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html

All code here was run on 2026-12-04 (Python 3, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1 in a scratch venv); outputs
shown are real. See also `../qa-engineer/evaluation-metrics.md` (overlapping recipe written for the QA agent).

## What each metric answers
| Metric | Question | Inputs | Doc facts |
|---|---|---|---|
| Spearman rho | Does the score rank tickets in label order? (no threshold) | score, label mapped low=0, medium=1, high=2 | `spearmanr(a, b=None, axis=0, nan_policy='propagate', alternative='two-sided')` -> `.statistic`, `.pvalue`. p-value "only accurate for very large samples (>500 observations)"; for smaller n use `permutation_test(..., permutation_type='pairings')`. Constant input -> `ConstantInputWarning`, returns nan |
| ROC AUC high vs low | P(random high ticket scores above random low ticket) | drop `medium`; y = 1 for high | `roc_auc_score(y_true, y_score, *, average='macro', sample_weight=None, max_fpr=None, multi_class='raise', labels=None)`; binary y_score = score of the **greater label** (`classes_[1]`). Gini = 2*AUC - 1 |
| Confusion matrix | Where do score bands land vs labels? | thresholded bands | `C[i, j]` = true i, predicted j (rows = truth). `normalize='true'|'pred'|'all'` |
| classification_report | Per-class P/R/F1 + macro/weighted avg | bands vs labels | prints precision, recall, f1-score, support, accuracy, macro avg, weighted avg |
| Cohen's kappa (quadratic) | Agreement beyond chance, penalising far misses more | bands vs labels (ordinal) | kappa = (p_o - p_e)/(1 - p_e); `weights=None|'linear'|'quadratic'`; User Guide: "intended to compare labelings by different human annotators, not a classifier versus a ground truth"; "above .8 ... good agreement" |

## scipy / sklearn recipe (toy data, real output)
```python
from scipy import stats
from sklearn.metrics import roc_auc_score, confusion_matrix, classification_report, cohen_kappa_score
ORD = {"low": 0, "medium": 1, "high": 2}
y_true = ["low","low","medium","medium","high","high","high","medium"]
score  = [0.10, 0.40, 0.35, 0.60, 0.80, 0.55, 0.90, 0.20]
y_ord = [ORD[y] for y in y_true]
stats.spearmanr(score, y_ord)                       # statistic 0.7433, pvalue 0.0346 (asymptotic)
stats.permutation_test((score,), lambda x: stats.spearmanr(x, y_ord).statistic,
    permutation_type="pairings", n_resamples=9999, random_state=0).pvalue   # 0.0452
keep = [y != "medium" for y in y_true]
roc_auc_score([int(y == "high") for y, k in zip(y_true, keep) if k],
              [s for s, k in zip(score, keep) if k])                         # 1.0
band = ["low" if s < 1/3 else "medium" if s < 2/3 else "high" for s in score]
L = ["low", "medium", "high"]                       # ALWAYS pass labels= in ordinal order
confusion_matrix(y_true, band, labels=L)            # [[1 1 0] [1 2 0] [0 1 2]]
print(classification_report(y_true, band, labels=L, zero_division=0))   # macro F1 0.62, accuracy 0.62
cohen_kappa_score(y_true, band, labels=L, weights="quadratic")          # 0.6667
cohen_kappa_score(y_true, band, weights="quadratic")                    # 0.5  <- WRONG: alphabetical order
```

## Pure-Python equivalents (no numpy needed; for a lean build or Pyodide)
- Spearman = Pearson correlation of the **average ranks** (ties share the mean rank).
- AUC = Mann-Whitney U1 / (n1 * n0), with U1 = R1 - n1(n1+1)/2 and R1 = sum of average ranks of positives
  (ties count 1/2, exactly what `roc_auc_score` does).
- Weighted kappa = 1 - sum(w_ij O_ij) / sum(w_ij E_ij), E_ij = row_i * col_j / n, w_ij = |i-j| (linear) or (i-j)^2 (quadratic).

Verified on 300 synthetic rows with heavy ties: matches `spearmanr` (0.402589...), `roc_auc_score` (0.770324...) and
`cohen_kappa_score` for None/linear/quadratic to >= 15 decimals.
```python
def average_ranks(xs):
    """1-based ranks; ties get the mean of their positions (like scipy.stats.rankdata 'average')."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks

def pearson(a, b):
    n = len(a); ma = sum(a) / n; mb = sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = sum((x - ma) ** 2 for x in a); vb = sum((y - mb) ** 2 for y in b)
    return cov / math.sqrt(va * vb)

def spearman(a, b):
    return pearson(average_ranks(a), average_ranks(b))

def auc_mann_whitney(scores, is_pos):
    """P(score_pos > score_neg) + 0.5 * P(tie) == sklearn roc_auc_score."""
    ranks = average_ranks(scores)
    n1 = sum(1 for p in is_pos if p); n0 = len(is_pos) - n1
    r1 = sum(r for r, p in zip(ranks, is_pos) if p)
    u1 = r1 - n1 * (n1 + 1) / 2
    return u1 / (n1 * n0)

def weighted_kappa(y1, y2, labels, weights="quadratic"):
    k = len(labels); idx = {l: i for i, l in enumerate(labels)}; n = len(y1)
    O = [[0] * k for _ in range(k)]
    for a, b in zip(y1, y2):
        O[idx[a]][idx[b]] += 1
    r = [sum(row) for row in O]; c = [sum(O[i][j] for i in range(k)) for j in range(k)]
    def w(i, j):
        d = abs(i - j)
        return d if weights == "linear" else d * d if weights == "quadratic" else (0 if d == 0 else 1)
    num = sum(w(i, j) * O[i][j] for i in range(k) for j in range(k))
    den = sum(w(i, j) * r[i] * c[j] / n for i in range(k) for j in range(k))
    return 1 - num / den

```
(`import math` at the top. A `wilson()` interval helper is in `ner-evaluation.md`.)

## Reporting template
"Spearman rho = 0.xx (permutation p = ..., n = 300); ROC AUC high vs low = 0.xx (n_high = 125, n_low = 46);
quadratic-weighted kappa of tercile bands vs labels = 0.xx. Labels are weak (see weak-labels-note.md)."

## Gotchas
- **Label order**: sklearn sorts string labels alphabetically (`high, low, medium`). For confusion matrices and especially
  *weighted* kappa pass `labels=["low","medium","high"]` or map to 0/1/2 first (toy example: 0.667 vs a wrong 0.5).
- Spearman p-value is asymptotic; with n = 300 prefer the permutation test (SciPy's own advice for n < 500).
- AUC needs both classes present; dropping `medium` leaves 171 tickets (125 high, 46 low) - report those n.
- Do not pick thresholds for bands on the evaluation rows (see error-analysis.md: dev/test split).
- `classification_report` warns on zero-division classes; set `zero_division=0` explicitly and say so.
- Kappa of a model vs labels is a non-standard use per the sklearn User Guide; present it as a secondary number.
