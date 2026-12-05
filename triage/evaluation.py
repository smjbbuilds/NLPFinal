"""Honest quality metrics for Client Inbox Triage (pure Python; no numpy/scipy/sklearn).

Entry point: ``compute_evaluation(tickets, nlp=None) -> dict`` (JSON-safe, floats rounded to 3).
It is called by ``scripts/build.py`` with the built ticket records (triage-data-contract) and
writes ``summary.json["evaluation"]``; ``scripts/evaluate.py`` prints it as a report.

What it measures
1. Priority score vs. the dataset's weak ``priority`` label (low=0, medium=1, high=2):
   Spearman rho (+ permutation p), ROC AUC high-vs-low and high-vs-rest (Mann-Whitney, with a
   bootstrap CI), mean/median score per label, label x band table, quadratic-weighted kappa,
   baselines (random, "urgent" keyword rule, majority class), component scores, by-type means,
   and a label-learnability probe (Naive Bayes trained on the dev slice only).
2. If ``nlp`` is given: entity P/R/F1 per label on ``data/entity_test_cases.jsonl`` (exact and
   lenient overlap; full pipeline and model-only ablation), and urgency-band agreement with the
   curator's ``expected_urgency`` on the same 28 cases.

Metric formulas follow knowledge/nlp-evaluator/metrics.md and ner-evaluation.md (Spearman =
Pearson on average ranks; AUC = U1/(n1*n0); weighted kappa; Wilson score interval).
The labels are generator-assigned and the data is synthetic: every number here is weak evidence.
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTITY_CASES = ROOT / "data" / "entity_test_cases.jsonl"
DEV_CSV = ROOT / "data" / "dev_tickets.csv"
LEXICON = Path(__file__).resolve().parent / "lexicon.json"

ORD = {"low": 0, "medium": 1, "high": 2}
LABELS = ["low", "medium", "high"]
BANDS = ["low", "medium", "high", "critical"]
GOLD_ENTITY_LABELS = ["PERSON", "ORG", "PRODUCT", "DATE", "MONEY", "TICKET_ID", "ORDER_ID"]
# contract group -> gold label of the test set (TIME is in group "date", so it is scored as DATE)
GROUP_TO_GOLD = {"person": "PERSON", "company": "ORG", "product": "PRODUCT", "date": "DATE",
                 "money": "MONEY", "ticket_id": "TICKET_ID", "order_id": "ORDER_ID"}
URGENT_RE = re.compile(r"\burgent", re.IGNORECASE)
N_PERMUTATIONS = 2000
N_BOOTSTRAP = 1000
SEED = 0


# --------------------------------------------------------------------------- metric functions
def r3(x):
    """Round to 3 decimals; None/NaN -> None (JSON-safe)."""
    if x is None:
        return None
    x = float(x)
    if math.isnan(x) or math.isinf(x):
        return None
    return round(x, 3)


def average_ranks(xs):
    """1-based ranks; ties get the mean of their positions (scipy rankdata 'average')."""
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
    n = len(a)
    if n < 2:
        return float("nan")
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va == 0 or vb == 0:
        return float("nan")  # constant input (scipy: ConstantInputWarning, nan)
    return cov / math.sqrt(va * vb)


def spearman(a, b):
    return pearson(average_ranks(a), average_ranks(b))


def spearman_permutation_p(a, b, n_resamples=N_PERMUTATIONS, seed=SEED):
    """Two-sided permutation p-value for Spearman rho ('pairings'), with the +1 correction."""
    ra, rb = average_ranks(a), average_ranks(b)
    obs = pearson(ra, rb)
    if math.isnan(obs):
        return float("nan")
    rng = random.Random(seed)
    rb = list(rb)
    hits = 0
    for _ in range(n_resamples):
        rng.shuffle(rb)
        if abs(pearson(ra, rb)) >= abs(obs) - 1e-12:
            hits += 1
    return (hits + 1) / (n_resamples + 1)


def auc_mann_whitney(scores, is_pos):
    """P(score_pos > score_neg) + 0.5 * P(tie); equals sklearn roc_auc_score."""
    n1 = sum(1 for p in is_pos if p)
    n0 = len(is_pos) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    ranks = average_ranks(scores)
    r1 = sum(r for r, p in zip(ranks, is_pos) if p)
    return (r1 - n1 * (n1 + 1) / 2) / (n1 * n0)


def bootstrap_auc_ci(scores, is_pos, n_resamples=N_BOOTSTRAP, seed=SEED, alpha=0.05):
    """Percentile bootstrap CI for AUC, resampling within each class (keeps both classes)."""
    pos = [s for s, p in zip(scores, is_pos) if p]
    neg = [s for s, p in zip(scores, is_pos) if not p]
    if not pos or not neg:
        return [None, None]
    rng = random.Random(seed)
    vals = []
    for _ in range(n_resamples):
        bp = [pos[rng.randrange(len(pos))] for _ in pos]
        bn = [neg[rng.randrange(len(neg))] for _ in neg]
        vals.append(auc_mann_whitney(bp + bn, [True] * len(bp) + [False] * len(bn)))
    vals.sort()
    lo = vals[int(math.floor(alpha / 2 * n_resamples))]
    hi = vals[min(n_resamples - 1, int(math.ceil((1 - alpha / 2) * n_resamples)) - 1)]
    return [lo, hi]


def weighted_kappa(y1, y2, labels, weights="quadratic"):
    """Cohen's kappa with None/'linear'/'quadratic' weights; labels in ordinal order."""
    k = len(labels)
    idx = {l: i for i, l in enumerate(labels)}
    n = len(y1)
    O = [[0] * k for _ in range(k)]
    for a, b in zip(y1, y2):
        O[idx[a]][idx[b]] += 1
    r = [sum(row) for row in O]
    c = [sum(O[i][j] for i in range(k)) for j in range(k)]

    def w(i, j):
        d = abs(i - j)
        if weights == "linear":
            return d
        if weights == "quadratic":
            return d * d
        return 0 if d == 0 else 1

    num = sum(w(i, j) * O[i][j] for i in range(k) for j in range(k))
    den = sum(w(i, j) * r[i] * c[j] / n for i in range(k) for j in range(k))
    return 1 - num / den if den else float("nan")


