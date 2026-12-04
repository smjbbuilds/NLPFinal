---
name: nlp-evaluation
description: Evaluate Client Inbox Triage NLP quality honestly - Spearman and ROC AUC of urgency/priority score vs. the dataset's weak priority labels, band confusion matrix, entity precision/recall on the hand-written test set, build-vs-browser parity, and error analysis with examples. Use when measuring or reporting quality.
---

# NLP evaluation

Reference: `knowledge/nlp-evaluator/` and `knowledge/qa-engineer/evaluation-metrics.md`.

## Metrics
1. **Urgency vs. label** on the 300-row sample:
   - Spearman ρ between `priority_score` and the ordinal label (low = 0, medium = 1, high = 2);
   - ROC AUC for high vs. low;
   - mean score per label;
   - a 3×4 table of label vs. band.
   - Pure-Python implementations are fine (Spearman = Pearson on average ranks; AUC = Mann–Whitney U / (n₁·n₂)).
2. **Entities** on `data/entity_test_cases.jsonl`: precision, recall and F1 per group, with exact span match plus a lenient overlap match. Report the ruler's labels separately from the model's.
3. **Spot-check** about 40 entities from the real sample: label each correct or wrong, and report precision with a Wilson 95% interval.
4. **Parity:** the Pyodide scores must equal the build scores to 3 decimals on 20 texts.

## Honesty rules
- The labels are noisy and the data is synthetic. Say so next to every number.
- Report the baseline: AUC 0.5, and Spearman against a "subject contains urgent" rule.
- Show the worst false negatives and false positives as examples. Never tune on the evaluation sample.
- Write the results to `docs/evaluation.md` and `summary.json.evaluation`.
