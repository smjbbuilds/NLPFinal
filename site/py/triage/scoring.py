"""Frustration, urgency and priority scoring (NLTK VADER + urgency lexicon).

Pure Python + nltk + stdlib + triage.text. Identical code runs at build time and in
Pyodide. Only load_lexicon() reads a file. Pass a pre-built `sia` to avoid re-creating
VADER on every call.
"""
import json
import math
import re

from .text import clean_email, tokenize, top_terms

_CAPS_RE = re.compile(r"\b[A-Z]{3,}\b")
_MAX_NGRAM = 4
_SIA = None


def load_lexicon(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _get_sia(sia=None):
    global _SIA
    if sia is not None:
        return sia
    if _SIA is None:
        from nltk.sentiment.vader import SentimentIntensityAnalyzer

        _SIA = SentimentIntensityAnalyzer()
    return _SIA


def _r(x):
    return round(float(x), 3)


def make_sia():
    """Build a SentimentIntensityAnalyzer (callers may cache and pass it to score_text)."""
    from nltk.sentiment.vader import SentimentIntensityAnalyzer

    return SentimentIntensityAnalyzer()


def _match_terms(tokens, terms):
    """Greedy longest-match of 1..4 token phrases against the lexicon. Returns {term: weight}."""
    hits = {}
    i, n = 0, len(tokens)
    while i < n:
        matched = 0
        for size in range(min(_MAX_NGRAM, n - i), 0, -1):
            phrase = " ".join(tokens[i:i + size])
            if phrase in terms:
                hits.setdefault(phrase, terms[phrase])
                matched = size
                break
            if size == 1 and len(phrase) > 4 and phrase.endswith("s") and phrase[:-1] in terms:
                hits.setdefault(phrase[:-1], terms[phrase[:-1]])
                matched = 1
                break
        i += matched or 1
    return hits


def score_text(text, lexicon, sia=None):
    w = lexicon["weights"]
    sia = _get_sia(sia)
    text = text or ""
    vs = sia.polarity_scores(text)  # raw text: VADER needs caps, "!", negation
    compound = vs["compound"]

    allow = set(w.get("caps_allowlist", []))
    words = re.findall(r"[A-Za-z][A-Za-z']*", text)
    caps_list = [c for c in _CAPS_RE.findall(text) if c not in allow]
    n_words = len([x for x in words if len(x) >= 3]) or 1
    caps_words = len(caps_list)
    exclamations = text.count("!")
    caps_sig = min(1.0, w["caps_scale"] * caps_words / n_words)
    excl_sig = min(exclamations, w["excl_cap"]) / float(w["excl_cap"])

    neg = max(0.0, -compound)
    gate = 1.0 if compound <= w["neg_compound_threshold"] else w["gate_low"]
    frustration = min(1.0, w["frustration_neg"] * neg
                      + w["frustration_signals"] * gate * (0.5 * caps_sig + 0.5 * excl_sig))

    hits = _match_terms(tokenize(text), lexicon["urgency_terms"])
    total = sum(hits.values())
    lex = 1.0 - math.exp(-w["lex_scale"] * total)
    urgency = min(1.0, w["urgency_lex"] * lex + w["urgency_excl"] * excl_sig
                  + w["urgency_caps"] * caps_sig + w["urgency_neg"] * neg)

    urgency_hits = [{"term": t, "weight": _r(v)}
                    for t, v in sorted(hits.items(), key=lambda kv: (-kv[1], kv[0]))]
    reasons = []
    for h in urgency_hits:
        reasons.append("urgency keyword '%s' (NLTK)" % h["term"])
    if caps_words:
        reasons.append("ALL-CAPS words: %s (NLTK)" % ", ".join(sorted(set(caps_list))[:4]))
    if exclamations:
        reasons.append("%d exclamation mark%s (NLTK)" % (exclamations, "" if exclamations == 1 else "s"))
    if compound <= w["neg_compound_threshold"]:
        reasons.append("frustration: VADER negative tone, compound %.2f (NLTK)" % compound)

    return {
        "vader": {k: _r(vs[k]) for k in ("neg", "neu", "pos", "compound")},
        "frustration": _r(frustration),
        "urgency": _r(urgency),
        "urgency_hits": urgency_hits,
        "signals": {"caps_words": caps_words, "exclamations": exclamations},
        "reasons": reasons,
    }


def _band(score, bands):
    if score >= bands["critical"]:
        return "critical"
    if score >= bands["high"]:
        return "high"
    if score >= bands["medium"]:
        return "medium"
    return "low"


_ENTITY_REASON = {
    "money": "money amount mentioned (spaCy)",
    "order_id": "order number mentioned (spaCy)",
    "ticket_id": "ticket number mentioned (spaCy)",
    "date": "date or deadline mentioned (spaCy)",
}


def priority(nltk_block, entity_groups, lexicon):
    """Combine urgency + frustration (+ small entity boosts) into 0..100 and a band."""
    w = lexicon["weights"]
    u_pts = 100.0 * w["priority_urgency"] * nltk_block["urgency"]
    f_pts = 100.0 * w["priority_frustration"] * nltk_block["frustration"]
    reasons = list(nltk_block.get("reasons", []))
    reasons.append("urgency %.2f adds %.0f points (NLTK)" % (nltk_block["urgency"], u_pts))
    if f_pts >= 0.5:
        reasons.append("frustration %.2f adds %.0f points (NLTK)" % (nltk_block["frustration"], f_pts))
    total = u_pts + f_pts
    if entity_groups:
        groups = set(entity_groups)
        for g in ("money", "order_id", "ticket_id", "date"):
            boost = lexicon["entity_boosts"].get(g, 0)
            if g in groups and boost:
                total += boost
                reasons.append("%s: +%d points" % (_ENTITY_REASON[g], boost))
    score = int(max(0, min(100, round(total))))
    return {"priority_score": score, "band": _band(score, lexicon["bands"]), "reasons": reasons}


def analyze_message(text, lexicon, sia=None):
    """Browser entry point: clean, score, add top terms, prioritise (NLTK only)."""
    cleaned = clean_email(text)
    block = score_text(cleaned, lexicon, sia)
    block["top_terms"] = top_terms(cleaned, 5)
    return {"nltk": block, "priority": priority(block, None, lexicon)}
