#!/usr/bin/env python3
"""Print an honest evaluation report for Client Inbox Triage.

Usage:
    .venv/bin/python scripts/evaluate.py              # report (uses site/data/tickets.json if real)
    .venv/bin/python scripts/evaluate.py --rebuild    # re-run NLTK + spaCy in-process (ignore tickets.json)
    .venv/bin/python scripts/evaluate.py --json       # dump the full evaluation dict as JSON
    .venv/bin/python scripts/evaluate.py --show-spotcheck   # print the 40 sampled entities in context

Metrics come from triage.evaluation.compute_evaluation (the same function the build calls).
The spot-check draws 40 entities from the real 300-ticket sample (seed 7). Their human labels
(by the nlp-evaluator, strict) live in data/entity_spotcheck.jsonl; entities that are no longer
produced, or new ones without a label, are reported instead of being silently dropped.
The dataset is synthetic and its priority labels are weak: read every number with that in mind.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import triage  # noqa: E402,F401  (adds repo nltk_data to nltk.data.path)
from triage.evaluation import (  # noqa: E402
    ORD, SPOT_SEED, SPOTCHECK, compute_evaluation, context, key, load_spot_labels, score_spotcheck,
    spotcheck_sample,
)
from triage.text import clean_email  # noqa: E402

TICKETS_JSON = ROOT / "site" / "data" / "tickets.json"


# --------------------------------------------------------------------------- tickets
def _load_build_module():
    spec = importlib.util.spec_from_file_location("triage_build", ROOT / "scripts" / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def get_tickets(rebuild=False):
    """Return (tickets, nlp, source). Uses the built JSON unless it is missing/mock or rebuild=True."""
    from triage.spacy_analysis import load_nlp

    if not rebuild and TICKETS_JSON.exists():
        doc = json.loads(TICKETS_JSON.read_text(encoding="utf-8"))
        if not doc.get("mock") and len(doc.get("tickets", [])) >= 100:
            return doc["tickets"], load_nlp(), "site/data/tickets.json (generated_at %s)" % doc.get("generated_at")
    build = _load_build_module()
    tickets, nlp, _ = build.analyze(build.read_rows())
    return tickets, nlp, "in-process build (scripts/build.py analyze())"


# --------------------------------------------------------------------------- spot-check
# --------------------------------------------------------------------------- error analysis
def worst_errors(tickets, k=8):
    ts = [t for t in tickets if t.get("label_priority") in ORD]
    fn = sorted((t for t in ts if t["label_priority"] == "high"), key=lambda t: (t["both"]["priority_score"], t["id"]))[:k]
    fp = sorted((t for t in ts if t["label_priority"] == "low"), key=lambda t: (-t["both"]["priority_score"], t["id"]))[:k]
    return fn, fp


def _first_sentence(t, n=110):
    body = " ".join((t.get("body") or "").split())
    return (body[:n] + "...") if len(body) > n else body


# --------------------------------------------------------------------------- report
def f(x):
    return "n/a" if x is None else ("%.3f" % x if isinstance(x, float) else str(x))


def print_report(ev, tickets, source, spot):
    p = ev["priority_vs_label"]
    print("=" * 78)
    print("Client Inbox Triage - NLP evaluation   (source: %s)" % source)
    print("Data: 300 synthetic emails (CC BY-NC 4.0); priority labels are WEAK, generator-assigned.")
    print("=" * 78)
    print("\n1. priority_score (NLTK + spaCy) vs dataset label  [weak labels, synthetic data]")
    print("   n=%d  labels %s" % (p["n"], p["label_counts"]))
    print("   Spearman rho        %s  (permutation p=%s)" % (f(p["spearman_score_vs_label"]), f(p["spearman_perm_p"])))
    print("   AUC high vs low     %s  (95%% bootstrap CI %s, n=%d)" % (f(p["auc_high_vs_low"]), p["auc_high_vs_low_ci95"], p["n_auc_high_vs_low"]))
    print("   AUC high vs rest    %s" % f(p["auc_high_vs_rest"]))
    print("   mean score by label %s   median %s" % (p["mean_score_by_label"], p["median_score_by_label"]))
    print("   3-class band accuracy %s (majority-class baseline %s); quadratic kappa %s"
          % (f(p["band_accuracy_3class"]), f(p["baselines"]["majority_class"]["accuracy"]), f(p["kappa_quadratic_band3_vs_label"])))
    print("   label x band:            low  medium  high  critical")
    for lab in ("low", "medium", "high"):
        r = p["band_by_label"][lab]
        print("     %-8s            %5d %7d %5d %9d" % (lab, r["low"], r["medium"], r["high"], r["critical"]))
    print("\n   Baselines / components            Spearman  AUC h/l  AUC h/rest")
    rows = [("random", p["baselines"]["random"]),
            ("rule: subject has 'urgent'", p["baselines"]["rule_subject_contains_urgent"]),
            ("rule: subject/body has 'urgent'", p["baselines"]["rule_subject_or_body_contains_urgent"])]
    rows += [(k, v) for k, v in p["components"].items() if v]
    rows += [("NB trained on dev (probe)", ev.get("label_learnability_nb") or {}),
             ("NB 5-fold CV (probe)", ev.get("label_learnability_cv") or {})]
    for name, v in rows:
        print("   %-34s %8s %8s %10s" % (name, f(v.get("spearman")), f(v.get("auc_high_vs_low")), f(v.get("auc_high_vs_rest"))))
    print("\n   By type (label mean 0..2 vs our mean score):")
    for typ, v in p["by_type"].items():
        print("     %-9s n=%3d  label mean %s  share high %s  mean score %s  mean urgency %s"
              % (typ, v["n"], f(v["mean_label_0_2"]), f(v["share_high"]), f(v["mean_score"]), f(v["mean_urgency"])))
    d = ev.get("dev_slice_nltk_only")
    if d:
        print("\n   Dev slice (tuning rows, NLTK-only): n=%d Spearman %s AUC h/l %s" % (d["n"], f(d["spearman"]), f(d["auc_high_vs_low"])))

    fn, fp = worst_errors(tickets)
    print("\n2. Worst errors vs the weak label")
    print("   label=high, lowest score (false negatives):")
    for t in fn:
        print("     %s score %3d %-8s %-8s | %s | %s" % (t["id"], t["both"]["priority_score"], t["both"]["band"], t["type"],
                                                  (t["subject"] or "(no subject)")[:60], _first_sentence(t, 80)))
    print("   label=low, highest score (false positives):")
    for t in fp:
        hits = ",".join(h["term"] for h in t["nltk"]["urgency_hits"][:4])
        print("     %s score %3d %-8s %-8s | %s | hits: %s" % (t["id"], t["both"]["priority_score"], t["both"]["band"], t["type"],
                                                       (t["subject"] or "(no subject)")[:60], hits))

    e = ev.get("entities_test_set")
    if e:
        print("\n3. Entities on data/entity_test_cases.jsonl (28 hand-written cases, %d gold spans)" % e["n_gold_spans"])
        print("   NOT fully held out: ruler rules were adjusted after seeing these cases.")
        print("   clean_email changed cases: %s" % (e["clean_email_changed_cases"] or "none (offsets align)"))
        print("   %-10s %5s %5s | exact P    R    F1  | overlap P  R    F1  | model-only F1 ex/ov" % ("label", "gold", "pred"))
        for lab, v in e["full_pipeline"].items():
            mo = (e.get("model_only_no_ruler") or {}).get(lab, {})
            print("   %-10s %5d %5d | %5s %5s %5s | %5s %5s %5s | %s / %s" % (
                lab, v["n_gold"], v["n_pred"], f(v["exact"]["p"]), f(v["exact"]["r"]), f(v["exact"]["f1"]),
                f(v["overlap"]["p"]), f(v["overlap"]["r"]), f(v["overlap"]["f1"]), f(mo.get("exact_f1")), f(mo.get("overlap_f1"))))
        print("   unscored predictions (labels without gold): %s" % e["unscored_predictions_by_label"])
        print("   exact-match misses (FN): %s" % "; ".join("%s %s '%s'" % (x["id"], x["label"], x["text"]) for x in e["errors"]["false_negatives"]))
        print("   exact-match extras (FP): %s" % "; ".join("%s %s '%s'" % (x["id"], x["label"], x["text"]) for x in e["errors"]["false_positives"]))
    u = ev.get("expected_urgency_test_set")
    if u:
        print("\n4. Band vs curator's expected_urgency on the same 28 cases (one annotator, small n)")
        for name in ("nltk_plus_spacy", "nltk_only"):
            v = u[name]
            print("   %-15s Spearman %s  AUC h/l %s  3-class acc %s %s  q-kappa %s  mean score by expected %s" % (
                name, f(v["spearman"]), f(v["auc_high_vs_low"]), f(v["band_accuracy_3class"]),
                v.get("band_accuracy_wilson95", ""), f(v["kappa_quadratic"]), v["mean_score_by_expected"]))
        print("   expected x band (nltk_plus_spacy): %s" % u["nltk_plus_spacy"]["expected_by_band3"])

    print("\n5. Entity spot-check on the real sample (%d of %d entities, seed %d; strict human labels)"
          % (spot["n_sampled"], spot["pool_size"], spot["seed"]))
    if spot["n_labelled"]:
        print("   precision strict  %.3f  (%d/%d; 95%% Wilson %s)" % (spot["precision_strict"], spot["verdicts"]["correct"], spot["n_labelled"], spot["wilson95_strict"]))
        print("   precision lenient %.3f  (correct + boundary; 95%% Wilson %s)" % (spot["precision_lenient"], spot["wilson95_lenient"]))
        print("   verdicts %s" % spot["verdicts"])
        print("   by group %s" % spot["by_group"])
        for name, v in spot["by_stratum"].items():
            print("   stratum %-13s pool=%3d n=%2d correct=%2d precision %s Wilson95 %s" % (name, v["pool"], v["n"], v["correct"], v["precision"], v["wilson95"]))
        print("   pool-weighted strict precision: %s" % spot["precision_strict_pool_weighted"])
        for r in spot["errors"]:
            print("     %-10s %s %-9s '%s' - %s" % (r["verdict"], r["ticket_id"], r["label"], r["text"], r.get("note", "")))
    if spot["unlabelled"]:
        print("   WARNING: %d sampled entities have no label in %s (pipeline changed?) - run --show-spotcheck"
              % (len(spot["unlabelled"]), SPOTCHECK.relative_to(ROOT)))
    print("\nCaveats:")
    for c in ev["caveats"]:
        print("  - " + c)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rebuild", action="store_true", help="ignore site/data/tickets.json and analyse in-process")
    ap.add_argument("--json", action="store_true", help="print the evaluation dict (plus spot-check) as JSON")
    ap.add_argument("--show-spotcheck", action="store_true", help="print the sampled entities in context and exit")
    args = ap.parse_args(argv)

    tickets, nlp, source = get_tickets(args.rebuild)
    if args.show_spotcheck:
        picked, pool_n = spotcheck_sample(tickets)
        labels = load_spot_labels()
        print("pool %s; sample %d (seed %d)" % (pool_n, len(picked), SPOT_SEED))
        for i, (t, e) in enumerate(picked, 1):
            lab = labels.get(key(t["id"], e))
            print("%2d %s %s %-9s %-10s %s\n     %s" % (i, t["id"], (e["start"], e["end"]), e["label"], e["group"],
                                                    lab["verdict"] if lab else "UNLABELLED", context(t, e)))
        return 0
    ev = compute_evaluation(tickets, nlp=nlp)
    spot = ev["entity_spotcheck"]
    if args.json:
        print(json.dumps(ev, indent=1, ensure_ascii=False))
    else:
        print_report(ev, tickets, source, spot)
    return 0


if __name__ == "__main__":
    sys.exit(main())