def wilson(successes, n, z=1.959963984540054):
    """95% Wilson score interval for a binomial proportion."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, centre - half), min(1.0, centre + half))


def prf(tp, n_pred, n_gold):
    p = tp / n_pred if n_pred else 0.0
    r = tp / n_gold if n_gold else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def match_spans(gold, pred, mode="exact"):
    """gold/pred: lists of (doc_id, start, end, label). Returns tp count.

    exact  : same doc, boundaries and label.
    overlap: same doc and label, any character overlap; each gold span matched at most once.
    """
    if mode == "exact":
        return len(set(gold) & set(pred))
    used, tp = set(), 0
    for (d, s, e, l) in pred:
        for i, (gd, gs, ge, gl) in enumerate(gold):
            if i not in used and d == gd and l == gl and s < ge and gs < e:
                used.add(i)
                tp += 1
                break
    return tp


def span_prf_by_label(gold, pred, labels):
    """Per-label and micro P/R/F1 for exact and overlap matching."""
    out = {}
    for lab in list(labels) + ["_micro"]:
        g = [x for x in gold if lab == "_micro" or x[3] == lab]
        p = [x for x in pred if lab == "_micro" or x[3] == lab]
        row = {"n_gold": len(g), "n_pred": len(p)}
        for mode in ("exact", "overlap"):
            tp = match_spans(g, p, mode)
            P, R, F = prf(tp, len(p), len(g))
            row[mode] = {"tp": tp, "p": r3(P), "r": r3(R), "f1": r3(F)}
        out["micro" if lab == "_micro" else lab] = row
    return out


# --------------------------------------------------------------------------- helpers
def _mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def _median(xs):
    if not xs:
        return float("nan")
    s = sorted(xs)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def _band3(band):
    """Collapse the 4 score bands to the 3 label levels (critical counts as high)."""
    return "high" if band == "critical" else band


def _ranking_block(score, y_ord, with_ci=False):
    """Spearman vs 0/1/2, AUC high-vs-low and high-vs-rest for one score."""
    hl = [(s, y == 2) for s, y in zip(score, y_ord) if y != 1]
    out = {
        "spearman": r3(spearman(score, y_ord)),
        "auc_high_vs_low": r3(auc_mann_whitney([s for s, _ in hl], [p for _, p in hl])),
        "auc_high_vs_rest": r3(auc_mann_whitney(score, [y == 2 for y in y_ord])),
    }
    if with_ci:
        out["spearman_perm_p"] = r3(spearman_permutation_p(score, y_ord))
        out["auc_high_vs_low_ci95"] = [r3(v) for v in bootstrap_auc_ci([s for s, _ in hl], [p for _, p in hl])]
    return out


def _subject_body(t):
    return (t.get("subject") or ""), (t.get("body") or "")


def _nb_tokens(text):
    from .text import content_tokens

    return set(content_tokens(text))


def label_learnability_probe(sample_tickets, dev_path=DEV_CSV):
    """Bernoulli-ish multinomial Naive Bayes (add-one) trained on the DEV slice only, scored on
    the evaluation sample: log P(high|text) - log P(low|text). If even a supervised bag-of-words
    model cannot rank the sample, the labels carry little textual signal. Not used for tuning."""
    from .text import clean_email

    if not Path(dev_path).exists():
        return None
    with open(dev_path, newline="", encoding="utf-8") as fh:
        dev = list(csv.DictReader(fh))
    counts = {lab: Counter() for lab in LABELS}
    docs = Counter()
    for r in dev:
        lab = r["priority"]
        if lab not in counts:
            continue
        docs[lab] += 1
        counts[lab].update(_nb_tokens(clean_email((r["subject"] or "") + "\n\n" + (r["body"] or ""))))
    vocab = set().union(*counts.values())
    tot = {lab: sum(counts[lab].values()) for lab in LABELS}
    V = len(vocab) or 1

    def logp(lab, toks):
        lp = math.log((docs[lab] + 1) / (len(dev) + 3))
        for t in toks:
            if t in vocab:
                lp += math.log((counts[lab][t] + 1) / (tot[lab] + V))
        return lp

    scores, y = [], []
    for t in sample_tickets:
        s, b = _subject_body(t)
        toks = _nb_tokens(clean_email(s + "\n\n" + b))
        scores.append(logp("high", toks) - logp("low", toks))
        y.append(ORD[t["label_priority"]])
    out = _ranking_block(scores, y)
    out["trained_on"] = "data/dev_tickets.csv (n=%d, seed 43; disjoint from the sample)" % len(dev)
    return out


def label_learnability_cv(sample_tickets, dev_path=DEV_CSV, k=5, seed=1):
    """k-fold cross-validated Naive Bayes over sample + dev (diagnostic of label/text dependence
    only; nothing is tuned on it). Returns ranking metrics of the out-of-fold high-vs-low log-odds."""
    from .text import clean_email

    rows = [((t.get("subject") or "") + "\n\n" + (t.get("body") or ""), t["label_priority"])
            for t in sample_tickets if t.get("label_priority") in ORD]
    if Path(dev_path).exists():
        with open(dev_path, newline="", encoding="utf-8") as fh:
            rows += [((r["subject"] or "") + "\n\n" + (r["body"] or ""), r["priority"])
                     for r in csv.DictReader(fh) if r["priority"] in ORD]
    random.Random(seed).shuffle(rows)
    toks = [_nb_tokens(clean_email(t)) for t, _ in rows]
    scores = [0.0] * len(rows)
    for f in range(k):
        cnt = {lab: Counter() for lab in LABELS}
        docs = Counter()
        for i, (_, lab) in enumerate(rows):
            if i % k != f:
                cnt[lab].update(toks[i])
                docs[lab] += 1
        V = len(set().union(*cnt.values())) or 1
        tot = {lab: sum(cnt[lab].values()) for lab in LABELS}

        def lp(lab, ts):
            return math.log(docs[lab] + 1) + sum(math.log((cnt[lab][w] + 1) / (tot[lab] + V)) for w in ts)

        for i in range(len(rows)):
            if i % k == f:
                scores[i] = lp("high", toks[i]) - lp("low", toks[i])
    out = _ranking_block(scores, [ORD[lab] for _, lab in rows])
    out["n"] = len(rows)
    out["method"] = "%d-fold CV multinomial Naive Bayes (add-one), sample + dev rows, seed %d" % (k, seed)
    return out


def dev_slice_check(lexicon, sia=None, dev_path=DEV_CSV):
    """NLTK-only priority on the dev slice (where the lexicon was tuned) - for comparison."""
    from .scoring import priority, score_text
    from .text import clean_email

    if not Path(dev_path).exists():
        return None
    with open(dev_path, newline="", encoding="utf-8") as fh:
        dev = list(csv.DictReader(fh))
    score, y = [], []
    for r in dev:
        blk = score_text(clean_email((r["subject"] or "") + "\n\n" + (r["body"] or "")), lexicon, sia)
        score.append(priority(blk, None, lexicon)["priority_score"])
        y.append(ORD[r["priority"]])
    out = {"n": len(dev), "label_counts": dict(Counter(r["priority"] for r in dev))}
    out.update(_ranking_block(score, y))
    out["note"] = "NLTK-only score (no spaCy boosts); the lexicon/weights were tuned on these rows."
    return out


# --------------------------------------------------------------------------- priority vs label
def evaluate_priority(tickets):
    ts = [t for t in tickets if t.get("label_priority") in ORD]
    y = [ORD[t["label_priority"]] for t in ts]
    score = [t["both"]["priority_score"] for t in ts]
    bands = [t["both"]["band"] for t in ts]
    out = {"n": len(ts), "label_counts": {l: y.count(ORD[l]) for l in LABELS}}

    main = _ranking_block(score, y, with_ci=True)
    out["spearman_score_vs_label"] = main["spearman"]
    out["spearman_perm_p"] = main["spearman_perm_p"]
    out["auc_high_vs_low"] = main["auc_high_vs_low"]
    out["auc_high_vs_low_ci95"] = main["auc_high_vs_low_ci95"]
    out["auc_high_vs_rest"] = main["auc_high_vs_rest"]
    out["n_auc_high_vs_low"] = out["label_counts"]["high"] + out["label_counts"]["low"]

    out["mean_score_by_label"] = {l: r3(_mean([s for s, yy in zip(score, y) if yy == ORD[l]])) for l in LABELS}
    out["median_score_by_label"] = {l: r3(_median([s for s, yy in zip(score, y) if yy == ORD[l]])) for l in LABELS}
    table = {l: {b: 0 for b in BANDS} for l in LABELS}
    for b, yy in zip(bands, y):
        table[LABELS[yy]][b] += 1
    out["band_by_label"] = table
    out["band_counts"] = {b: bands.count(b) for b in BANDS}
    b3 = [_band3(b) for b in bands]
    lab3 = [LABELS[yy] for yy in y]
    out["band_accuracy_3class"] = r3(sum(a == b for a, b in zip(b3, lab3)) / len(ts)) if ts else None
    out["kappa_quadratic_band3_vs_label"] = r3(weighted_kappa(lab3, b3, LABELS, "quadratic")) if ts else None

    # ---- baselines
    subj_urgent = [1 if URGENT_RE.search(_subject_body(t)[0]) else 0 for t in ts]
    any_urgent = [1 if URGENT_RE.search(" ".join(_subject_body(t))) else 0 for t in ts]
    majority = max(LABELS, key=lambda l: y.count(ORD[l]))
    out["baselines"] = {
        "random": {"auc_high_vs_low": 0.5, "auc_high_vs_rest": 0.5, "spearman": 0.0},
        "majority_class": {"label": majority, "accuracy": r3(y.count(ORD[majority]) / len(ts)) if ts else None},
        "rule_subject_contains_urgent": dict(_ranking_block(subj_urgent, y), n_flagged=sum(subj_urgent),
                                             flagged_by_label=dict(Counter(lab for lab, f in zip(lab3, subj_urgent) if f))),
        "rule_subject_or_body_contains_urgent": dict(_ranking_block(any_urgent, y), n_flagged=sum(any_urgent),
                                                     flagged_by_label=dict(Counter(lab for lab, f in zip(lab3, any_urgent) if f))),
    }

    # ---- components
    comp = {}
    getters = {
        "urgency_only": lambda t: t["nltk"]["urgency"],
        "frustration_only": lambda t: t["nltk"]["frustration"],
        "vader_negativity": lambda t: -t["nltk"]["vader"]["compound"],
        "n_entities": lambda t: len(t.get("spacy", {}).get("entities", [])),
    }
    for name, g in getters.items():
        try:
            comp[name] = _ranking_block([g(t) for t in ts], y)
        except (KeyError, TypeError):
            comp[name] = None
    try:
        from .scoring import priority, load_lexicon

        lex = load_lexicon(str(LEXICON))
        nltk_only = [priority(t["nltk"], None, lex)["priority_score"] for t in ts]
        comp["nltk_only_priority"] = _ranking_block(nltk_only, y)
    except Exception:  # noqa: BLE001 - optional diagnostic
        comp["nltk_only_priority"] = None
    out["components"] = comp
    out["spearman_frustration_only"] = comp["frustration_only"]["spearman"] if comp.get("frustration_only") else None
    out["spearman_urgency_only"] = comp["urgency_only"]["spearman"] if comp.get("urgency_only") else None

    # ---- by type: does the label follow the type? does our score?
    by_type = {}
    for typ in sorted({t.get("type") or "?" for t in ts}):
        idx = [i for i, t in enumerate(ts) if (t.get("type") or "?") == typ]
        by_type[typ] = {
            "n": len(idx),
            "mean_label_0_2": r3(_mean([y[i] for i in idx])),
            "share_high": r3(_mean([1.0 if y[i] == 2 else 0.0 for i in idx])),
            "mean_score": r3(_mean([score[i] for i in idx])),
            "mean_urgency": r3(_mean([ts[i]["nltk"]["urgency"] for i in idx])),
        }
    out["by_type"] = by_type
    out["neutral_vader_share"] = r3(_mean([1.0 if -0.05 < t["nltk"]["vader"]["compound"] < 0.05 else 0.0 for t in ts]))
    return out


# --------------------------------------------------------------------------- entity test set
def load_entity_cases(path=ENTITY_CASES):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _pred_spans(case_id, entities):
    spans, extra = [], Counter()
    for e in entities:
        gold_label = GROUP_TO_GOLD.get(e["group"])
        if gold_label is None:
            extra[e["label"]] += 1  # GPE/LOC/NORP/...: no gold for these labels
            continue
        spans.append((case_id, e["start"], e["end"], gold_label))
    return spans, extra


def evaluate_entities(nlp, cases=None):
    """Entity P/R/F1 on the hand-written test set (full pipeline + model-only ablation)."""
    from .spacy_analysis import analyze_texts
    from .text import clean_email

    cases = cases if cases is not None else load_entity_cases()
    cleaned = [clean_email(c["text"]) for c in cases]
    changed = [c["id"] for c, t in zip(cases, cleaned) if t != c["text"]]
    # offsets must align with gold: score the raw text if cleaning changed anything
    texts = [c["text"] for c in cases]
    gold = [(c["id"], e["start"], e["end"], e["label"]) for c in cases for e in c["entities"]]

    def run(results):
        pred, extra = [], Counter()
        for c, r in zip(cases, results):
            sp, ex = _pred_spans(c["id"], r["entities"])
            pred += sp
            extra.update(ex)
        return pred, extra

    full_results = analyze_texts(texts, nlp=nlp)
    pred, extra = run(full_results)
    out = {
        "n_cases": len(cases),
        "n_gold_spans": len(gold),
        "clean_email_changed_cases": changed,
        "full_pipeline": span_prf_by_label(gold, pred, GOLD_ENTITY_LABELS),
        "unscored_predictions_by_label": dict(sorted(extra.items())),
    }
    # model-only ablation: disable the EntityRuler (shows what the rules add)
    if "entity_ruler" in nlp.pipe_names:
        with nlp.select_pipes(disable=["entity_ruler"]):
            mo_pred, _ = run(analyze_texts(texts, nlp=nlp))
        out["model_only_no_ruler"] = {k: {"exact_f1": v["exact"]["f1"], "overlap_f1": v["overlap"]["f1"]}
                                      for k, v in span_prf_by_label(gold, mo_pred, GOLD_ENTITY_LABELS).items()}
    # error listing (exact mismatches) for the report
    gset, pset = set(gold), set(pred)
    text_of = {c["id"]: c["text"] for c in cases}
    fn = sorted(gset - pset)
    fp = sorted(pset - gset)
    out["errors"] = {
        "false_negatives": [{"id": d, "label": l, "text": text_of[d][s:e]} for d, s, e, l in fn],
        "false_positives": [{"id": d, "label": l, "text": text_of[d][s:e]} for d, s, e, l in fp],
    }
    return out, full_results, cases


def evaluate_expected_urgency(cases, spacy_results, lexicon, sia=None):
    """Band agreement with the curator's expected_urgency on the 28 test cases (small n)."""
    from .combine import both_block
    from .scoring import priority, score_text
    from .text import clean_email

    rows = []
    for c, r in zip(cases, spacy_results):
        if c.get("expected_urgency") not in ORD:
            continue
        blk = score_text(clean_email(c["text"]), lexicon, sia)
        both = both_block(blk, r["entities"], lexicon)
        nl = priority(blk, None, lexicon)
        rows.append((c["id"], c["expected_urgency"], both["priority_score"], both["band"], nl["priority_score"], nl["band"]))
    y = [ORD[r[1]] for r in rows]
    exp = [r[1] for r in rows]
    out = {"n": len(rows), "expected_counts": dict(Counter(exp))}
    for name, si, bi in (("nltk_plus_spacy", 2, 3), ("nltk_only", 4, 5)):
        sc = [r[si] for r in rows]
        b3 = [_band3(r[bi]) for r in rows]
        conf = {l: {b: 0 for b in LABELS} for l in LABELS}
        for e, b in zip(exp, b3):
            conf[e][b] += 1
        blk = _ranking_block(sc, y)
        blk.update({
            "band_accuracy_3class": r3(sum(a == b for a, b in zip(exp, b3)) / len(rows)) if rows else None,
            "kappa_quadratic": r3(weighted_kappa(exp, b3, LABELS, "quadratic")) if rows else None,
            "expected_by_band3": conf,
            "mean_score_by_expected": {l: r3(_mean([s for s, e in zip(sc, exp) if e == l])) for l in LABELS},
        })
        out[name] = blk
    acc = out["nltk_plus_spacy"]["band_accuracy_3class"]
    if acc is not None:
        k = round(acc * len(rows))
        out["nltk_plus_spacy"]["band_accuracy_wilson95"] = [r3(v) for v in wilson(k, len(rows))]
    out["per_case"] = [{"id": r[0], "expected": r[1], "score": r[2], "band": r[3]} for r in rows]
    return out


