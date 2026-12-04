# PROJECT-SPECIFIC: the `priority` label is weak ground truth

> This note is about **our** data (`data/sample_tickets.csv`), not a general reference. Numbers below were computed on
> 2026-12-04 directly from the CSV with the Python standard library (script at the end), and cross-checked against
> `docs/03-dataset-research.md` and `data/README.md`.

Source:
- /home/user/NLPFinal/data/README.md and /home/user/NLPFinal/docs/03-dataset-research.md (project docs; dataset
  `Tobi-Bueck/customer-support-tickets`, https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets, CC BY-NC 4.0)
- https://scikit-learn.org/stable/modules/model_evaluation.html (kappa is meant for annotator agreement) - for the reporting advice
- https://web.stanford.edu/~jurafsky/slp3/4.pdf section 4.9 (accuracy misleads on unbalanced classes)

## Facts about the label
- 300 English synthetic emails; `priority` in {low, medium, high}: **high 125, medium 129, low 46**. No `critical`.
- The label was assigned by the dataset author's **synthetic generator**, per ticket; the card describes it as
  "Urgency and importance of the issue". It is not an independent human judgement of the text.
- Evidence of noise (verified on the CSV):
  - 8 subjects contain "urgent": **4 high, 4 medium** - e.g. TCK-0003 "Urgent: Cannot Submit Performance Marketing
    Analytics Report..." = medium; TCK-0137 "Urgent: Notification for Unauthorised Access Incidents on Medical Data Server" = medium;
    TCK-0210 "Request for Urgent Assistance with Unauthorized Access Incident" = medium.
  - 21 tickets mention urgent/ASAP/immediately/critical anywhere: 12 high, 9 medium, 0 low.
  - TCK-0001, a polite request for brochures and pricing, is labelled **high**.
  - `type` vs priority: Request tickets are 36 high / 35 medium / 11 low - requests are not reliably low.
- Text is polite and formulaic, so frustration signals are weak; urgency words are rare.

## Consequences for evaluation
1. **Do not expect high accuracy.** A good urgency score can still disagree with many labels. Frame results as
   "does the score *rank* tickets in the labelled direction?", not "does it reproduce the label".
2. **Lead with distributions by label**: box + strip plot of score per priority (low -> medium -> high), with n per group,
   plus mean/median table. Monotone increase is the main success signal.
3. **Ranking metrics**: Spearman rho (score vs 0/1/2) and ROC AUC high vs low (drop medium). Targets from the project plan:
   rho roughly >= 0.3, AUC > 0.7 good, 0.5 = chance. Report with permutation p / CI.
4. **Confusion matrix only as secondary**, with bands fixed on the dev split; expect many medium<->high confusions
   (the two biggest classes, and the noisiest boundary).
5. **Kappa**: the sklearn User Guide says kappa is for comparing annotators, not classifier vs ground truth. Use it for our
   own two-annotator frustration/priority re-labels; for score bands vs label, report it only as a labelled secondary number.
6. **Error analysis must attribute disagreements** to our error vs label noise (error-analysis.md), with examples like TCK-0003.
7. Optional, stronger: re-label a random 50 tickets for urgency ourselves (2 annotators, kappa), and evaluate the score
   against that cleaner subset too. State clearly which ground truth each number uses.

## Wording to use in the report
"The dataset's priority labels are generator-assigned and noisy (e.g. 4 of 8 tickets with 'Urgent' in the subject are
labelled medium). We therefore evaluate whether the urgency score ranks tickets consistently with the labels (Spearman,
ROC AUC high vs low) and show score distributions per label, rather than classification accuracy."

## Script used for the numbers
```python
import csv, re, collections
rows = list(csv.DictReader(open("data/sample_tickets.csv", encoding="utf-8")))
print(collections.Counter(r["priority"] for r in rows))            # high 125, medium 129, low 46
kw = re.compile(r"\b(urgent|asap|immediately|critical)\b", re.I)
print(collections.Counter(r["priority"] for r in rows if kw.search(r["subject"] + " " + r["body"])))  # high 12, medium 9
print(collections.Counter(r["priority"] for r in rows if re.search(r"\burgent", r["subject"], re.I)))  # high 4, medium 4
```

## Gotchas
- Don't "fix" labels silently. If we re-label, keep the original column and add ours alongside.
- Don't drop noisy tickets from the test set after seeing scores - that is cherry-picking.
- The `low` class has only 46 tickets (31 in the seed-43 test split); its statistics are the least stable.
- Same caveat applies to `type`/`queue` used as topic ground truth (docs/03-dataset-research.md lists noisy examples).
