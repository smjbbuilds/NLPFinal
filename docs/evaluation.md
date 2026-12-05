# NLP evaluation: Client Inbox Triage

> **Read this first.** The 300 tickets are **synthetic** emails (`Tobi-Bueck/customer-support-tickets`, CC BY-NC 4.0). Their `priority` label was assigned by the dataset author's **generator**; it is not a person's judgement of the text. Every number against that label is **weak evidence**. We report the numbers anyway, next to baselines and confidence intervals, and we say what we think they mean.

All numbers below come from `site/data/summary.json["evaluation"]`, built on 2026-12-05 (`generated_at` 2026-12-05T00:06:51Z; Python 3.12, NLTK 3.9.4, spaCy 3.8.18, `en_core_web_sm` 3.8.0). The command that reproduces them:

```bash
.venv/bin/python scripts/build.py      # writes summary.json, including the evaluation block
.venv/bin/python scripts/evaluate.py   # prints this report from site/data/tickets.json (--rebuild runs the analysis in-process)
.venv/bin/python -m pytest tests/test_evaluation.py
```

If the pipeline changes, the numbers in this file go stale. Re-run the commands above and update the tables.

## 1. Method

| What | Data | Ground truth | Metrics |
|---|---|---|---|
| Priority score vs. label | `data/sample_tickets.csv`, 300 rows (seed 42): high 125, medium 129, low 46 | dataset `priority` (weak) | Spearman ρ (score vs. low=0/medium=1/high=2) with a 2,000-permutation p-value; ROC AUC high vs. low (n=171) with a 1,000-resample bootstrap 95% CI; AUC high vs. rest; mean/median score per label; label × band table; quadratic-weighted κ (secondary) |
| Baselines | same | same | random (AUC 0.5); rule "subject contains *urgent*"; rule "subject or body contains *urgent*"; majority class |
| Is the label learnable from the text at all? | sample + `data/dev_tickets.csv` | same | Naive Bayes on words: (a) trained on the 100 dev rows only, scored on the sample; (b) 5-fold cross-validated on all 400 rows. This is a diagnostic only. Nothing in the app was tuned on it. |
| Entities | `data/entity_test_cases.jsonl`: 28 hand-written emails, 131 gold spans | curator's spans (conventions in `data/README.md`) | P/R/F1 per label, exact and lenient (same label plus any character overlap); a model-only run (EntityRuler disabled) |
| Urgency on clean text | the same 28 cases | curator's `expected_urgency` (high 10, medium 9, low 9) | Spearman, AUC, 3-class band accuracy (critical counts as high) with a Wilson CI, quadratic κ |
| Entity spot-check | 40 entities from the 300-ticket build, seed 7 | my own strict labels, saved in `data/entity_spotcheck.jsonl` | precision with a 95% Wilson interval, strict (fully correct) and lenient (correct + boundary error) |

The metrics are implemented in pure Python in `triage/evaluation.py`: Spearman is Pearson on average ranks; AUC is Mann–Whitney U₁/(n₁n₀) with ties counted as ½; then weighted κ and the Wilson interval. `tests/test_evaluation.py` checks them against the SciPy and scikit-learn reference values recorded in `knowledge/nlp-evaluator/metrics.md` and `ner-evaluation.md` (11 tests pass).

