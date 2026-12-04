# VADER validity: what it was validated on, and what that means for support emails

Source (read 2026-12-04):
- https://github.com/cjhutto/vaderSentiment (README.rst read as raw text from
  https://raw.githubusercontent.com/cjhutto/vaderSentiment/master/README.rst)
- https://www.nltk.org/howto/sentiment.html (via Firecrawl; WebFetch to nltk.org was blocked by this session's network policy)
- https://ojs.aaai.org/index.php/ICWSM/article/view/14550 (paper landing page: abstract, DOI, pages)

## Citation (ICWSM 2014)
Hutto, C., & Gilbert, E. (2014). VADER: A Parsimonious Rule-Based Model for Sentiment Analysis of Social Media Text.
*Proceedings of the International AAAI Conference on Web and Social Media*, 8(1), 216-225.
https://doi.org/10.1609/icwsm.v8i1.14550 (Eighth International Conference on Weblogs and Social Media, ICWSM-14, Ann Arbor, MI, June 2014.)

## What VADER is and what it was validated on
- "a lexicon and rule-based sentiment analysis tool that is *specifically attuned to sentiments expressed in social media*" (README).
- **Lexicon**: 10 pre-screened human raters scored 9,000+ candidate tokens from -4 to +4; kept features with non-zero mean
  and SD < 2.5 -> "just over 7,500 lexical features". Includes emoticons, acronyms (LOL, WTF) and slang (README).
- **Rules** (five heuristics in the paper; README lists): punctuation emphasis ("Good!!!"), ALL-CAPS emphasis, degree
  modifiers (boosters "very", dampeners "kind of"), negation incl. contractions ("wasn't very good"), contrastive "but".
- **Ground-truth evaluation sets shipped with the repo** (each rated by >= 20 raters):
  tweets (4,000 public-timeline tweets + 200 contrived tweet-like texts); 5,190 NYT editorial snippets; 10,605 movie-review
  snippets (Pang & Lee 2004); 3,708 Amazon review snippets (Hu & Liu 2004).
- **Headline result** (paper abstract): on tweets VADER "outperforms individual human raters (F1 Classification Accuracy
  = 0.96 and 0.84, respectively), and generalizes more favorably across contexts than any of our benchmarks".
- **No customer-support or email corpus** was among the validation sets. Our domain (synthetic, polite support emails) is
  out of distribution: treat VADER scores as a proxy for frustration, to be checked, not as a validated measure.

## Output semantics (README "About the Scoring")
- `compound`: sum of valences adjusted by the rules, normalised to [-1, +1]; "the most useful metric if you want a single
  unidimensional measure". Conventional thresholds: positive >= 0.05; neutral strictly between -0.05 and 0.05; negative <= -0.05.
- `pos`, `neu`, `neg`: proportions of the text in each class (sum ~ 1). **They do not include the rule-based adjustments**
  (negation, boosters, caps, punctuation, "but"), so `neg` can disagree with `compound`.
- For longer texts the README suggests decomposing into sentences and analysing each.

## Known limits, with evidence from the NLTK howto outputs
| Input (NLTK howto) | compound | Implication for support emails |
|---|---|---|
| "but then it breaks" | 0.0 | Product-failure complaints without sentiment words score **neutral** |
| "usually around the time the 90 day warranty expires" | 0.0 | Factual grievances are invisible |
| "the twin towers collapsed today" | -0.2732 | Severity of events is barely captured |
| "I like to hate Michael Bay films, but I couldn't fault this one" | 0.3153 | Irony/contrast handled only partially |
| "VADER sentiment analysis is the shit." | 0.6124 | Slang idioms handled because they are in the lexicon |
Also: polite boilerplate ("I hope this message finds you well", "I would appreciate...") adds **positive** valence, which
pulls frustrated-but-polite emails toward neutral/positive. Urgency ("ASAP", "outage") is not sentiment at all.

```python
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer   # import path used in the NLTK howto
from nltk import tokenize
# nltk.download("vader_lexicon"); nltk.download("punkt_tab")  # data ids: standard NLTK ids, not shown on the howto page
sid = SentimentIntensityAnalyzer()
def frustration(text):
    sents = tokenize.sent_tokenize(text) or [text]
    comps = [sid.polarity_scores(s)["compound"] for s in sents]
    return max(0.0, -min(comps))      # worst sentence; email-level averaging dilutes one angry line
```
Tested 2026-12-04 with NLTK 3.10.4: `polarity_scores("but then it breaks")` -> compound 0.0 (matches the howto);
`frustration("I hope this message finds you well. This is the third outage this week and I am furious. Please help.")` -> 0.5719;
`frustration("")` -> 0.0.

## How to validate it on our data (minimum)
1. Hand-label ~50 tickets for frustration (2 annotators, Cohen's kappa for agreement; see metrics.md).
2. Report Spearman between VADER-based frustration and the human score, and a precision spot-check of the top-20 "most frustrated".
3. Report the share of tickets with compound in (-0.05, 0.05) - a large neutral mass is expected with formulaic synthetic text.

## Gotchas
- Never describe VADER as "validated for customer emails"; it was validated on social media plus editorial, movie and product-review snippets.
- `priority` is **urgency**, not sentiment. Low correlation of VADER with `priority` is not a VADER failure.
- The NLTK port and the `vaderSentiment` PyPI package are separate code bases (README credits the NLTK refactor); outputs for edge cases (e.g. emoji) may differ. Use the same implementation at build time and in Pyodide, and pin the NLTK version.
- Compound saturates near +/-1 for long texts with many sentiment words; sentence-level scoring avoids this.
- Observed 2026-12-04: NLTK 3.10.4 `nltk.download()` refused to fetch through this container's HTTPS proxy ("Security
  Violation ... refusing a proxied fetch", opt-in via `NLTK_ALLOW_PROXIED_URLOPEN=1`). Vendor `vader_lexicon` into the
  repo/build instead of downloading at build time.
- Thresholds +/-0.05 are a literature convention from the README, not tuned for this domain.
