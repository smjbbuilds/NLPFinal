"""spaCy analysis for Client Inbox Triage (build time only; spaCy is not in Pyodide).

Public API (see the triage-data-contract skill):
    load_nlp()            -> Language  (en_core_web_sm + EntityRuler before "ner")
    analyze_texts(texts)  -> list[dict] with entities / topics / requests / html

`texts` must already be cleaned with ``triage.text.clean_email``; entity offsets refer to
exactly the string that is passed in.

Design decisions
- Ruler spans: TICKET_ID keeps a leading "ticket" word for bare numbers ("ticket 55120"),
  ORDER_ID is trimmed to the id itself ("order 123-4567" -> "123-4567").
- MONEY spans include the currency symbol (ruler pattern, the model drops "$").
- Masked placeholders (<name>, <acc_num>, ...) never become entities or topics.
- Greetings / generic team names ("Dear Customer Support Team", "Support Team") are dropped.
- CARDINAL and ORDINAL are dropped (noise); other model labels map to group "other".
"""
from __future__ import annotations

import json
import re
import warnings
from collections import Counter
from pathlib import Path

import spacy
from spacy import displacy

ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_PATH = ROOT / "data" / "products.json"
TOPIC_MAP_PATH = ROOT / "data" / "topic_map.json"
COLORS_PATH = Path(__file__).resolve().parent / "spacy_colors.json"

MODEL = "en_core_web_sm"
MAX_TOPICS = 5
MAX_MAPPED = 3
MAX_REQUESTS = 3

LABEL_GROUP = {
    "PERSON": "person", "ORG": "company", "PRODUCT": "product",
    "DATE": "date", "TIME": "date", "MONEY": "money",
    "TICKET_ID": "ticket_id", "ORDER_ID": "order_id",
    "GPE": "place", "LOC": "place",
}
DROP_LABELS = {"CARDINAL", "ORDINAL"}
# Labels shown in the displaCy fragment: exactly the labels that have a real group.
HTML_LABELS = list(LABEL_GROUP)

PLACEHOLDER_RE = re.compile(r"<[a-z_]+>")
GREETING_WORDS = {"dear", "hi", "hello", "hey", "regards", "thanks", "sincerely", "best", "cheers", "greetings"}
GENERIC_ORG_WORDS = {"customer", "support", "service", "services", "team", "technical", "tech", "help",
                     "desk", "helpdesk", "the", "your", "our", "it", "department", "care", "sales", "all",
                     "staff", "manager", "name", "saas"}
ORDER_PREFIX_WORDS = {"order", "po", "number", "no", "no.", "id", "ref", "purchase", "."}
NOT_ORG = {"api", "emr", "iot", "hipaa", "gdpr", "saas", "pacs", "vpn", "crm", "ai", "sql", "php", "ssl", "cdn",
           "dns", "asap", "urgent", "fyi", "cancel", "help", "pdf", "csv", "ui", "ux", "seo", "roi", "kpi", "erp", "ssd", "hdd", "vr", "ram", "cpu", "gpu", "usb", "lan", "wan", "nas", "ssh", "ftp"}
SKIP_OBJECTS = {"detail", "information", "solution", "effort", "attempt", "challenge", "growth", "datum", "investment"}
SKIP_VERBS = {"face", "impact", "hinder", "cause", "meet", "provide", "enhance", "boost", "have", "be", "do", "hope", "appreciate", "thank", "write", "regard", "experience",
              "encounter", "like", "want", "see", "say", "mention", "let", "include", "consider", "make", "server", "draw"}

# Product names that are also everyday words: only count them when written capitalised.
AMBIGUOUS_PRODUCTS = {"box", "buffer", "notion", "outlook", "zoom", "windows", "sketch", "chrome", "safari",
                      "apache", "amazon", "drive", "teams", "looker", "discord", "heroku", "snowflake", "linux"}
# Words that make a PERSON/ORG/GPE guess a hardware or software product instead ("Wifi Router", "Ableton Live").
PRODUCT_HEAD_WORDS = {"router", "monitor", "mini", "headset", "keyboard", "mouse", "printer", "laptop", "studio",
                      "live", "switch", "camera", "pro", "drive", "card", "beta", "server", "cloud", "suite", "sd"}
# Common nouns/adjectives: a title-case phrase made of these is a topic or sentence fragment, not a company.
NOT_NAME_WORDS = {"users", "user", "customers", "digital", "strategies", "strategy", "campaigns", "campaign",
                  "management", "project", "projects", "problems", "problem", "products", "product", "medical",
                  "facility", "systems", "system", "healthcare", "loading", "times", "slow", "better", "features",
                  "scalability", "desktop", "computer", "info", "integrating", "synchronizing", "multiple",
                  "daily", "basis", "fail", "setback", "description", "during", "marketing", "online", "ad", "ads",
                  "data", "security", "network", "performance", "software", "hardware", "report", "analytics"}
