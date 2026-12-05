"""Metric functions in triage/evaluation.py vs known values.

Reference values come from knowledge/nlp-evaluator/metrics.md and ner-evaluation.md, where the
same toy inputs were run through scipy 1.18.1 / scikit-learn 1.9.1 / statsmodels (not installed
here), plus small hand-computed examples.
"""
import math

import pytest

from triage.evaluation import (
    auc_mann_whitney, average_ranks, bootstrap_auc_ci, compute_evaluation, match_spans, pearson,
    span_prf_by_label, spearman, spearman_permutation_p, weighted_kappa, wilson,
)

ORD = {"low": 0, "medium": 1, "high": 2}
Y_TRUE = ["low", "low", "medium", "medium", "high", "high", "high", "medium"]
SCORE = [0.10, 0.40, 0.35, 0.60, 0.80, 0.55, 0.90, 0.20]
L = ["low", "medium", "high"]


def test_average_ranks_ties():
    # scipy.stats.rankdata([10, 20, 20, 5]) -> [2, 3.5, 3.5, 1]
    assert average_ranks([10, 20, 20, 5]) == [2.0, 3.5, 3.5, 1.0]
    assert average_ranks([1, 1, 1]) == [2.0, 2.0, 2.0]


def test_spearman_matches_scipy_toy():
    # metrics.md: stats.spearmanr(score, y_ord).statistic = 0.7433
    assert spearman(SCORE, [ORD[y] for y in Y_TRUE]) == pytest.approx(0.7433, abs=1e-4)


def test_spearman_perfect_and_constant():
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert math.isnan(spearman([1, 1, 1], [1, 2, 3]))  # scipy: ConstantInputWarning -> nan
    assert pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)


def test_permutation_p_in_range():
    # metrics.md: scipy permutation_test p = 0.0452 (9999 resamples); ours uses 2000, so loose bounds
    p = spearman_permutation_p(SCORE, [ORD[y] for y in Y_TRUE])
    assert 0.02 < p < 0.09


def test_auc_high_vs_low_toy():
    # metrics.md: roc_auc_score on the non-medium rows = 1.0
    keep = [(s, y == "high") for s, y in zip(SCORE, Y_TRUE) if y != "medium"]
    assert auc_mann_whitney([s for s, _ in keep], [p for _, p in keep]) == 1.0


def test_auc_hand_computed_with_ties():
    # pos {0.8, 0.4}, neg {0.4, 0.1}: pairs 0.8>0.4, 0.8>0.1, 0.4=0.4 (0.5), 0.4>0.1 -> 3.5/4
    assert auc_mann_whitney([0.8, 0.4, 0.4, 0.1], [True, True, False, False]) == pytest.approx(0.875)
    assert auc_mann_whitney([1, 1, 1, 1], [True, False, True, False]) == pytest.approx(0.5)
    assert math.isnan(auc_mann_whitney([1, 2], [True, True]))


def test_bootstrap_ci_contains_point():
    s = [0.8, 0.4, 0.4, 0.1, 0.7, 0.2, 0.6, 0.3]
    y = [True, True, False, False, True, False, True, False]
    lo, hi = bootstrap_auc_ci(s, y, n_resamples=300)
    assert lo <= auc_mann_whitney(s, y) <= hi


def test_weighted_kappa_toy():
    band = ["low" if s < 1 / 3 else "medium" if s < 2 / 3 else "high" for s in SCORE]
    # metrics.md: cohen_kappa_score(..., labels=L, weights="quadratic") = 0.6667
    assert weighted_kappa(Y_TRUE, band, L, "quadratic") == pytest.approx(2 / 3, abs=1e-4)
    # alphabetical label order gives the WRONG 0.5 (gotcha in metrics.md)
    assert weighted_kappa(Y_TRUE, band, sorted(L), "quadratic") == pytest.approx(0.5, abs=1e-4)
    assert weighted_kappa(["a", "b"], ["a", "b"], ["a", "b"], None) == pytest.approx(1.0)


def test_wilson_known_values():
    # ner-evaluation.md: wilson(42, 50) = (0.7149, 0.9166), same as statsmodels method="wilson"
    lo, hi = wilson(42, 50)
    assert lo == pytest.approx(0.7149, abs=1e-4) and hi == pytest.approx(0.9166, abs=1e-4)
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-4)


def test_span_matching_exact_and_overlap():
    # ner-evaluation.md example: exact p=r=f=0.333, partial 0.667
    gold = [(1, 0, 14, "PERSON"), (1, 20, 30, "ORG"), (2, 5, 9, "PRODUCT")]
    pred = [(1, 0, 4, "PERSON"), (1, 20, 30, "ORG"), (2, 40, 45, "PRODUCT")]
    assert match_spans(gold, pred, "exact") == 1
    assert match_spans(gold, pred, "overlap") == 2
    res = span_prf_by_label(gold, pred, ["PERSON", "ORG", "PRODUCT"])
    assert res["micro"]["exact"]["f1"] == pytest.approx(0.333)
    assert res["micro"]["overlap"]["f1"] == pytest.approx(0.667)
    assert res["PERSON"]["exact"]["r"] == 0.0 and res["PERSON"]["overlap"]["r"] == 1.0
    # a gold span can only be matched once in overlap mode
    assert match_spans([(1, 0, 10, "DATE")], [(1, 0, 3, "DATE"), (1, 5, 9, "DATE")], "overlap") == 1


def _ticket(i, label, score, typ="Incident", subject="", urgency=0.0):
    return {"id": "T%d" % i, "subject": subject, "body": "Body text number %d about a login problem." % i,
            "label_priority": label, "type": typ, "queue": "Q",
            "nltk": {"urgency": urgency, "frustration": 0.0, "vader": {"compound": 0.0}, "reasons": []},
            "spacy": {"entities": []},
            "both": {"priority_score": score, "band": "high" if score >= 40 else "medium" if score >= 18 else "low"}}


def test_compute_evaluation_shape_and_json_safe():
    import json

    ts = [_ticket(i, lab, s, subject="Urgent" if i == 0 else "")
          for i, (lab, s) in enumerate([("high", 80), ("high", 50), ("medium", 30), ("medium", 20),
                                        ("low", 10), ("low", 5), ("high", 45), ("low", 25)])]
    ev = compute_evaluation(ts, nlp=None, include_dev=False)
    json.dumps(ev, allow_nan=False)  # JSON-safe: no NaN
    assert ev["n"] == 8
    for k in ("spearman", "auc", "spearman_score_vs_label", "auc_high_vs_low", "auc_high_vs_rest",
              "mean_score_by_label", "band_by_label", "baselines", "caveats", "by_type"):
        assert k in ev
    assert ev["auc_high_vs_low"] == 1.0
    assert ev["mean_score_by_label"]["high"] == pytest.approx(58.333)
    assert ev["baselines"]["random"]["auc_high_vs_low"] == 0.5
    assert ev["baselines"]["rule_subject_contains_urgent"]["n_flagged"] == 1
    assert sum(sum(r.values()) for r in ev["band_by_label"].values()) == 8
