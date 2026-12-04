---
name: nltk-text-preprocessing
description: Clean client emails and tokenize them with NLTK (TweetTokenizer, sent_tokenize with punkt_tab, English stopwords plus email stopwords) and manage NLTK data packages for build time and Pyodide. Use when writing or reviewing NLTK text preprocessing.
---

# NLTK preprocessing for emails

Reference: `knowledge/nltk-expert/tokenizers.md`, `stopwords.md` and `data-downloads.md`. Research: `docs/01-nltk-research.md`.

1. **Pin `nltk==3.9.4`.** That is the version Pyodide 314.0.8 ships, so build and browser match.
2. **Clean before tokenizing:**
   - drop quoted reply lines (`>`) and `On … wrote:` blocks;
   - drop signatures after `--`, "Best regards", "Kind regards", "Thanks,";
   - run `html.unescape`;
   - collapse whitespace.
   - Keep the original text for display.
3. **Tokenize with `TweetTokenizer(preserve_case=False, reduce_len=True)`.** It keeps `:(`, `!!!`, contractions and IDs together, which suits emails. Use `sent_tokenize` (it needs `punkt_tab`) only where sentence boundaries matter.
4. **Stopwords:** `stopwords.words("english")` plus email stopwords: hi, hello, dear, thanks, thank, regards, best, team, please, kind, support, sincerely, hope, message, writing.
   - The NLTK list contains *not / no / very / but*. **Never remove stopwords before VADER.** Remove them only for counting.
5. **Keep a token only for counting** if `token.isalpha()` and `len(token) > 2` and it isn't a stopword. Placeholders like `<acc_num>` are dropped.
6. **Data packages:** `punkt_tab` (English only), `stopwords` and `vader_lexicon`.
   - Build time: `python -m nltk.downloader -d nltk_data punkt_tab stopwords vader_lexicon`, with `nltk_data/` inside the repo.
   - Browser: ship the zips under `site/nltk_data/`.
