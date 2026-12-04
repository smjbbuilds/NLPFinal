# 01 — What NLTK does best for Client Inbox Triage

Research date: 2026-12-04. Every claim links to a source in the [Sources](#sources) list (bracketed numbers like [S3]).
Lines marked **(tested)** were run locally against NLTK 3.10.4 on Python 3.13 with data from the official
`nltk_data` repo. That is not a source citation, only a check that the snippet works.

## Summary

- NLTK is the **lightweight, explainable, browser-capable** half of the stack. It is a built-in Pyodide package
  (Pyodide 314.0.8 ships `nltk 3.9.4`) [S12], and the four data packages we need come to about **400 KB** [S13].
- Its main value for triage is **VADER** [S2][S3][S10]. It is a rule-based sentiment scorer that already models the
  signals angry clients use: ALL CAPS, `!!!`, boosters ("very"), negation ("not"), and "but" contrast.
  The compound score is in [-1, 1]. The standard cutoff for "negative" is ≤ -0.05 [S10].
- VADER has **no idea about urgency**. "down", "outage", "asap", "refund", "immediately" are not in its lexicon.
  "urgent" is even scored **positive** (+0.8) **(tested)**. So we add a small hand-built urgency lexicon and
  combine the two (formula in §7).
- `TweetTokenizer` [S5], stopwords [S8], `FreqDist` [S6] and the collocation finders [S7] give us top terms and key
  phrases with very little code. All of them are deterministic, so the browser and build-time results match.
- NLTK is **weak at NER** and at real parsing. NER should be spaCy's job at build time (§10).

## What NLTK does best for triage

| Capability | NLTK API | How we use it | Source |
|---|---|---|---|
| Sentence split | `nltk.tokenize.sent_tokenize` (Punkt, `punkt_tab` data) | Per-sentence VADER; find the angriest sentence to highlight | [S1][S4] |
| Email-friendly tokens | `nltk.tokenize.TweetTokenizer(preserve_case=..., reduce_len=True)` | Keeps `:(` and `we'll` as single tokens; shortens "sooooo" to "sooo" | [S5] |
| Simple word tokens | `RegexpTokenizer`, `wordpunct_tokenize` | Fallback with no data needed; alphabetic-only term counts | [S1] |
| Stopwords | `nltk.corpus.stopwords.words("english")` + our domain list | Remove "hi / thanks / regards" noise before counting | [S8][S9] |
| Frustration | `nltk.sentiment.vader.SentimentIntensityAnalyzer().polarity_scores()` | `compound` → frustration; caps and `!` intensify it | [S2][S3][S10][S11] |
| Top terms | `nltk.FreqDist(...).most_common(n)` | "Top issues" bar chart over all tickets | [S6] |
| Key phrases | `BigramCollocationFinder` + `BigramAssocMeasures.likelihood_ratio` / `.pmi`, `apply_freq_filter` | "password reset", "invoice total" style phrases | [S7] |
| Urgency | Our lexicon + `nltk.util.ngrams` + VADER intensity signals | Urgency score and the reasons behind it | [S10][S11] (VADER part) |
| Data shipping | `nltk.data.path` + zip packages from `nltk_data` | Load data in the browser from our own static files | [S9][S13] |

## 1. Tokenizing

- `word_tokenize(text, language='english', preserve_line=False)` uses an improved `TreebankWordTokenizer` together
  with `PunktSentenceTokenizer`. It **needs the Punkt models** [S1].
- `sent_tokenize(text, language='english')` uses Punkt for the given language [S1]. In current NLTK it loads
  `tokenizers/punkt_tab/{lang}/` through `PunktTokenizer` [S14].
- `wordpunct_tokenize` is a regular-expression tokenizer that splits on whitespace and punctuation. It needs **no data** [S1].
- `TweetTokenizer(preserve_case=True, reduce_len=False, strip_handles=False, match_phone_numbers=True)` [S5]:
  - With `preserve_case=False` it lowercases everything **except emoticons**.
  - With `reduce_len=True` it cuts runs of 3+ repeated characters down to 3.
  - Its own doc example keeps `:-)`, `<3` and `!!!` as `'!','!','!'` [S5].

**Which one is best for client emails? `TweetTokenizer`.** It is the only one of these that keeps emoticons whole
and handles elongation. `word_tokenize` splits `:(` into `':' '('` and `we'll` into `'we' "'ll"` **(tested)**:

```python
from nltk.tokenize import TweetTokenizer, sent_tokenize
tok = TweetTokenizer(preserve_case=False, reduce_len=True)
msg = "Our dashboard has been DOWN since 9am!!! This is unacceptable :( We need a fix ASAP or we'll cancel."
tok.tokenize(msg)
# [..., 'down', 'since', '9am', '!', '!', '!', ..., 'unacceptable', ':(', ..., 'asap', 'or', "we'll", 'cancel', '.']
sent_tokenize(msg)            # needs punkt_tab/english
# ['Our dashboard has been DOWN since 9am!!!', "This is unacceptable :( We need a fix ASAP or we'll cancel."]
```

Practical notes:
- Keep a `preserve_case=True` pass as well. ALL-CAPS detection needs the original casing.
- Strip quoted reply chains ("On … wrote:") and signatures before tokenizing. NLTK has no email-structure parser.

## 2. Stopwords (plus domain stopwords)

`stopwords.words("english")` returns **198 words** in the current data package **(tested)**. The package also ships an
`english-extended` list (285 words), which was added in NLTK 3.10.4 [S15]. The standard list **includes `not`, `no`,
`nor`, `don't`, `very`, `but`** **(tested)**. These are exactly the words VADER relies on (§3). So:

> **Rule:** run VADER on the raw text. Remove stopwords **only** for term counts and collocations.

```python
from nltk.corpus import stopwords
DOMAIN_STOP = {"hi", "hello", "hey", "dear", "thanks", "thank", "thx", "regards", "best", "cheers",
               "please", "team", "kind", "sincerely", "sent", "iphone", "re", "fw", "fwd"}
STOP = set(stopwords.words("english")) | DOMAIN_STOP
```

## 3. VADER for frustration

API: `SentimentIntensityAnalyzer(lexicon_file='sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt')`
and `polarity_scores(text)` [S2]. It returns `neg/neu/pos/compound`. The lexicon has 7,502 entries **(tested)**.

How the scores work (from the README [S10] and the code [S11]):
- **compound** is the sum of the valence of each lexicon word, adjusted by the rules below, then normalized as
  `score / sqrt(score² + alpha)` with `alpha = 15`. The result lies in [-1, 1] [S10][S11].
- **Thresholds:** positive if compound ≥ 0.05. Neutral if -0.05 < compound < 0.05. Negative if compound ≤ -0.05 [S10].
- `pos/neu/neg` are proportions of the text and do **not** include the rule-based adjustments [S10]. Use `compound`.

Rules that matter for angry or urgent emails:

| Signal | Rule in NLTK's VADER | Source |
|---|---|---|
| ALL CAPS | +`C_INCR` = 0.733 to the word's valence. Applies **only if some but not all** words are caps (`allcap_differential`) | [S2][S11] |
| `!` | +0.292 per `!`, up to 4. Added to the summed score in the direction of its sign | [S11] |
| `??`/`???` | 2–3 `?` add 0.18 each. More than 3 add 0.96 | [S11] |
| Boosters / dampeners | `B_INCR` = 0.293 ("very", "extremely", "totally"…) and `B_DECR` = -0.293 ("kinda", "slightly"…), from `BOOSTER_DICT` | [S2][S10] |
| Negation | Any of the 3 preceding words in `NEGATE` ("not", "isn't", "never", "without"…) multiplies valence by `N_SCALAR` = -0.74 | [S2][S11] |
| "but" | Sentiment before "but" × 0.5, after "but" × 1.5 | [S11] |
| Emoticons/slang | `:(`, "sux", "lol" are in the lexicon | [S3][S10] |

The official howto shows the escalation: "The movie was bad." -0.5423 → "VERY bad movie." -0.6732 →
"VERY BAD movie!" -0.7616 [S3]. Our own checks **(tested)**:

| Text | compound |
|---|---|
| "This is unacceptable." | -0.4588 |
| "This is UNACCEPTABLE!!!" | -0.6817 |
| "The fix worked but billing is still broken and I am furious" | -0.8807 |
| "The dashboard is DOWN!!!" | **0.0** (no lexicon word, so `!` has nothing to amplify) |
| "Urgent: outage, need refund immediately" | **+0.2023** ("urgent" = +0.8 in the lexicon) |

Gotchas:
- NLTK's port ignores hashtags (`#BAD` is neutral) [S2]. Unlike the standalone `vaderSentiment` package
  [S10], it has no emoji-to-text step. We found no emoji handling in `nltk/sentiment/vader.py` [S11].
- VADER was tuned on social-media text [S10]. Polite business wording ("I'm a bit concerned…") will score
  only mildly negative, so calibrate thresholds on the dataset.
- "but" handling uses the **first** "but" in the scored text [S11]. Scoring sentence by sentence with
  `sent_tokenize` and then taking the min / mean is more robust for long emails.

```python
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import sent_tokenize
sia = SentimentIntensityAnalyzer()
def vader_doc(text):
    sents = sent_tokenize(text) or [text]
    scores = [sia.polarity_scores(s)["compound"] for s in sents]
    return {"compound": sia.polarity_scores(text)["compound"],
            "worst_sentence": sents[scores.index(min(scores))], "min_sentence": min(scores)}
```

## 4. FreqDist for top terms

`FreqDist` subclasses `Counter`. Useful members are `most_common(n)`, `N()` (total outcomes), `B()` (bins),
`freq(sample)` and `hapaxes()` [S6].

```python
from nltk import FreqDist
words = [w for d in docs for w in tok.tokenize(d) if w.isalpha() and len(w) > 2 and w not in STOP]
top_terms = FreqDist(words).most_common(15)    # [('invoice', 9), ('login', 9), ('password', 9), ...]  (tested)
```

Use **document frequency** for "top issues" (count a term once per ticket: `FreqDist(set(...))` per doc, summed).
Otherwise one long rant dominates the chart.

## 5. Collocations for key phrases

Taken from the official howto [S7]: `BigramCollocationFinder.from_words(tokens)`, `apply_freq_filter(n)`,
`apply_word_filter(fn)`, `apply_ngram_filter(fn)`, `nbest(measure, n)`, `score_ngrams(measure)`, and
`BigramAssocMeasures().pmi / likelihood_ratio / raw_freq / student_t / chi_sq`. The howto shows that PMI alone
favours rare pairs. Filtering with `apply_freq_filter(3)` fixes that [S7]. Its stopword-filtered example uses
`likelihood_ratio` [S7].

```python
from nltk.collocations import BigramCollocationFinder, BigramAssocMeasures
bm = BigramAssocMeasures()
finder = BigramCollocationFinder.from_documents(            # no bigrams across ticket boundaries
    [[w for w in tok.tokenize(d) if w.isalpha()] for d in docs])
finder.apply_freq_filter(3)                                  # >= 3 occurrences across corpus
finder.apply_word_filter(lambda w: w in STOP or len(w) < 3)
key_phrases = finder.nbest(bm.likelihood_ratio, 20)          # [('password','reset'), ('invoice','total'), ...] (tested)
```

Recommendation: rank by **`likelihood_ratio`** (more stable at a few hundred tickets). Show **PMI** only after a
frequency filter. For a single message in the browser, collocations are meaningless, so show its matched lexicon
terms and its corpus key phrases instead.

## 6. Urgency lexicon

VADER scores how negative a message is, not how urgent it is. None of `asap`, `down`, `outage`, `refund`,
`immediately`, `deadline` is in `vader_lexicon`, and `cancel` is just -1.0 **(tested)**. So we keep a small,
explainable, hand-weighted lexicon that includes bigrams via `nltk.util.ngrams`:

```python
from nltk.util import ngrams
URGENCY = {"urgent": 1.0, "urgently": 1.0, "asap": 1.0, "emergency": 1.0, "critical": 0.9, "outage": 1.0,
           "down": 0.6, "immediately": 0.8, "deadline": 0.6, "blocked": 0.7, "escalate": 0.8,
           "refund": 0.5, "cancel": 0.7, "today": 0.3, "tonight": 0.3,
           ("right", "now"): 0.8, ("as", "soon"): 0.6, ("not", "working"): 0.7, ("cannot", "login"): 0.7}
def urgency_hits(lower_tokens):
    return [t for t in lower_tokens if t in URGENCY] + [b for b in ngrams(lower_tokens, 2) if b in URGENCY]
```

Keep it as a JSON file shared by the build script and the browser so both use the same weights. Tune it on the dataset.

## 7. Proposed frustration / urgency scoring

Signals per message (all in [0, 1]):
- `neg = max(0, -compound)` from VADER [S10]
- `caps = min(1, 5 × share of words with ≥3 letters that are ALL CAPS)`. Keep an acronym allow-list (API, CSV, SSO).
- `excl = min(count("!"), 4) / 4`. This mirrors VADER's own 4-`!` cap [S11].
- `lex = 1 − exp(−Σ weights of urgency hits)`. This saturates, so 5 hits do not reach 5×.
- `gate = 1.0 if compound ≤ −0.05 else 0.3`. Caps and `!` mostly **intensify** existing negativity, which is how VADER treats them [S11].

```
frustration = 0.75·neg + 0.25·gate·(0.5·caps + 0.5·excl)
urgency     = 0.60·lex + 0.20·excl + 0.10·caps + 0.10·neg
priority    = max(urgency, 0.5·urgency + 0.5·frustration)   → bands: ≥0.6 High, ≥0.35 Medium, else Low
```

Sanity check **(tested)**, values shown as (compound, frustration, urgency):
- "quick question about exporting reports to CSV. Thanks!" → (0.49, 0.03, 0.11)
- "dashboard has been DOWN since 9am!!! … unacceptable :( … fix ASAP or we'll cancel." → (−0.83, 0.79, 0.83)
- "Urgent: outage, need refund immediately" → (+0.20, 0.00, 0.58). Urgent without being angry, which is correct.
- "really disappointed with the new pricing, but no rush." → (−0.61, 0.46, 0.06). Frustrated but not urgent.

The weights are a heuristic starting point, not learned values. For the project report, hand-label about 50 tickets and
tune the weights against those labels.

## 8. Data packages needed and sizes

From the official `index.xml` [S13]. Sizes are bytes (zip / unzipped).

| Package | Subdir | Zip | Unzipped | Needed for |
|---|---|---|---|---|
| `punkt_tab` | tokenizers | 4,319,076 | 10,885,330 | `sent_tokenize`, `word_tokenize` |
| `stopwords` | corpora | 37,733 | 89,446 | stopwords |
| `vader_lexicon` | sentiment | 90,486 | 434,147 | VADER |
| *(not needed)* `punkt` | tokenizers | 13,905,355 | 37,245,719 | legacy pickle, retired |
| *(NER only)* `maxent_ne_chunker_tab` | chunkers | 5,449,208 | 14,621,652 | `ne_chunk` |
| *(NER only)* `averaged_perceptron_tagger_eng` | taggers | 1,539,115 | 5,703,817 | `pos_tag` |
| *(NER only)* `words` | corpora | 757,777 | 2,498,552 | `ne_chunk` |

**punkt → punkt_tab.** NLTK 3.9 (Aug 2024) fixed CVE-2024-39705 by replacing the pickled models (punkt, chunker,
taggers) with pickle-free `_tab` packages. The ChangeLog marks this as a breaking change [S15][S16]. The ChangeLog credits
"3.8.2" contributors under 3.9, but PyPI has **no files for 3.8.2** [S15][S17]. So `nltk.download('punkt')` tutorials are
stale. Use `nltk.download('punkt_tab')`. In unreleased 3.10.5, loading old `punkt` pickles raises `ValueError` [S15].

**Browser trim (tested):** only `punkt_tab/english/` is needed (≈248 KB unzipped). `vader_lexicon.zip` and
`stopwords.zip` load **while still zipped**. Our browser bundle is ≈400 KB in total.

## 9. Pyodide compatibility

- `nltk 3.9.4` is in the Pyodide 314.0.8 "Packages built in Pyodide" list. Load it with `pyodide.loadPackage()` or
  `micropip.install()` [S12]. The recipe is the pure-Python wheel and declares `regex` as its run requirement [S18].
  `regex`, `click`, `joblib` and `tqdm` are all in the same list [S12].
- Version skew: the build-time pip gives **3.10.4** (latest, needs Python ≥ 3.10) [S17], while the browser gets **3.9.4**.
  The VADER / tokenizer / collocation APIs used here are the same in both. Pin `nltk==3.9.4` at build time anyway so the
  numbers match exactly.
- NLTK looks for data in the directories in `nltk.data.path`. The `NLTK_DATA` env var sets this, or you can unzip packages
  manually into `nltk_data/<subdir>/` [S9]. The zip URLs follow the pattern
  `https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/<subdir>/<id>.zip` [S9][S13]. raw.githubusercontent.com
  sends `access-control-allow-origin: *` **(tested)**. **Self-host** the files in our static site anyway (no third-party
  dependency, works offline, no rate limits).

```js
// browser: load NLTK + our trimmed nltk_data, then run the same triage.py as the build
const py = await loadPyodide();
await py.loadPackage("nltk");
const files = ["sentiment/vader_lexicon.zip", "corpora/stopwords.zip",
               "tokenizers/punkt_tab/english/abbrev_types.txt", "tokenizers/punkt_tab/english/collocations.tab",
               "tokenizers/punkt_tab/english/ortho_context.tab", "tokenizers/punkt_tab/english/sent_starters.txt"];
for (const f of files) {
  const buf = new Uint8Array(await (await fetch(`nltk_data/${f}`)).arrayBuffer());
  py.FS.mkdirTree(`/nltk_data/${f.split("/").slice(0, -1).join("/")}`);
  py.FS.writeFile(`/nltk_data/${f}`, buf);
}
await py.runPythonAsync(`import nltk; nltk.data.path.insert(0, "/nltk_data")`);
```

(The Pyodide calls `loadPyodide`, `loadPackage` and `FS` are standard Pyodide API. Only `loadPackage` is cited from [S12].
Check the rest against the Pyodide docs during implementation.)

Build-time caveat for NLTK ≥ 3.10: the new path sandbox reads data only from directories in `nltk.data.path`. It
skips directories that other accounts can write to, and `/tmp` is not a data root [S15]. We hit this warning
**(tested)**. Keep `nltk_data/` inside the repo with normal permissions.

## 10. Recommended NLTK responsibilities in the app

| Where | NLTK does | spaCy does |
|---|---|---|
| Build (Python, all tickets) | TweetTokenizer, stopwords, VADER per message and per sentence, urgency lexicon, FreqDist top terms, bigram key phrases (LLR) | NER (ORG, PERSON, DATE, MONEY, PRODUCT), lemmatized noun chunks for issue grouping |
| Browser (Pyodide, "Analyze your own message") | Same `triage.py` functions: VADER, urgency lexicon, caps/`!` signals, matched terms, worst sentence | — (not shipped; too heavy) |
| Both | Shared `urgency_lexicon.json`, `domain_stopwords.json`, and scoring weights | — |

## 11. Limitations (be honest in the report)

- **NER.** `ne_chunk` needs about 7.7 MB of extra data [S13] and gave poor results on our samples **(tested)**. "Hi" was
  tagged GPE, "Acme Corp" was tagged PERSON, no dates were found, and lowercase text returned **no entities at all**.
  Use spaCy for entities.
- **VADER is lexicon-bound.** Domain failure words ("down", "outage", "not working") score 0. "urgent" scores positive
  **(tested)**. It was built for social media [S10]. Sarcasm and polite-but-angry business tone are missed.
- **No context or long-range negation.** Negation looks back 3 words. "but" uses only the first occurrence [S11].
- **Collocations need volume.** PMI is unreliable on rare pairs without a frequency filter [S7]. They don't work on a single message.
- **No email structure.** No parsing of quoted replies, signatures or HTML. We must clean these ourselves.
- **Docs drift.** The install page still says Python 3.9–3.13 [S19], but PyPI 3.10.4 requires ≥ 3.10 [S17]. The release-notes
  page stops at 3.9.2 [S16]. The GitHub ChangeLog [S15] is the up-to-date record.

## Sources

Fetched successfully on 2026-12-04 (nltk.org and pyodide.org pages through a scraping service because direct access was
blocked; the GitHub raw files and PyPI JSON were fetched directly):

- [S1] https://www.nltk.org/api/nltk.tokenize.html
- [S2] https://www.nltk.org/api/nltk.sentiment.vader.html
- [S3] https://www.nltk.org/howto/sentiment.html
- [S4] https://raw.githubusercontent.com/nltk/nltk/develop/nltk/tokenize/__init__.py
- [S5] https://www.nltk.org/api/nltk.tokenize.casual.html
- [S6] https://www.nltk.org/api/nltk.probability.FreqDist.html
- [S7] https://www.nltk.org/howto/collocations.html
- [S8] https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/stopwords.zip (downloaded and inspected)
- [S9] https://www.nltk.org/data.html
- [S10] https://raw.githubusercontent.com/cjhutto/vaderSentiment/master/README.rst (README of https://github.com/cjhutto/vaderSentiment; cites Hutto & Gilbert, ICWSM-14)
- [S11] https://raw.githubusercontent.com/nltk/nltk/develop/nltk/sentiment/vader.py (also compared with https://raw.githubusercontent.com/cjhutto/vaderSentiment/master/vaderSentiment/vaderSentiment.py)
- [S12] https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- [S13] https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/index.xml (+ downloaded `vader_lexicon.zip`, `stopwords.zip`, `punkt_tab.zip`, and the NER packages from `.../gh-pages/packages/`)
- [S14] https://raw.githubusercontent.com/nltk/nltk/develop/nltk/tokenize/punkt.py
- [S15] https://raw.githubusercontent.com/nltk/nltk/develop/ChangeLog
- [S16] https://www.nltk.org/news.html
- [S17] https://pypi.org/pypi/nltk/json (PyPI metadata for https://pypi.org/project/nltk/)
- [S18] https://raw.githubusercontent.com/pyodide/pyodide-recipes/main/packages/nltk/meta.yaml
- [S19] https://www.nltk.org/install.html
- (summary only) https://www.nltk.org/api/nltk.corpus.html