DATE_FILLER = {"recent", "past", "few", "several", "hours", "hour", "minutes", "days", "day", "weeks", "week", "months",
               "month", "years", "daily", "weekly", "monthly", "hourly", "the", "a", "peak", "busy", "last"}
LEADING_NOISE = {"implementing", "integrating", "integrate", "info", "inquiry", "issues", "problems", "digital",
                 "better", "enhancing", "optimizing", "securing", "using", "about", "regarding"}
VERSION_RE = re.compile(r"^(?:r?\d{4}[ab]?|\d+[a-z]|v?\d+(?:\.\d+)+)$", re.I)

_CURRENCY = ["$", "€", "£"]


def _ticket_patterns() -> list[dict]:
    digits = {"TEXT": {"REGEX": r"^\d{3,8}$"}}
    pats = [
        [{"ORTH": "#"}, {"TEXT": {"REGEX": r"^\d{4,8}$"}}],
        [{"TEXT": {"REGEX": r"^(?i:tkt|tck|tic|inc|ticket|incident|req|sr)-?\d{3,8}$"}}],
        [{"TEXT": {"REGEX": r"^(?i:ticket|incident)#\d{3,8}$"}}],
    ]
    for word in ("ticket", "incident"):
        pats.append([{"LOWER": word}, {"LOWER": {"IN": ["number", "no", "id", "ref"]}, "OP": "?"},
                     {"ORTH": "#", "OP": "?"}, digits])
        pats.append([{"LOWER": word}, {"LOWER": "no"}, {"ORTH": "."}, {"ORTH": "#", "OP": "?"}, digits])
    return [{"label": "TICKET_ID", "pattern": p} for p in pats]


def _order_patterns() -> list[dict]:
    pats = [
        [{"TEXT": {"REGEX": r"^(?i:ord|order|po|inv|so)-\d{3,10}$"}}],
        [{"TEXT": {"REGEX": r"^(?i:po|ord|inv)#\d{3,10}$"}}],
        # "order 123-4567", "order #123-4567"
        [{"LOWER": {"IN": ["order", "po", "invoice"]}}, {"ORTH": "#", "OP": "?"},
         {"TEXT": {"REGEX": r"^\d{3}$"}}, {"ORTH": "-"}, {"TEXT": {"REGEX": r"^\d{4}$"}}],
        # bare "123-4567" (phone-like but 3-4 is our order shape)
        [{"TEXT": {"REGEX": r"^\d{3}$"}}, {"ORTH": "-"}, {"TEXT": {"REGEX": r"^\d{4}$"}}],
        # "order #5521", "order number 5521", "order no. 5521", "purchase order 5521"
        [{"LOWER": {"IN": ["order", "po"]}}, {"LOWER": {"IN": ["number", "no", "id", "ref"]}, "OP": "?"},
         {"ORTH": "#"}, {"TEXT": {"REGEX": r"^\d{3,10}$"}}],
        [{"LOWER": {"IN": ["order", "po"]}}, {"LOWER": {"IN": ["number", "id", "ref"]}},
         {"TEXT": {"REGEX": r"^\d{3,10}$"}}],
        [{"LOWER": {"IN": ["order", "po"]}}, {"LOWER": "no"}, {"ORTH": "."},
         {"ORTH": "#", "OP": "?"}, {"TEXT": {"REGEX": r"^\d{3,10}$"}}],
        # bare "order 55231" needs 5+ digits to avoid "order 100 licences"
        [{"LOWER": "order"}, {"TEXT": {"REGEX": r"^\d{5,10}$"}}],
    ]
    return [{"label": "ORDER_ID", "pattern": p} for p in pats]


def _money_date_patterns() -> list[dict]:
    num = {"LIKE_NUM": True}
    unit = {"LOWER": {"IN": ["k", "m", "mm", "million", "thousand", "bn"]}, "OP": "?"}
    return [
        {"label": "MONEY", "pattern": [{"ORTH": {"IN": _CURRENCY}}, num, unit]},
        {"label": "MONEY", "pattern": [{"TEXT": {"REGEX": r"^[$€£]\d[\d,.]*[kKmM]?$"}}]},
        {"label": "MONEY", "pattern": [{"ORTH": {"IN": _CURRENCY}}, {"TEXT": {"REGEX": r"^\d[\d,.]*[kKmM]$"}}]},
        {"label": "MONEY", "pattern": [{"LOWER": {"IN": ["usd", "eur", "gbp"]}}, num]},
        # one-token numeric dates the model misses: 12/01/2026, 03/14/26
        {"label": "DATE", "pattern": [{"TEXT": {"REGEX": r"^\d{1,2}[/.]\d{1,2}[/.]\d{2,4}$"}}]},
    ]


