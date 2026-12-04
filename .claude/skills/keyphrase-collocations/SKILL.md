---
name: keyphrase-collocations
description: Find top words with NLTK FreqDist and key phrases with BigramCollocationFinder (frequency filter plus likelihood ratio or PMI) across the ticket sample and per ticket. Use when computing or reviewing top terms and key phrases.
---

# Top terms and key phrases

Reference: `knowledge/nltk-expert/freqdist-and-collocations.md`. Collocations howto: https://www.nltk.org/howto/collocations.html

- **Top terms:** `FreqDist(content_tokens).most_common(25)` over the whole sample, and the top 5 per ticket. Content tokens come from `nltk-text-preprocessing`.
- **Key phrases:**
  - Use `BigramCollocationFinder.from_documents(list_of_token_lists)`. Building from documents stops bigrams forming across ticket boundaries.
  - Then `apply_freq_filter(3)`, then `apply_word_filter` to drop stopwords and non-alphabetic tokens.
  - Rank with `nbest(BigramAssocMeasures.likelihood_ratio, 20)`.
  - PMI over-rewards rare pairs, so use it only after the frequency filter.
- Output `[[phrase, round(score, 3)], …]`, sorted by score descending and then by phrase, so the result is deterministic.
- In the UI these are labeled **NLTK**.
