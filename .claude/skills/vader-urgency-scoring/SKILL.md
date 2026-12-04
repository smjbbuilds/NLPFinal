---
name: vader-urgency-scoring
description: Score client messages for frustration (NLTK VADER) and urgency (weighted urgency-keyword lexicon plus caps and exclamation signals) and combine them into the 0-100 priority score and critical/high/medium/low band, identically at build time and in Pyodide. Use when writing, porting, tuning or testing the scoring.
---

# Frustration, urgency and priority scoring

Reference: `knowledge/nltk-expert/vader.md`. Research: `docs/01-nltk-research.md`. VADER README: https://github.com/cjhutto/vaderSentiment

## Facts to respect
- `SentimentIntensityAnalyzer().polarity_scores(text)` returns `neg`, `neu`, `pos` and `compound`. Compound is in −1..1, and ≤ −0.05 counts as negative.
- **Run VADER on raw text.** Its caps, `!`, booster, negation and "but" rules need the original casing and punctuation.
- VADER is not an urgency detector:
  - "down", "outage", "asap" and "deadline" are not in its lexicon;
  - "urgent" scores **positive**.
  - That is why urgency comes from our own lexicon.

## The score
- **Single source of truth:** all weights, lexicon terms and band thresholds live in `site/data/lexicon.json`. The shared module `triage/scoring.py` is imported by the build step and loaded unchanged into Pyodide.
- **Frustration (0..1):** mainly VADER `neg` / negative compound, plus a small, gated boost for ALL-CAPS words and `!` runs.
- **Urgency (0..1):**
  - add up the lexicon weights for matched unigrams and bigrams ("asap", "as soon as possible", "outage", "not working", "deadline", "immediately", "critical", "escalate", "refund", "cancel", "data loss");
  - cap the sum;
  - add the caps and `!` signals.
- **Priority score (0..100)** is "NLTK + spaCy": it combines urgency and frustration with small spaCy boosts (a money amount, an order/ticket ID or a date mentioned).
- **Bands:** critical / high / medium / low, with thresholds from `lexicon.json`.
- Every point added produces a human-readable entry in `reasons`.

## Rules
- Build and browser scores must agree to 3 decimals on the same text (parity test).
- Tune weights on a **dev slice** (seed 43), never on the evaluation sample.