def _product_names() -> list[str]:
    data = json.loads(PRODUCTS_PATH.read_text(encoding="utf-8"))
    return sorted({p.strip() for p in data["products"] if p.strip()})


def load_nlp():
    """en_core_web_sm with an EntityRuler placed before ``ner`` (overwrite_ents=True)."""
    nlp = spacy.load(MODEL)
    ruler = nlp.add_pipe(
        "entity_ruler", before="ner",
        config={"phrase_matcher_attr": "LOWER", "overwrite_ents": True},
    )
    patterns = _ticket_patterns() + _order_patterns() + _money_date_patterns()
    patterns += [{"label": "PRODUCT", "pattern": name} for name in _product_names()]
    # select_pipes(enable=[]) avoids W012 (phrase patterns would otherwise run the full pipeline)
    with nlp.select_pipes(enable=[]):
        ruler.add_patterns(patterns)
    return nlp


# --------------------------------------------------------------------------- entities
_PRODUCT_LOOKUP = None


def _product_lookup() -> set[str]:
    global _PRODUCT_LOOKUP
    if _PRODUCT_LOOKUP is None:
        _PRODUCT_LOOKUP = {n.lower() for n in _product_names()}
    return _PRODUCT_LOOKUP


NAME_LABELS = {"PERSON", "ORG", "GPE", "LOC", "WORK_OF_ART", "LAW", "NORP", "FAC", "EVENT"}


def _clean_entities(doc) -> list:
    """Filter / trim / relabel ``doc.ents``: placeholders, greetings, generic ORGs, noisy labels.

    The small model tags products and sentence fragments as PERSON/ORG/GPE. We (1) trim leading
    gerunds and generic words, (2) relabel names that end in a hardware/software head word or that
    are in data/products.json as PRODUCT, (3) drop title-case fragments made of common nouns
    ("Digital Strategies", "Slow Loading Times"), version numbers tagged DATE ("19c") and
    duration words ("hours", "daily").
    """
    placeholder_spans = [m.span() for m in PLACEHOLDER_RE.finditer(doc.text)]
    products = _product_lookup()
    kept = []
    for ent in doc.ents:
        label = ent.label_
        if label in DROP_LABELS:
            continue
        if any(ent.start_char < e and s < ent.end_char for s, e in placeholder_spans):
            continue
        start = ent.start
        for t in doc[ent.start:ent.end]:                     # spans must not cross line breaks
            if "\n" in t.text:
                start = t.i + 1
        if start >= ent.end:
            continue
        if label in ("ORG", "PERSON", "PRODUCT", "GPE") and doc[start].lower_ in GREETING_WORDS:
            start += 1                                       # "Dear Customer Support Team"
        if label in NAME_LABELS:
            while start < ent.end - 1 and (doc[start].lower_ in LEADING_NOISE or doc[start].lower_ in GREETING_WORDS):
                start += 1                                   # "Implementing Redis" -> "Redis"
        end = ent.end
        if label in ("ORG", "PERSON", "GPE", "PRODUCT"):
            while end > start + 1 and doc[end - 1].pos_ in ("ADP", "DET", "CCONJ", "PUNCT", "PART", "SCONJ"):
                end -= 1                                      # "Medical Data on" -> "Medical Data"
            while start < end - 1 and doc[start].pos_ in ("DET", "PUNCT"):
                start += 1
            if label != "PRODUCT" and not any(t.pos_ == "PROPN" for t in doc[start:end]):
                continue                                      # "Facing", "Users", "Integrate"
        if start >= end:
            continue
        span = doc[start:end]
        words = [t.lower_ for t in span if t.is_alpha]
        text_l = span.text.lower().rstrip(".")

        if label in NAME_LABELS:
            if text_l in products or (words and words[-1] in PRODUCT_HEAD_WORDS and len(words) <= 4
                                      and label != "EVENT"):
                label = "PRODUCT"                            # "Mac Mini", "Wifi Router", "Ableton Live"
            elif label != "LAW" and words and (
                    sum(w in NOT_NAME_WORDS for w in words) * 2 >= len(words)
                    or text_l in NOT_ORG
                    or (label == "WORK_OF_ART" and len(words) >= 4)):
                continue                                      # "Users", "Digital Strategies"
            elif label in ("PERSON", "ORG") and words and all(
                    w in GENERIC_ORG_WORDS or w in GREETING_WORDS for w in words):
                continue
            elif text_l in {"your name", "name", "sir", "madam"}:
                continue
            elif label in ("WORK_OF_ART", "NORP", "FAC", "EVENT"):
                continue                                      # model guesses on short tech terms ("VR")
        if label == "PRODUCT" and span.text.islower() and text_l in AMBIGUOUS_PRODUCTS:
            continue                                         # lower-case "zoom", "box", "notion"
        if label in ("DATE", "TIME"):
            prev = doc[start - 1] if start > 0 else None
            if len(span) == 1 and VERSION_RE.match(span.text) and prev is not None and prev.pos_ in ("PROPN", "NOUN"):
                continue                                      # "Oracle Database 19c", "Office 2021"
            nxt = doc[end] if end < len(doc) else None
            if len(span) == 1 and nxt is not None and nxt.is_title and nxt.pos_ == "PROPN" and not nxt.is_sent_start:
                continue                                      # "Monday Digital Marketing" is not a day
            if words and all(w in DATE_FILLER for w in words) and not any(t.like_num for t in span):
                continue                                      # "hours", "daily", "recent days"
        if label == "ORDER_ID":                              # keep only the id
            while start < end - 1 and doc[start].lower_ in ORDER_PREFIX_WORDS:
                start += 1
            span = doc[start:end]
        if label == "TICKET_ID":                             # "ticket #77310" -> "#77310"
            for i in range(start, end):
                if doc[i].text == "#":
                    start = i
                    break
            span = doc[start:end]
        # title-case subject lines are often tagged ORG ("Digital Strategy Campaign Unsuccessful")
        if label in ("ORG", "PERSON") and span.end_char <= (doc.text.find("\n") if "\n" in doc.text else 0) \
                and len(span) >= 2 and any(w in _topic_words() for w in words):
            continue
        kept.append(spacy.tokens.Span(doc, span.start, span.end, label=label))
    return spacy.util.filter_spans(kept)