# --------------------------------------------------------------------------- spot-check (real sample)
SPOTCHECK = ROOT / "data" / "entity_spotcheck.jsonl"
SPOT_N, SPOT_SEED, SPOT_MAX_OTHER = 40, 7, 20
VERDICTS = ("correct", "boundary", "label", "not_entity")


def _product_list():
    data = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
    return {x.strip().lower() for x in data["products"]}


def stratum(e, plist=None):
    """'product_list' = PRODUCT span that is exactly an entry of data/products.json (ruler list,
    partly compiled from names seen in this sample); 'other' = everything else (model NER, ID/
    money/date rules, partial product names)."""
    plist = plist if plist is not None else _product_list()
    return "product_list" if e["label"] == "PRODUCT" and e["text"].lower() in plist else "other"


def spotcheck_sample(tickets, n=SPOT_N, seed=SPOT_SEED, max_other=SPOT_MAX_OTHER):
    """Stratified, deterministic sample of n entities from the built tickets.

    Stratum 'other' (model NER, rules, non-list products) gets up to max_other entities, the rest
    comes from 'product_list'. A plain random sample would be ~95% list look-ups, which says little
    about the statistical model. Returns (picked, pool_sizes)."""
    plist = _product_list()
    pool = {"other": [], "product_list": []}
    for t in sorted(tickets, key=lambda t: t["id"]):
        for e in sorted(t["spacy"]["entities"], key=lambda e: (e["start"], e["end"], e["label"])):
            pool[stratum(e, plist)].append((t, e))
    rng = random.Random(seed)
    k_other = min(max_other, len(pool["other"]))
    picked = rng.sample(pool["other"], k_other)
    picked += rng.sample(pool["product_list"], min(n - k_other, len(pool["product_list"])))
    return picked, {k: len(v) for k, v in pool.items()}


