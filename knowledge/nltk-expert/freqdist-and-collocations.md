# FreqDist, ConditionalFreqDist and collocations (bigram and trigram phrases)

Source (fetched 2026-12-04):
- https://www.nltk.org/api/nltk.probability.html
- https://www.nltk.org/howto/collocations.html
- https://www.nltk.org/api/nltk.collocations.html
- https://www.nltk.org/api/nltk.metrics.association.html

Outputs marked "(tested)" come from NLTK 3.10.4. No data download is needed for anything in this note.

## FreqDist (subclass of collections.Counter)
```python
from nltk.probability import FreqDist      # also nltk.FreqDist
fd = FreqDist(tokens)                      # or: fd = FreqDist(); fd[w] += 1
fd.most_common(n)   # Counter method -> [(sample, count), ...]
fd.N()              # total outcomes recorded (sum of counts)
fd.B()              # number of bins with count > 0 (== len(fd))
fd.freq(sample)     # count / N, a float in [0, 1]
fd.hapaxes()        # samples that occur exactly once
fd.max()            # most frequent sample; docs: tie -> undefined, empty -> None (3.10.4 actually raises ValueError, tested)
fd[sample]          # 0 for unseen samples (no KeyError)
fd.r_Nr(bins=None), fd.Nr(r, bins=None), fd.copy(), fd.pformat(maxlen=10), fd.pprint(maxlen=10, stream=None)
fd.tabulate(...), fd.plot(..., cumulative=False, percents=False, show=False)   # plot needs matplotlib
```
```python
>>> w = 'login still broken login still broken export failed login still broken again'.split()
>>> fd = FreqDist(w)
>>> fd.most_common(3), fd.N(), fd.B(), round(fd.freq('login'), 3), fd.hapaxes()
([('login', 3), ('still', 3), ('broken', 3)], 12, 6, 0.25, ['export', 'failed', 'again'])   # (tested)
```
`update()` and `setdefault()` are overridden so that the cached `N` stays correct.

## ConditionalFreqDist (brief)
This is a `defaultdict` that maps each condition to a FreqDist. Build it from `(condition, sample)` pairs:
```python
from nltk.probability import ConditionalFreqDist
cfd = ConditionalFreqDist((label, w) for label, text in docs for w in text.split())
cfd.conditions()            # ['neg', 'pos']
cfd['neg'].most_common(1)   # [('refund', 2)]     (tested)
```
Use it for "top terms per bucket", for example by sentiment label or by client.

## Collocation finders
```python
from nltk.collocations import BigramCollocationFinder, TrigramCollocationFinder, QuadgramCollocationFinder
from nltk.metrics import BigramAssocMeasures, TrigramAssocMeasures   # also nltk.collocations.BigramAssocMeasures()

BigramCollocationFinder.from_words(words, window_size=2)     # classmethod
BigramCollocationFinder(word_fd, bigram_fd, window_size=2)  # build from your own FreqDists
TrigramCollocationFinder.from_words(words, window_size=3)
finder.apply_freq_filter(min_freq)          # drop ngrams with count < min_freq
finder.apply_word_filter(fn)                # drop ngrams where fn(w) is True for ANY word
finder.apply_ngram_filter(fn)               # fn(w1, w2[, w3]) -> True drops the ngram
finder.nbest(score_fn, n)                   # top n ngrams (tuples only)
finder.score_ngrams(score_fn)               # [(ngram, score), ...] sorted desc
finder.above_score(score_fn, min_score)
finder.ngram_fd, finder.word_fd             # the underlying FreqDists
```
With `window_size > 2`, the finder counts non-contiguous pairs (Church & Hanks). `score_ngram` scales counts by 1/(window_size-1).

## Association measures (BigramAssocMeasures; Trigram has the same names)
Each measure is called as `score_fn(n_ii, (n_ix, n_xi), n_xx)`, using the marginals of the contingency table. Usually you just pass the method to `nbest` or `score_ngrams`.
- `raw_freq`: relative frequency of the ngram. Simplest; good for "most common phrases".
- `pmi`: pointwise mutual information. It **favours rare pairs**.
- `likelihood_ratio`: Dunning log-likelihood. Robust on small counts; a good default for short ticket text.
- `chi_sq`: Pearson chi-square. `student_t`, `phi_sq`, `dice`, `jaccard`, `poisson_stirling` and `mi_like` are also available. `fisher` requires scipy.

Howto checks: `pmi(20, (42, 20), 14307668)` gives 18.38. `likelihood_ratio(110, (2552, 221), 31777)` gives 270.72.

## Example (howto pattern + tested on ticket words)
```python
bm = BigramAssocMeasures()
finder = BigramCollocationFinder.from_words(w)
finder.nbest(bm.raw_freq, 2)            # [('login','still'), ('still','broken')]
finder.score_ngrams(bm.pmi)[:2]         # [(('export','failed'), 3.58...), (('broken','again'), 2.0)]  <- hapaxes win
finder.apply_freq_filter(2)
finder.score_ngrams(bm.likelihood_ratio)  # [(('login','still'), 13.496...), (('still','broken'), 13.496...)]
t = TrigramCollocationFinder.from_words(w); t.apply_freq_filter(2)
t.nbest(TrigramAssocMeasures.likelihood_ratio, 2)   # [('login','still','broken')]   (all tested)
```
Stopword filtering, following the howto:
```python
ignored = set(nltk.corpus.stopwords.words('english'))
finder.apply_word_filter(lambda w: len(w) < 3 or w.lower() in ignored)
```

## Gotchas
- **PMI on small text ranks one-off pairs first.** Always call `apply_freq_filter(2)` or `(3)` before `nbest(pmi, ...)`, or use `likelihood_ratio` / `raw_freq`. The howto shows the same issue on Genesis.
- **Filter after building the finder, not before.** If you remove stopwords from the token list first, you create fake adjacencies: "not working" becomes "working ...". Pass the full token stream to `from_words` and use `apply_word_filter`.
- **Stop bigrams from crossing document boundaries.** Concatenating emails creates bigrams like (last word of email 1, first word of email 2). Insert a sentinel such as `None` between documents and filter it with `apply_word_filter(lambda w: w is None or ...)`. Tested: `from_words` accepts `None` tokens.
- Filters change the finder in place and cannot be undone. Rebuild the finder to try different thresholds.
- Ties are ordered deterministically. In the installed source, `score_ngrams` sorts by `(-score, ngram)`, so equal scores come out in alphabetical order, and `nbest` is the first n of that list. One consequence: a `None` sentinel that has **not** been filtered out can raise `TypeError` during that sort, because None cannot be compared with str. Always filter the sentinel.
- `FreqDist.most_common` keeps first-seen order for ties (Counter behaviour).
- `fd.freq(x)` divides by `N()`; on an empty FreqDist it returns 0 (tested). `fd.max()` on an empty FreqDist **raises `ValueError`** in 3.10.4 (tested), although the API page says it returns None. Guard with `if fd:`.