def _entity_dicts(ents) -> list[dict]:
    out = []
    for e in ents:
        group = LABEL_GROUP.get(e.label_, "other")
        text, end = e.text, e.end_char
        if e.label_ in ("ORG", "PERSON") and text.endswith(".") and len(text) > 2:
            text, end = text[:-1], end - 1                    # "Fabrikam Inc." at sentence end
        out.append({"text": text, "label": e.label_, "group": group,
                    "start": e.start_char, "end": end})
    return out


# --------------------------------------------------------------------------- topics
_TOPIC_MAP = None


def _topic_map() -> dict:
    global _TOPIC_MAP
    if _TOPIC_MAP is None:
        raw = json.loads(TOPIC_MAP_PATH.read_text(encoding="utf-8"))
        _TOPIC_MAP = {
            "topics": [(t["topic"], set(t["keywords"]), t.get("doc_phrases", [])) for t in raw["topics"]],
            "generic": set(raw["generic"]),
        }
    return _TOPIC_MAP


_TOPIC_WORDS = None


def _topic_words() -> set[str]:
    global _TOPIC_WORDS
    if _TOPIC_WORDS is None:
        tm = _topic_map()
        _TOPIC_WORDS = set(tm["generic"]) | {k for _, kws, _ in tm["topics"] for k in kws}
    return _TOPIC_WORDS


def _normalize(words: list[str]) -> str | None:
    """Return a canonical topic from the map, or None when no keyword matches."""
    phrase = " ".join(words)
    wordset = set(words)
    for topic, keywords, _ in _topic_map()["topics"]:
        for kw in keywords:
            if (" " in kw and kw in phrase) or kw in wordset:
                return topic
    return None


