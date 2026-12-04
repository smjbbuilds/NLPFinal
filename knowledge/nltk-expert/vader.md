# VADER sentiment in NLTK (nltk.sentiment.vader)

Source (fetched 2026-12-04):
- https://www.nltk.org/api/nltk.sentiment.vader.html
- https://www.nltk.org/howto/sentiment.html
- https://github.com/cjhutto/vaderSentiment (README, read as https://raw.githubusercontent.com/cjhutto/vaderSentiment/master/README.rst)
- https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/index.xml (vader_lexicon package entry)

Outputs marked "(tested)" come from NLTK 3.10.4 with `vader_lexicon` downloaded on 2026-12-04. The same numbers came out on NLTK 3.9.4.

## API
```python
from nltk.sentiment.vader import SentimentIntensityAnalyzer   # also: from nltk.sentiment import SentimentIntensityAnalyzer
sia = SentimentIntensityAnalyzer(lexicon_file='sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt')
sia.polarity_scores(text) -> {'neg': float, 'neu': float, 'pos': float, 'compound': float}
sia.lexicon            # dict token -> mean valence (7,502 entries, tested)
```
Other documented members are `make_lex_dict()`, `score_valence(sentiments, text)` and `sentiment_valence(...)`. `VaderConstants` holds `BOOSTER_DICT`, `NEGATE`, `B_INCR=0.293`, `B_DECR=-0.293`, `C_INCR=0.733`, `N_SCALAR=-0.74`, `SPECIAL_CASE_IDIOMS`, `normalize(score, alpha=15)` and `negated(input_words, include_nt=True)`.

## Output keys
- `compound`: the valence scores of lexicon words are summed, adjusted by the rules, and normalized to the range -1 to +1. The README calls it a "normalized, weighted composite score" and says it is the metric most researchers use.
  - `VaderConstants.normalize(score, alpha=15)` computes `score / sqrt(score*score + alpha)`. Tested: `normalize(4)` = 0.718 and `normalize(-20)` = -0.982.
- `pos`, `neu`, `neg`: the proportions of text in each category, which add up to about 1. The README says these come from the raw categorization of each word and do **not** reflect the rule-based adjustments (negation, boosters, caps, punctuation, "but").

## Thresholds (VADER README)
- positive: `compound >= 0.05`
- neutral: `-0.05 < compound < 0.05`
- negative: `compound <= -0.05`

## Heuristics (README and NLTK constants)
- **Punctuation emphasis.** "Good!!!" scores stronger than "Good". `PUNC_LIST` includes `'!!'`, `'!!!'`, `'?!?'` and similar.
- **ALL-CAPS emphasis.** A capitalized sentiment word gets a boost of `C_INCR = 0.733`, but only when *some, not all* words are in caps (`SentiText.allcap_differential`).
- **Degree modifiers.** Boosters such as "very", "extremely" and "totally" add +0.293. Dampeners such as "kind of", "slightly" and "barely" subtract 0.293 (`BOOSTER_DICT`).
- **Negation.** A word from `NEGATE` ("not", "isn't", "never", "without", ...) within the three preceding words flips the valence and scales it by `N_SCALAR = -0.74`.
- **"but".** This is a contrastive conjunction: words after "but" count more and words before it count less. The README lists this as "contrastive conjunction sensitivity". In the installed 3.10.4 source, sentiment before "but" is multiplied by 0.5 and sentiment after it by 1.5.
- Slang ("sux"), emoticons (":)", ":D"), initialisms ("lol") and some idioms are in the lexicon.

Doc examples (howto, NLTK output):
```
VADER is smart, handsome, and funny.          compound: 0.8316, neg: 0.0, neu: 0.254, pos: 0.746
VADER is smart, handsome, and funny!          compound: 0.8439
VADER is VERY SMART, handsome, and FUNNY!!!   compound: 0.9342
The book was kind of good.                    compound: 0.3832
At least it isn't a horrible book.            compound: 0.431
Today SUX!                                    compound: -0.5461
```
Triage-relevant tests:
```
'This is unacceptable'               {'neg': 0.6,  'neu': 0.4,   'pos': 0.0,   'compound': -0.4588}
'This is UNACCEPTABLE!!!'            {'neg': 0.697,'neu': 0.303, 'pos': 0.0,   'compound': -0.6817}
"I'm so frustrated, nothing works"   {'neg': 0.48, 'neu': 0.52,  'pos': 0.0,   'compound': -0.5709}
'Thanks, but it still does not work' {'neg': 0.0,  'neu': 0.755, 'pos': 0.245, 'compound': 0.2382}   # !!
'Catch utf-8 emoji such as 💘 and 😁' {... 'neu': 1.0, 'compound': 0.0}     # NLTK's VADER ignores emoji
'#fail' -> compound 0.0     'fail' -> compound -0.5423
''      -> all zeros
lexicon: frustrated=-2.4, broken=-2.1, urgent=0.8, asap=None
```

## Lexicon file
- Data package `vader_lexicon`, subdir `sentiment`, `unzip="0"` in index.xml, 90,486 bytes zipped. NLTK reads it straight from the zip at `sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt`.
- URL: https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/sentiment/vader_lexicon.zip
- Format (README): tab-delimited TOKEN, MEAN-SENTIMENT-RATING, STANDARD DEVIATION, RAW-HUMAN-RATINGS. Only the first two columns are used.
- To add domain terms, update the dict after construction: `sia.lexicon.update({"outage": -2.0, "escalate": -1.5})`.

## Gotchas
- **"Thanks, but it still does not work" scores positive (+0.24).** "Thanks" is positive, "work" is not in the lexicon, so "not work" has nothing to flip, and "but" only reweights words that carry sentiment. Combine VADER with urgency and complaint keywords. Don't use compound alone as the frustration score.
- `urgent` scores **positive** (+0.8) in the lexicon and `asap` is missing. VADER measures sentiment, not urgency, so urgency needs its own keyword signal.
- **NLTK's VADER does not translate emoji.** The README example with emoji (compound 0.7003) comes from the standalone `vaderSentiment` package. In NLTK the same sentence scores 0.0 (tested). If emoji matter, map them to words first.
- Hashtags are ignored (`#BAD` is neutral, per the docs). Strip the `#` first.
- VADER was tuned on sentence-level social text. For long emails, also score each sentence with `sent_tokenize` and keep `min(compound)`. One angry sentence can be diluted by polite filler.
- Score cleaned text, with quoted replies and signatures removed, but keep the stopwords, caps and punctuation. These carry signal.
- The default `lexicon_file` points **inside the zip**. If you ship only the unzipped `vader_lexicon/vader_lexicon.txt`, the constructor raises `LookupError` (tested on 3.9.4 and 3.10.4). Keep the zip, or pass `lexicon_file='sentiment/vader_lexicon/vader_lexicon.txt'`.
- Create the `SentimentIntensityAnalyzer` once. The constructor loads the lexicon file. The howto example re-creates it in the loop, which is slow.
