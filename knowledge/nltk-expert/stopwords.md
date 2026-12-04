# NLTK stopwords and corpus readers

Source (fetched 2026-12-04):
- https://www.nltk.org/api/nltk.corpus.html
- https://www.nltk.org/howto/corpus.html
- https://raw.githubusercontent.com/nltk/nltk/develop/ChangeLog (for `english-extended`)
- https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/index.xml (package metadata)

Outputs marked "(tested)" come from NLTK 3.10.4 with the `stopwords` package downloaded on 2026-12-04.

## Basics
```python
from nltk.corpus import stopwords          # a LazyCorpusLoader; nothing is read until first use
stopwords.fileids()                        # languages, e.g. ['albanian','arabic','azerbaijani',...]
stopwords.words('english')                 # list[str], lowercase
stopwords.words(['english', 'spanish'])    # a list of fileids gives the concatenation
stopwords.raw('english')                   # newline-separated raw text
```
- The stopwords corpus is a `WordListCorpusReader`: one word per line, one file per language. The howto shows `stopwords.fileids()` → `['arabic', 'azerbaijani', 'bengali', 'danish', 'dutch', 'english', ...]`.
- Corpus reader functions take an `item` (a fileid or a list of fileids). Readers return `words()`, `sents()`, `raw()` and so on (api/nltk.corpus.html, "Corpus Reader Functions").
- When `nltk.corpus` is imported, it creates lazy reader instances. The data is only located through `nltk.data.path` on first access, so a missing package fails at that first call, not at import.

Tested facts (data downloaded 2026-12-04):
```python
>>> sw = stopwords.words('english'); len(sw)
198
>>> sw[:10]
['a', 'about', 'above', 'after', 'again', 'against', 'ain', 'all', 'am', 'an']
>>> 'not' in sw, "don't" in sw, 'no' in sw, "can't" in sw
(True, True, True, False)
>>> len(stopwords.fileids())
34
>>> len(stopwords.words('english-extended'))      # added in 3.10.4 (ChangeLog PR #3747)
285
```

## Extending with domain stopwords (triage)
Build one `set` once at import time. Membership tests on a set are O(1); on a list they are slow.
```python
from nltk.corpus import stopwords
DOMAIN_STOP = {"hi", "hello", "team", "please", "thanks", "thank", "regards",
               "would", "could", "also", "get", "us", "ticket", "email"}
STOP = set(stopwords.words("english")) | DOMAIN_STOP
tokens = [t for t in tokens if t not in STOP and len(t) > 2]
```
- Lowercase tokens **before** you look them up. The list is all lowercase.
- Keep the domain list in version control, for example `data/stopwords_domain.txt`, and load it in both the build script and Pyodide so the two outputs match.
- To keep negation words for phrase mining (for example "not working"), remove them from the set: `STOP -= {"not", "no", "nor", "don't", "doesn't", "didn't", "isn't", "wasn't", "won't"}`.

## Custom word lists with a corpus reader (optional)
```python
from nltk.corpus.reader import WordListCorpusReader
domain = WordListCorpusReader("/path/to/lists", ["support_stop.txt"])
domain.words("support_stop.txt")
```
In practice, a plain `open(...).read().split()` does the same job with fewer moving parts.

## Data package facts (index.xml)
- id `stopwords`, subdir `corpora`, size 37,733 bytes zipped (89,446 unzipped).
- URL: https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/stopwords.zip
- Once unzipped, the files live at `<nltk_data>/corpora/stopwords/english` and so on, plus a README.

## Gotchas
- **Do not run VADER on stopword-stripped text.** The English list contains `not`, `no`, `nor`, `don't`, `isn't` and similar words. Removing them deletes negation, so "not good" becomes "good". Strip stopwords only for term and phrase counting.
- `"can't"` is **not** in the list but `"don't"` is. `word_tokenize` also turns "can't" into `ca` + `n't`, and neither piece is a stopword. Filter with `len(t) > 2` and an alphabetic regex.
- The list includes contraction fragments such as `ain`, `aren`, `couldn` and `mustn`, because it was made for tokenizers that split on the apostrophe.
- `LookupError: Resource stopwords not found` appears on the first `.words()` call, not on import. Check `nltk.data.path` (see data-downloads.md).
- `english-extended` only exists in NLTK ≥ 3.10.4 data/code. Pyodide's nltk is 3.9.4, so don't depend on it if the browser must produce identical results. Use `english` plus your own domain set.
- Stopword lists change between data releases. To get identical results at build time and in the browser, ship the **same unzipped stopwords folder** to both, or dump `sorted(STOP)` to a JSON file at build time.