def _topics(doc, ent_tokens: set[int]) -> list[str]:
    """Ranked issue topics.

    Mapped topics (data/topic_map.json) are scored by evidence: every noun-chunk hit counts 1,
    hits in the subject line count 3, hits found only via ``doc_phrases`` count 1. Only the best
    MAX_MAPPED are kept, so a long ticket that mentions "device" once does not also get "hardware
    issue". Unmapped phrases are only a fallback for tickets with fewer than 2 mapped topics, and
    must be a multi-word noun phrase or repeated (single vague nouns like "variety" are noise).
    """
    tm = _topic_map()
    generic = tm["generic"]
    placeholder_chars = {i for m in PLACEHOLDER_RE.finditer(doc.text) for i in range(*m.span())}
    subject_end = doc.text.find("\n") if "\n" in doc.text else 0
    mapped_score: Counter = Counter()
    free_score: Counter = Counter()
    first: dict[str, int] = {}

    for chunk in doc.noun_chunks:
        words = []
        for t in chunk:
            if "\n" in doc.text[min(t.idx, chunk.root.idx):max(t.idx, chunk.root.idx)]:
                continue                                    # chunk runs across a line break (subject + greeting)
            if t.i in ent_tokens or t.is_stop or t.is_punct or t.like_num or t.pos_ not in ("NOUN", "PROPN", "VERB", "ADJ"):
                continue
            if t.pos_ in ("VERB", "ADJ") and t.dep_ != "compound" and t.dep_ != "amod":
                continue
            if t.idx in placeholder_chars or len(t.lemma_) < 2:
                continue
            if t.pos_ == "ADJ" and t.i != chunk.root.i:
                continue                                    # keep nouns + compound modifiers only
            words.append("data" if t.lemma_.lower() == "datum" else t.lemma_.lower())
        words = words[-3:]
        if not words or all(w in generic for w in words):
            continue
        weight = 3 if chunk.start_char < subject_end else 1
        mapped = _normalize(words)
        if mapped:
            mapped_score[mapped] += weight
            first.setdefault(mapped, chunk.start)
            continue
        words = [w for w in words if w not in generic] or words
        if chunk.root.pos_ != "NOUN":                       # unmapped proper names are not issues
            continue
        phrase = " ".join(words)
        free_score[phrase] += weight
        first.setdefault(phrase, chunk.start)

    lemma_text = " ".join(t.lemma_.lower() for t in doc if not t.is_punct)
    for topic, _, phrases in tm["topics"]:
        for ph in phrases:
            if topic not in mapped_score and re.search(r"\b" + re.escape(ph) + r"\b", lemma_text):
                mapped_score[topic] = 1
                first[topic] = len(doc)                    # doc-level hits rank after chunk hits

    ranked = sorted(mapped_score, key=lambda k: (-mapped_score[k], first[k], k))[:MAX_MAPPED]
    if len(ranked) < 2:
        fallback = [p for p in free_score if " " in p or free_score[p] >= 2]
        fallback.sort(key=lambda k: (-free_score[k], first[k], k))
        ranked += fallback[: 3 - len(ranked)]
    return ranked


# --------------------------------------------------------------------------- requests
def _requests(doc) -> list[dict]:
    out, seen = [], set()
    for tok in doc:
        if tok.dep_ != "dobj" or tok.head.pos_ != "VERB" or tok.pos_ == "PRON":
            continue
        verb = tok.head
        if verb.lemma_.lower() in SKIP_VERBS:
            continue
        prt = [c.lemma_.lower() for c in verb.children if c.dep_ == "prt"]
        # a negation on the verb, or on its auxiliary ("can't reset" -> neg is a child of the verb)
        negated = any(c.dep_ == "neg" for c in verb.children)
        key = (" ".join([verb.lemma_.lower()] + prt), tok.lemma_.lower())
        if tok.lemma_.lower() in SKIP_OBJECTS:
            continue
        if key in seen or not tok.lemma_.strip() or PLACEHOLDER_RE.search(tok.text):
            continue
        seen.add(key)
        out.append({"verb": key[0], "object": key[1], "negated": negated})
        if len(out) >= MAX_REQUESTS:
            break
    return out


# --------------------------------------------------------------------------- html
_COLORS = None


def _colors() -> dict:
    global _COLORS
    if _COLORS is None:
        _COLORS = json.loads(COLORS_PATH.read_text(encoding="utf-8"))["colors"]
    return _COLORS


def analyze_texts(texts, nlp=None, batch_size: int = 64) -> list[dict]:
    """Analyse already-cleaned texts. Returns one dict per text, in order."""
    nlp = nlp or _default_nlp()
    results = []
    for doc in nlp.pipe(list(texts), batch_size=batch_size):
        ents = _clean_entities(doc)
        doc.set_ents(ents)                      # drop filtered entities from the displaCy render too
        ent_tokens = {t.i for e in ents for t in e}
        with warnings.catch_warnings():                 # W006: no entities to visualize
            warnings.simplefilter("ignore")
            html = displacy.render(doc, style="ent", page=False, jupyter=False,
                                   options={"ents": HTML_LABELS, "colors": _colors()})
        results.append({
            "entities": _entity_dicts(ents),
            "topics": _topics(doc, ent_tokens),
            "requests": _requests(doc),
            "html": html,
        })
    return results


_NLP = None


def _default_nlp():
    global _NLP
    if _NLP is None:
        _NLP = load_nlp()
    return _NLP