def context(t, e, width=70):
    from .text import clean_email

    text = clean_email((t.get("subject") or "") + "\n\n" + (t.get("body") or ""))
    s, en = e["start"], e["end"]
    left = text[max(0, s - width):s].replace("\n", " / ")
    right = text[en:en + width].replace("\n", " / ")
    return "%s[[%s]]%s" % (left, text[s:en], right)


def key(tid, e):
    return (tid, e["start"], e["end"], e["label"], e["text"])


def load_spot_labels(path=SPOTCHECK):
    labels = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                labels[(r["ticket_id"], r["start"], r["end"], r["label"], r["text"])] = r
    return labels


def score_spotcheck(tickets):
    picked, pool_n = spotcheck_sample(tickets)
    labels = load_spot_labels()
    rows, missing = [], []
    for t, e in picked:
        r = labels.get(key(t["id"], e))
        if r is None:
            missing.append({"ticket_id": t["id"], "text": e["text"], "label": e["label"]})
        else:
            rows.append(r)
    n = len(rows)
    correct = sum(r["verdict"] == "correct" for r in rows)
    lenient = sum(r["verdict"] in ("correct", "boundary") for r in rows)
    by_group = {}
    for r in rows:
        g = by_group.setdefault(r["group"], {"n": 0, "correct": 0})
        g["n"] += 1
        g["correct"] += r["verdict"] == "correct"
    plist = _product_list()
    split = {}
    for name in ("other", "product_list"):
        rr = [r for r in rows if stratum(r, plist) == name]
        c = sum(r["verdict"] == "correct" for r in rr)
        split[name] = {"pool": pool_n[name], "n": len(rr), "correct": c,
                       "precision": round(c / len(rr), 3) if rr else None,
                       "wilson95": [round(v, 3) for v in wilson(c, len(rr))] if rr else None}
    tot = sum(pool_n.values())
    if all(split[k]["precision"] is not None for k in split if pool_n[k]):
        out_w = sum(split[k]["precision"] * pool_n[k] for k in split if pool_n[k]) / tot
    else:
        out_w = None
    out = {
        "by_stratum": split,
        "precision_strict_pool_weighted": round(out_w, 3) if out_w is not None else None,
        "pool_size": tot, "pool_by_stratum": pool_n, "n_sampled": len(picked), "n_labelled": n, "unlabelled": missing,
        "seed": SPOT_SEED,
        "verdicts": {v: sum(r["verdict"] == v for r in rows) for v in VERDICTS},
        "by_group": by_group,
    }
    if n:
        lo, hi = wilson(correct, n)
        llo, lhi = wilson(lenient, n)
        out.update({"precision_strict": round(correct / n, 3), "wilson95_strict": [round(lo, 3), round(hi, 3)],
                    "precision_lenient": round(lenient / n, 3), "wilson95_lenient": [round(llo, 3), round(lhi, 3)]})
    out["errors"] = [r for r in rows if r["verdict"] != "correct"]
    return out



