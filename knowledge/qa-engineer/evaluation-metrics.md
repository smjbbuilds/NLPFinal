# Evaluation metrics: urgency score vs. the dataset's priority label

Source (read 2026-12-04; scikit-learn 1.9.1 stable, SciPy 1.18.0 stable):
- https://scikit-learn.org/stable/modules/model_evaluation.html (sections 3.4.4.5 Cohen's kappa, 3.4.4.6 confusion matrix, 3.4.4.7 classification report, 3.4.4.9 precision/recall/F)
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.classification_report.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html

The code below was run locally (sklearn and scipy installed from PyPI) on 2026-12-04, and the outputs shown are real.

## Our setting
- Ground truth is **weak**: `priority` in `data/sample_tickets.csv` (this sample has `low` / `medium` / `high`. Other datasets add `critical`).
- The app produces a **continuous** urgency score (keywords plus VADER negativity), not a class.
- So: (1) use a rank correlation on the raw score, which needs no thresholds, then (2) optionally bin the score into classes and report a confusion matrix, per-class P/R/F1 and weighted kappa.

## Definitions (from the docs)
- **Confusion matrix** `C[i, j]` = number of samples whose true label is i and predicted label is j. Rows are truth, columns are predictions. `labels=` fixes the row/column order. Otherwise sklearn uses the sorted labels, which would be alphabetical: `high, low, medium`. `normalize='true'|'pred'|'all'`.
- **Precision**: "ability of the classifier not to label as positive a sample that is negative". **Recall**: "ability ... to find all the positive samples". **F1**: harmonic mean of the two.
- Averages in multiclass: **macro** = unweighted mean of per-class scores (the arithmetic mean of per-class F1, not F1 of mean P and R). **weighted** = weighted by support. **micro** over all labels equals accuracy.
- **classification_report(y_true, y_pred, labels=, target_names=, digits=2, output_dict=False, zero_division='warn')** prints per-class precision, recall, f1-score and support plus averages. `output_dict=True` returns unrounded numbers, which is better for JSON and tests.
- **Cohen's kappa** κ = (p_o − p_e) / (1 − p_e). It ranges from −1 to 1, and 0 means chance-level agreement. `weights=None|'linear'|'quadratic'`. The User Guide says scores "above .8 are generally considered good agreement". It also says kappa is "intended to compare labelings by different human annotators, not a classifier versus a ground truth". Report it for our score-vs-label case with that caveat, and use it properly for the 2-annotator frustration labels.
- **Spearman ρ** (`scipy.stats.spearmanr(a, b, nan_policy='propagate', alternative='two-sided')`) is a nonparametric measure of monotonicity in [−1, 1]. It returns a result with `.statistic` and `.pvalue`. The docs say the p-value "is only accurate for very large samples (>500 observations)". For smaller n they recommend `scipy.stats.permutation_test` with `permutation_type='pairings'`. Our n = 300, so use the permutation test.

## Recipe
```python
import numpy as np, pandas as pd
from scipy import stats
from sklearn.metrics import confusion_matrix, classification_report, cohen_kappa_score

ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}
df = pd.read_csv("data/sample_tickets.csv")
y_ord = df["priority"].map(ORDER).to_numpy()
score = df["urgency_score"].to_numpy()          # produced by the build step

# 1) threshold-free: rank correlation
rho = stats.spearmanr(score, y_ord).statistic
perm = stats.permutation_test((score,), lambda x: stats.spearmanr(x, y_ord).statistic,
                              permutation_type="pairings", n_resamples=9999,
                              random_state=0)
print(rho, perm.pvalue)

# 2) monotonic means per class (should rise low < medium < high)
print(df.groupby("priority")["urgency_score"].describe())

# 3) binned evaluation
labels = ["low", "medium", "high"]
cuts = np.quantile(score, np.cumsum(df["priority"].value_counts(normalize=True)
                                    .reindex(labels).to_numpy())[:-1])
pred = np.array(labels)[np.digitize(score, cuts)]
print(confusion_matrix(df["priority"], pred, labels=labels))
print(classification_report(df["priority"], pred, labels=labels, zero_division=0))
print(cohen_kappa_score(y_ord, pd.Series(pred).map(ORDER), weights="quadratic"))
```

Toy run (8 rows, cut points 0.33 and 0.66) gave: Spearman ρ = 0.869 (asymptotic p = 0.005, which is not trustworthy at n = 8), confusion matrix `[[2,0,0],[0,3,0],[0,1,2]]`, accuracy 0.88, macro-F1 0.89, unweighted κ = 0.81, quadratic κ = 0.89.

## Choosing cut points honestly
- **Quantile matching** (above): pick cuts so the predicted class proportions equal the true label proportions. There's no tuning on the labels beyond their marginal distribution, so it's defensible for a weak-label sanity check.
- **Tuned thresholds** (for example, maximize macro-F1) must be chosen on one split and reported on another. With 300 rows, use 5-fold CV or report it as optimistic.
- Always compare against a **baseline**: predict the majority class (`medium` here). Macro-F1 exposes it, accuracy hides it. In the sample the classes are high 125 / medium 129 / low 46.

## What to report (minimum)
1. Spearman ρ with a permutation p-value, and n.
2. Urgency score distribution per priority class (median and IQR, box plot).
3. Confusion matrix with the label order fixed as `low, medium, high`.
4. classification_report (macro and weighted), plus the majority baseline.
5. Quadratic-weighted κ, with the annotator-vs-classifier caveat.
6. A few false-negative "high" tickets for error analysis.

## Gotchas
- Without `labels=`, sklearn sorts the labels alphabetically (`high, low, medium`), which scrambles an ordinal matrix.
- `zero_division='warn'` silently treats 0/0 as 0 and prints warnings. Set it explicitly.
- If `spearmanr` gets a constant input it warns `ConstantInputWarning` and returns `nan`. Guard against a score column that is all zeros (for example, the keyword list failed to load).
- Ties: an ordinal label with 3 levels has massive ties. Spearman handles ties by average ranks, but ρ is bounded below 1 even for a perfect scorer.
- Unweighted kappa treats low→high the same as low→medium. For ordinal labels use `weights='quadratic'` (or `'linear'`) and say which one you used.
- The labels come from a synthetic generator and are noisy. The documented example is TCK-0003: "Urgent: ..." labelled `medium`. A modest ρ (~0.3) can be a good result. Don't over-tune to the noise.
