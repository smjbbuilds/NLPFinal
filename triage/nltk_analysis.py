"""Corpus-level NLTK analysis: top terms (FreqDist) and key phrases (bigram collocations)."""
from nltk import FreqDist
from nltk.collocations import BigramAssocMeasures, BigramCollocationFinder

from .text import _stopwords, clean_email, content_tokens, tokenize
from .text import top_terms as _top_terms


def ticket_top_terms(text, n=5):
    return _top_terms(text, n)


def corpus_top_terms(texts, n=25):
    """Document-frequency top terms: each term counted once per ticket, then sorted."""
    fd = FreqDist()
    for t in texts:
        fd.update(set(content_tokens(clean_email(t))))
    ranked = sorted(fd.items(), key=lambda kv: (-kv[1], kv[0]))
    return [[term, count] for term, count in ranked[:n]]


def key_phrases(texts, n=20):
    """Bigram key phrases ranked by likelihood ratio (no bigrams across ticket boundaries)."""
    stop = _stopwords()
    docs = [[w for w in tokenize(clean_email(t)) if w.isalpha()] for t in texts]
    finder = BigramCollocationFinder.from_documents(docs)
    finder.apply_freq_filter(3)
    finder.apply_word_filter(lambda w: w in stop or len(w) < 3)
    scored = finder.score_ngrams(BigramAssocMeasures().likelihood_ratio)
    scored.sort(key=lambda x: (-x[1], x[0]))
    return [[" ".join(bg), round(float(s), 3)] for bg, s in scored[:n]]