# --------------------------------------------------------------------------- entry point
CAVEATS = [
    "Priority labels are generator-assigned weak labels on synthetic, formulaic emails; they are not human judgements of the text.",
    "The urgency lexicon and weights were tuned on data/dev_tickets.csv (seed 43, n=100), disjoint from the 300-row evaluation sample.",
    "The entity test set (28 cases) is NOT fully held out: the spaCy ruler was adjusted after seeing results on it (TICKET_ID/ORDER_ID/MONEY conventions), and its product names are in data/products.json, so ruler-label scores are optimistic.",
    "expected_urgency on the 28 test cases is one author's judgement (n=28: 10/9/9); intervals are wide.",
    "VADER was validated on social media, editorials and review snippets, not support emails (Hutto & Gilbert 2014).",
    "The ordinal labels have only 3 levels with many ties; AUC/Spearman use average ranks for ties.",
]


def compute_evaluation(tickets, nlp=None, lexicon=None, include_dev=True):
    """Return the JSON-safe ``evaluation`` block for summary.json."""
    from .scoring import load_lexicon, make_sia

    lexicon = lexicon or load_lexicon(str(LEXICON))
    out = {"n": len([t for t in tickets if t.get("label_priority") in ORD])}
    out["priority_vs_label"] = evaluate_priority(tickets)
    # flatten the headline numbers for consumers (UI, summary)
    pv = out["priority_vs_label"]
    for k in ("spearman_score_vs_label", "spearman_perm_p", "auc_high_vs_low", "auc_high_vs_low_ci95", "auc_high_vs_rest",
              "mean_score_by_label", "band_by_label", "baselines", "spearman_frustration_only", "spearman_urgency_only", "by_type"):
        out[k] = pv[k]
    # short aliases read by site/js/charts.js for the score-vs-label caption
    out["spearman"] = pv["spearman_score_vs_label"]
    out["auc"] = pv["auc_high_vs_low"]
    out["roc_auc"] = pv["auc_high_vs_low"]
    out["labels_note"] = "weak, generator-assigned labels on synthetic data"
    sia = None
    if include_dev:
        try:
            sia = make_sia()
            out["label_learnability_nb"] = label_learnability_probe(tickets)
            out["label_learnability_cv"] = label_learnability_cv(tickets)
            out["dev_slice_nltk_only"] = dev_slice_check(lexicon, sia)
        except Exception as exc:  # noqa: BLE001 - diagnostics must not break the build
            out["dev_slice_error"] = repr(exc)
    if nlp is not None and ENTITY_CASES.exists():
        ents, results, cases = evaluate_entities(nlp)
        out["entities_test_set"] = ents
        out["expected_urgency_test_set"] = evaluate_expected_urgency(cases, results, lexicon, sia)
    try:
        out["entity_spotcheck"] = score_spotcheck(tickets)
    except Exception as exc:  # noqa: BLE001
        out["entity_spotcheck"] = {"error": repr(exc)}
    out["caveats"] = list(CAVEATS)
    return out