**Tuning hygiene.** The urgency lexicon and weights were tuned on `dev_tickets.csv` only (seed 43, 100 rows, no `source_row` in common with the sample). The evaluation sample was not used for tuning. One exception: `data/products.json` (the ruler's product list) includes product names seen in the sample (see section 4).

## 2. Priority score vs. the dataset label (weak labels, synthetic data)

| Metric (n = 300) | Value | Baseline |
|---|---|---|
| Spearman ρ, `priority_score` vs. label | **0.121** (permutation p = 0.034) | 0 (random) |
| AUC high vs. low (125 vs. 46) | **0.581** (95% bootstrap CI 0.491–0.668) | 0.5 |
| AUC high vs. rest | 0.572 | 0.5 |
| 3-class band accuracy (critical counts as high) | 0.273 | **0.430** (always "medium") |
| Quadratic-weighted κ, bands vs. labels | 0.076 | 0 |

Mean (median) score by label: low **18.9** (17.5), medium **19.5** (12.0), high **25.0** (29.0), on a 0–100 scale.

Label × band (rows = dataset label):

| label \ band | low | medium | high | critical |
|---|---|---|---|---|
| low (46) | 23 | 12 | 11 | 0 |
| medium (129) | 73 | 19 | 33 | 4 |
| high (125) | 51 | 34 | 36 | 4 |

Baselines and components (Spearman / AUC high-vs-low / AUC high-vs-rest):

| Scorer | ρ | AUC h/l | AUC h/rest |
|---|---|---|---|
| random | 0 | 0.5 | 0.5 |
| rule: subject contains "urgent" (8 flagged: 4 high, 4 medium) | 0.050 | 0.516 | 0.505 |
| rule: subject or body contains "urgent" (26 flagged: 12 high, 11 medium, 3 low) | 0.035 | 0.515 | 0.508 |
| **our priority_score (NLTK + spaCy)** | **0.121** | **0.581** | **0.572** |
| NLTK-only priority (no entity boosts, as in the browser) | 0.121 | 0.580 | 0.573 |
| urgency only (NLTK lexicon + signals) | 0.128 | 0.576 | 0.581 |
| frustration only (VADER-based) | 0.011 | 0.533 | 0.489 |
| VADER negativity (−compound) | −0.007 | 0.523 | 0.477 |
| number of spaCy entities | 0.067 | 0.540 | 0.529 |
| Naive Bayes trained on dev, scored on sample (probe) | −0.082 | 0.454 | 0.445 |
| Naive Bayes, 5-fold CV on 400 rows (probe) | −0.084 | 0.454 | 0.445 |
| *dev slice, NLTK-only score (the tuning rows, n=100)* | 0.027 | 0.498 | 0.520 |

### Interpretation

- **The score beats both "urgent" rules but is only slightly better than chance.** ρ = 0.12 is just significant (p = 0.034), and the AUC confidence interval includes 0.5. The project's own targets (ρ ≥ 0.3, AUC > 0.7) are **not met** on this label.
- **I tested the NLTK expert's diagnosis (labels barely depend on the text) on my own, and it holds.** Three separate pieces of evidence:
  1. A supervised bag-of-words Naive Bayes, which is allowed to learn any word–label link, is **at or below chance**: AUC 0.454 whether it is trained on dev or cross-validated over 400 rows. If the words carried the label, a supervised model would find at least some of it. Our hand-built lexicon does about as well as anything word-based can here.
  2. **By type:** Request tickets get a mean score of 0.8 (they really are polite information requests) but are **43.9% high**, about the same as Incidents (46.4% high, mean score 35.8). Mean label (0–2): Incident 1.31, Request 1.31, Problem 1.16, Change 1.15. The label does not follow the type, so a text-based urgency score cannot follow the label.
  3. "Urgent" in the subject is split evenly, 4 high and 4 medium (`TCK-0003` "Urgent: Cannot Submit…" is medium).
  - The only metadata with visible signal is `queue`: Technical Support has a mean label of 1.53 (n = 98) and Customer Service 0.89 (n = 46). Queue is not text the app sees, and we did not use it.
- **Frustration (VADER) adds nothing on this data** (ρ 0.011). The text is formulaic and polite: 62% of tickets have VADER compound > 0.5, only 4.3% are neutral, and the mean compound is *highest* for `low` (0.59). This matches `vader-validity.md`: VADER was validated on tweets, editorials and review snippets, not support email, and the label measures urgency, not sentiment.
- **Ties:** 115 of 300 tickets score exactly 0 (56 medium, 41 high, 18 low). Most are polite requests with no lexicon hit. That is why the median for `medium` (12) is below the median for `low` (17.5).

## 3. Urgency on the curator's `expected_urgency` (28 hand-written cases; n is small)

| Scorer | Spearman | AUC h/l | 3-class acc. | q-κ | mean score low / med / high |
|---|---|---|---|---|---|
| NLTK + spaCy (build) | **0.838** | 0.994 | **0.679** (19/28; Wilson 0.493–0.821) | 0.770 | 12.2 / 23.4 / 58.3 |
| NLTK only (browser) | 0.760 | 0.967 | 0.643 | 0.739 | 7.3 / 12.4 / 49.3 |

Expected × band (NLTK + spaCy): low → 7 low, 2 medium; medium → 4 low, 4 medium, 1 high; high → 0 low, 2 medium, 8 high. The score ranks clearly written messages well. The mistakes are in `medium`, and there is never a two-level miss.

This is a much friendlier test than section 2, so be careful with it:
- 28 cases from one author.
- The texts were written to contain clear cues ("ASAP", "TODAY", "!!!", deadlines), which is exactly what a lexicon catches.
- The author knew the project's plan.

It shows the scorer does what it was designed to do on clear text. It does not show that it generalises to real inboxes.

Misses, quoted:
- **E06** (expected medium, score 7, low). Sarcasm: *"Wow, great job. Our SyncPro dashboard has been 'loading' for a whole week now. Truly a world-class experience."* VADER reads it as positive.
- **E24** (expected high, score 36, medium). *"Deadline alert: … presentation … is Friday at 10am and the SyncPro shared folder won't open. I need access restored by Thursday noon."* The only lexicon hit is "deadline". "won't open" is missing (the lexicon has only "won't load"), and so is "restored by <date>".
- **E18** (expected high, 37, medium). *"waiting two weeks for a reply … threatening to leave and take $60,000 in annual retainers"*. The only hit is "today". Churn and money risk are not in the lexicon.
- **E25** (expected low, 32, medium). *"Thank you for resolving #33021 so quickly! Julia Santos and the whole Oakmont **Legal** Services team…"*. The lexicon term "legal" fires on a **company name**. The ticket-ID boost adds more.
- **E28** (expected low, 36, medium). *"Hi, no problem at all with the delay…"*. **VADER reads "no problem … delay" as negative** (compound −0.51, frustration 0.41). "still" plus the ticket-ID and date boosts push it further up.
- Entity boosts help overall (ρ 0.76 → 0.84) but add points to these polite messages.

## 4. Entities on the hand-written test set

> **Leakage warning: this test set is NOT fully held out.** The spaCy expert first reported on these 28 cases and then made two ruler/span fixes in response (TICKET_ID went to 13/13), and later changed the ruler further. The TICKET_ID, ORDER_ID and MONEY conventions in `data/README.md` (`$` inside MONEY, the whole phrase `ticket 55120`, durations inside DATE) were therefore matched to these exact cases. The five made-up product names are also in `data/products.json`. **The ruler labels' perfect scores (PRODUCT, MONEY, TICKET_ID, ORDER_ID) are optimistic and must not be quoted as expected accuracy.** PERSON, ORG and DATE come mostly from the statistical model and are closer to an honest number. Even so, the filters in `_clean_entities` were written by someone who had seen these cases.

`clean_email` leaves all 28 test texts unchanged, so the gold offsets line up with the pipeline input.

| Label | gold | pred | exact P / R / F1 | overlap P / R / F1 | model only (ruler off) exact / overlap F1 |
|---|---|---|---|---|---|
| PERSON | 28 | 31 | 0.871 / 0.964 / 0.915 | 0.903 / 1.000 / 0.949 | 0.915 / 0.949 |
| ORG | 24 | 18 | 0.944 / 0.708 / 0.810 | 0.944 / 0.708 / 0.810 | 0.791 / 0.791 |
| PRODUCT | 17 | 17 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 0.875 / 0.938 |
| DATE | 25 | 35 | 0.629 / 0.880 / 0.733 | 0.714 / 1.000 / 0.833 | 0.656 / 0.754 |
| MONEY | 15 | 15 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 0.061 / 0.909 |
| TICKET_ID | 13 | 13 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 0 / 0 |
| ORDER_ID | 9 | 9 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 0 / 0 |
| **micro** | 131 | 138 | **0.870 / 0.916 / 0.892** | 0.899 / 0.947 / 0.922 | 0.632 / 0.784 |

(For reference, `en_core_web_sm` 3.8.0 reports ENTS P/R/F 0.84/0.84/0.84 on its own OntoNotes evaluation, not on our domain. Source: spacy.io/models/en, via `ner-evaluation.md`.)

What the errors show (exact match):
- **ORG recall 0.71.** The model misses invented company names, or calls them PERSON: *Northwind Traders*, *Globex Consulting* (inside ALL-CAPS text), *Bluebird Design Studio*, *Wingtip Creative*, *Riverbend Cafe*, *Tailspin Toys* → PERSON, *Greenfield Realty* → PERSON.
- **DATE precision 0.63.** The model splits or adds dates that the conventions don't count: *"Friday at 10am"* → `Friday` + `10am`; *"Thursday noon"* → `Thursday` + `noon`; extra spans *"this morning"*, *"this month"*, *"this week"*, *"annual"*.
- **PERSON boundary:** *"Mr. Douglas Reyes"* (gold includes the title) vs. predicted *"Douglas Reyes"*. False positive *"SERIOUSLY"* (ALL-CAPS shouting).
- **What the rules add:** micro exact F1 goes from 0.632 (model only) to 0.892. Most of that gain is MONEY (the model drops "$": exact F1 0.06 → 1.0) and the ID labels, which the model never produces.

## 5. Entity spot-check on the real 300-ticket build (precision only)

The real sample has almost no names, amounts or IDs (it is synthetic, and the source masks `<name>`, `<acc_num>` and similar). The current build finds **185 entities**:
- **174 (94%)** are PRODUCT spans that exactly match an entry in `data/products.json`. That list was partly built from names seen in this sample, so this is a list look-up, not model generalisation.
- The other **11** are model or rule output: 7 DATE/TIME, 1 LAW, 1 ORG, 1 TICKET_ID, and 2 products not in the list.

A plain random 40 would be about 95% list look-ups. So I **stratified** the sample (seed 7): all 11 "other" entities plus 29 random list matches. I labelled each one in context, strictly, as a single annotator:
- **correct**: span and label right; a version number outside the span is acceptable;
- **boundary**: right thing, wrong span;
- **label**: wrong type;
- **not_entity**.

| Stratum | pool | n | correct | strict precision (95% Wilson) |
|---|---|---|---|---|
| other (model, rules, non-list) | 11 | 11 | 7 | 0.636 (0.354–0.848) |
| product-list matches | 174 | 29 | 23 | 0.793 (0.616–0.902) |
| **all 40 (unweighted)** | 185 | 40 | 30 | **0.750 (0.598–0.858)**; lenient 0.875 (0.739–0.945) |
| pool-weighted strict estimate | | | | 0.784 |

Verdicts: 30 correct, 5 boundary, 4 label, 1 not an entity. Examples:
- `TCK-0068` DATE **"Today"** in *"…Digital Products in Today's Market"*. This is not a deadline, but it still gets the +4 date boost.
- `TCK-0022` PRODUCT **"TP-Link"** (×2) and `TCK-0088` **"Aruba"** in *"Aruba switch"*: brands, not products.
- `TCK-0280` ORG **"Canvas"** in *"tools … unavailable, which includes Canvas and DaVinci Resolve"*: a product.
- Boundary errors where the list entry is shorter than the product name: **"McAfee"** (Total Protection), **"Microsoft Office"** (365), **"Dell UltraSharp"** (U2720Q), and **"XB273K Monitor"** split from "Acer Predator".

**Recall on the sample is not measured.** There are no gold spans for the 300 tickets. An earlier version of the pipeline, seen during this evaluation, tagged title-case subject lines as ORG/PERSON (*"Management of Scalability Features"* → ORG, *"Implementing Redis"* → PERSON). The current filters remove those, and with them almost every model ORG/PERSON in the sample.

## 6. Error analysis against the weak label

**Worst false negatives** (label high, lowest score; all score 0, band low):
- `TCK-0001` *"Inquiry for Detailed Information on Agency Offerings"*: *"I am writing to request detailed information about the services provided by your agency…"*
- `TCK-0010` *"Combining Marketing Processes"*; `TCK-0011` *"Management of Scalability Features in Projects"*; `TCK-0015` *"Required: Digital Strategy for Boosting Brand Awareness"*; `TCK-0022` *"Inquiry Regarding Security Measures for Medical Data on Smartsheet…"*; `TCK-0025` *"Seeking Guidance for Node.js Integration"*.

Attribution: **label noise**. All of these are calm information requests. A human triager would also rank them low. We would not "fix" these by changing the scorer.

**Worst false positives** (label low, highest score):

| id | score / band | subject / cue | Attribution |
|---|---|---|---|
| `TCK-0212` | 52 high | *"Could use your help in resolving this urgently"*, "software error" | ambiguous; the user does say "urgently" |
| `TCK-0034` | 48 high | *"Immediate Update Needed for Security Protocols"*; "urgently", "crucial", "all users" | label noise (the text is explicitly urgent) |
| `TCK-0278` | 48 high | *"A potential data breach has been detected … may have compromised sensitive patient information"* | label noise (a patient-data breach is not low priority) |
| `TCK-0013` | 46 high | *"Data Breach Incident"* | label noise |
| `TCK-0008` | 45 high | *"Notification of a **Minor** Security Breach Alert"* | **our error**: the lexicon ignores de-escalating modifiers ("minor", "potential") |
| `TCK-0292` | 45 high | many weak hits ("affected", "errors", "impacting", "persists", "still") | **our error**: many low-weight hits add up |

Of the top-6 false positives, I attribute 3 to label noise, 2 to our error and 1 as ambiguous. This is one annotator's call, not measured agreement.

## 7. Caveats (also in `summary.json["evaluation"]["caveats"]`)

- The labels are generator-assigned and weak, and the data is synthetic and formulaic. Section 2 measures agreement with the generator, not usefulness to a real team.
- Tuning used the dev slice only. Lexicon tuning on dev also reached only ρ 0.027 / AUC 0.498 there, so there was little signal to tune towards in the first place.
- The entity test set is **not held out** for ruler conventions (section 4). The product list overlaps the sample (section 5).
- `expected_urgency` and the spot-check labels come from one annotator each, with n = 28 and n = 40. The intervals are wide.
- Live Pyodide parity is not evaluated here. That is the QA tests' job (`tests/test_pyodide_worker.py`).

## 8. Recommendations for v2 (each one follows from an error above)

1. **Get a real ground truth before tuning anything more.** Two people re-label urgency on about 100 sample tickets, report Cohen's κ between them, and evaluate against that alongside the generator label. Section 2 shows the generator label cannot reward or punish a text-based scorer. For a client, use their own exported tickets with their real SLA/priority field.
2. **Handle de-escalation and negation in the urgency lexicon:** "minor", "potential", "no rush", "no problem with the delay", "when you have a moment", "thank you for resolving". These cause `TCK-0008`, E25 and E28. Also skip lexicon hits inside spaCy ORG/PRODUCT spans ("Oakmont **Legal** Services", E25), and override VADER on the idiom "no problem" (E28). Tune all of this on the dev slice.
3. **Saturate weak hits:** cap the contribution of low-weight terms ("still", "error", "affected") so five weak hits can't equal one "outage" (`TCK-0292`).
4. **Gate the entity boosts:** a ticket ID, order ID, money amount or date should raise the score only when an urgency cue is also present, or only for deadline-type dates ("by Thursday noon"), not "Today's Market". This fixes E25/E28 and `TCK-0068`.
5. **Add churn and money-risk cues** ("threatening to leave", "cancel the contract", "retainer"), access-failure variants ("won't open") and deadline constructions ("restored by <DATE>"), for E18 and E24.
6. **Sarcasm/frustration:** VADER reads E06 as positive. Add a small "sarcasm" pattern list (scare quotes around a status word, "great job" + duration) or accept the limit and document it. On the sample, frustration has ρ ≈ 0. Consider giving it less weight than 0.3 unless real data shows signal.
7. **Entities:**
   - Add company-suffix patterns to the ruler ("Traders", "Consulting", "Studio", "Realty", "Cafe", "Creative"), because ORG recall is 0.71.
   - Merge DATE+TIME ("Friday at 10am") into one span.
   - Extend product-list matches to a trailing model/version token ("Dell UltraSharp U2720Q", "Office 365").
   - Add a brand-vs-product rule ("TP-Link switches", "Aruba switch").
   - Then build a **fresh, never-seen entity test set** (a second author) to replace the leaked one.
8. **Measure entity recall on the sample:** annotate every entity in 25 random tickets and report exact and overlap P/R/F.
9. **Optionally use `queue` as a prior**, since it is the only field that tracks the label here. Only do this if the client's real data shows the same pattern; otherwise it is fitting the generator.

## Sources

- `knowledge/nlp-evaluator/metrics.md`: SciPy `spearmanr` (permutation advice for n < 500), scikit-learn `roc_auc_score`, `cohen_kappa_score` (pass `labels=` in ordinal order); pure-Python equivalents and their reference values. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html, https://scikit-learn.org/stable/modules/model_evaluation.html
- `knowledge/nlp-evaluator/ner-evaluation.md`: entity-level P/R/F (SLP3 ch. 18), exact vs. partial matching, en_core_web_sm 0.84/0.84/0.84, Wilson interval. https://spacy.io/api/scorer, https://spacy.io/models/en, https://web.stanford.edu/~jurafsky/slp3/18.pdf, https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval
- `knowledge/nlp-evaluator/error-analysis.md`: dev/test discipline, worst-error listing, attribution to label noise vs. our error. https://web.stanford.edu/~jurafsky/slp3/4.pdf, https://developers.google.com/machine-learning/crash-course/overfitting/dividing-datasets
- `knowledge/nlp-evaluator/weak-labels-note.md`: label provenance and noise evidence (8 "urgent" subjects split 4/4).
- `knowledge/nlp-evaluator/vader-validity.md`: what VADER was validated on (Hutto & Gilbert 2014, https://github.com/cjhutto/vaderSentiment).
- `data/README.md`: sample/dev provenance and entity annotation conventions.
