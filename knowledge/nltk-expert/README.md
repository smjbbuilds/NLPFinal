# nltk-expert knowledge folder

Reference notes for the `nltk-expert` agent on the **Client Inbox Triage** app. The app is a static Netlify site with no servers. It scores client emails and support tickets for frustration and urgency, and extracts top terms and key phrases. NLTK runs in two places: at Python build time and in the browser via Pyodide. spaCy handles entities separately and is not covered here.

Fetched: **2026-12-04**. The notes are written from the official nltk.org pages (read through Firecrawl, because direct HTTP to nltk.org is blocked in this sandbox), pyodide.org, PyPI JSON, the nltk/nltk ChangeLog, the nltk_data index.xml and the vaderSentiment README. Each note lists the exact URLs it used. Snippets marked "(tested)" were run locally on NLTK 3.10.4 (PyPI latest) and/or 3.9.4 (the Pyodide build).

## Notes
- [tokenizers.md](tokenizers.md): `word_tokenize`, `sent_tokenize`/`PunktTokenizer` (punkt_tab), `TreebankWordTokenizer`, `TweetTokenizer` (preserve_case, reduce_len, strip_handles), `RegexpTokenizer`. Signatures, examples, and which tokenizer to use for what.
- [stopwords.md](stopwords.md): `stopwords.words('english')` (198 words, includes negations), domain stopword sets, corpus readers, `english-extended` (3.10.4+ only).
- [vader.md](vader.md): `SentimentIntensityAnalyzer.polarity_scores` keys, compound normalization, the ±0.05 thresholds, heuristics (punctuation, CAPS, boosters, negation, "but"), the lexicon file, and failure cases on support text.
- [freqdist-and-collocations.md](freqdist-and-collocations.md): `FreqDist` (most_common/N/B/freq/hapaxes), `ConditionalFreqDist`, `Bigram`/`TrigramCollocationFinder`, filters, `BigramAssocMeasures` (pmi, likelihood_ratio, chi_sq, raw_freq), `nbest`/`score_ngrams`.
- [data-downloads.md](data-downloads.md): `nltk.download`, CLI `-d`, `NLTK_DATA`/`nltk.data.path`, raw package URLs, the punkt -> punkt_tab change (CVE-2024-39705), the 3.10.x sandbox (proxy and permission refusals), current versions.
- [pyodide-notes.md](pyodide-notes.md): nltk 3.9.4 in Pyodide 314.0.8, `loadPackage('nltk')` vs micropip, `unpackArchive` into `/nltk_data`, a minimal 193 KB data bundle, version skew.
- [recipes-for-triage.md](recipes-for-triage.md): tested end-to-end code covering clean, tokenize, stopwords, VADER (whole text and worst sentence), urgency hits, top terms and top bigrams, with real output on 3 sample emails.

## Read these before answering
- **Any question about code that runs in both places:** read recipes-for-triage.md and pyodide-notes.md first. The build uses 3.10.4 and the browser uses 3.9.4, so shared code must avoid 3.10-only APIs.
- **LookupError, missing data, CI or Netlify build failures:** read data-downloads.md. Check for punkt vs punkt_tab, the proxy refusal, world-writable data directories, and the missing VADER zip.
- **Frustration or sentiment scoring:** read vader.md. VADER misreads "Thanks, but it still does not work" and treats "urgent" as positive. Never strip stopwords before VADER.
- **Top terms or key phrases:** read freqdist-and-collocations.md and stopwords.md. Filter after building the finder, use a sentinel between emails, and apply a frequency filter before PMI.
- **Tokenizer choice:** read tokenizers.md.
- If a note and the live docs disagree, the notes record what was observed on 2026-12-04. Re-check PyPI and the ChangeLog for newer releases. For example, 3.10.5 is listed as unreleased and refuses retired pickle packages.

## Sources that failed or were substituted
- Direct `curl` and WebFetch to www.nltk.org failed (proxy 403 / DNS not allowed). All nltk.org pages were read successfully via Firecrawl instead.
- https://www.nltk.org/nltk_data/ failed in Firecrawl as well. It was replaced by the raw `index.xml` on GitHub (gh-pages), which is the source of that page.
- GitHub Releases through `gh api` failed (403, repo not enabled for this session). It was replaced by the raw `ChangeLog` on the develop branch.
- The Pyodide runtime could not be exercised: the jsdelivr CDN is blocked. The Pyodide guidance comes from the docs, `pyodide.d.ts` and `pyodide-lock.json` in the npm package. The Python logic was verified on CPython with nltk 3.9.4.
