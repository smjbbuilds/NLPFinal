# Tested recipes for Client Inbox Triage (clean, tokenize, stopwords, VADER, urgency, terms, phrases)

Source:
- Built from the other notes in this folder (official pages are listed there).
- Executed on 2026-12-04 with NLTK **3.10.4** (PyPI latest, CPython 3.13) and NLTK **3.9.4** (the version Pyodide 314.0.8 bundles).
- Data: `punkt_tab`, `stopwords`, `vader_lexicon`, installed with `python -m nltk.downloader -d DIR ...`.

Both versions gave **identical output**, both with the full data dir and with an English-only bundle (193 KB zip): `punkt_tab/english`, `stopwords/english`, `sentiment/vader_lexicon.zip`.

The code works unchanged in Pyodide once `/nltk_data` has been unpacked there (see pyodide-notes.md).

## Code
```python
import os, re
import nltk
DATA_DIR = os.environ.get("TRIAGE_NLTK_DATA", "/nltk_data")      # build: repo path; Pyodide: /nltk_data
if DATA_DIR not in nltk.data.path:
    nltk.data.path.insert(0, DATA_DIR)
from nltk.collocations import BigramCollocationFinder
from nltk.corpus import stopwords
from nltk.metrics import BigramAssocMeasures
from nltk.probability import FreqDist
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import RegexpTokenizer, sent_tokenize

# 1. clean: cut quoted reply / forwarded header / "Sent from", drop "> " lines, cut at sign-off, strip URLs+emails
QUOTE_HEADER = re.compile(r"^\s*(On .+wrote:|-{2,}\s*Original Message\s*-{2,}|From:\s.+|Sent from my \w+)",
                          re.IGNORECASE | re.MULTILINE)
SIG_DELIM = re.compile(r"^\s*(--\s*|__+|Best,?|Thanks,?|Regards,?|Cheers,?|Sincerely,?)\s*$",
                       re.IGNORECASE | re.MULTILINE)
URL, EMAIL = re.compile(r"https?://\S+"), re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")

def clean_email(body: str) -> str:
    if m := QUOTE_HEADER.search(body): body = body[:m.start()]
    body = "\n".join(l for l in body.splitlines() if not l.lstrip().startswith(">"))
    if m := SIG_DELIM.search(body): body = body[:m.start()]
    body = EMAIL.sub(" ", URL.sub(" ", body))
    return re.sub(r"[ \t]+", " ", body).strip()

# 2-3. tokenize + stopwords (for counting only)
DOMAIN_STOP = {"hi","hello","team","please","thanks","thank","regards","would","could","also","get","us","ticket","email"}
STOP = set(stopwords.words("english")) | DOMAIN_STOP
WORD = RegexpTokenizer(r"[a-z][a-z0-9'-]*")
def content_tokens(text):
    return [t for t in WORD.tokenize(text.lower()) if t not in STOP and len(t) > 2]

# 4. VADER on cleaned text WITH stopwords/caps/punctuation; also worst sentence
SIA = SentimentIntensityAnalyzer()
def sentiment(text):
    s = SIA.polarity_scores(text)
    per = [SIA.polarity_scores(x)["compound"] for x in sent_tokenize(text)]
    s["min_sentence"] = min(per) if per else 0.0
    s["label"] = "negative" if s["compound"] <= -0.05 else "positive" if s["compound"] >= 0.05 else "neutral"
    return s

# 5. urgency: keyword/phrase hits + CAPS words + "!" (each capped)
URGENT_TERMS = ["urgent","asap","immediately","critical","outage","down","escalate","deadline","refund",
                "cancel","lawyer","today","right now","as soon as possible","not working","still broken"]
URGENT_RE = re.compile(r"\b(" + "|".join(map(re.escape, URGENT_TERMS)) + r")\b", re.IGNORECASE)
def urgency(text):
    hits = [m.group(0).lower() for m in URGENT_RE.finditer(text)]
    caps, bangs = len(re.findall(r"\b[A-Z]{3,}\b", text)), text.count("!")
    return {"hits": hits, "caps_words": caps, "exclamations": bangs,
            "score": 2 * len(hits) + min(caps, 3) + min(bangs, 3)}

# 6. top terms across a set of emails
def top_terms(texts, n=8):
    return FreqDist(t for x in texts for t in content_tokens(x)).most_common(n)

# 7. top bigram phrases: full stream + None sentinel between emails, filter AFTER building
def top_bigrams(texts, n=5, min_freq=2):
    words = []
    for x in texts:
        words += WORD.tokenize(x.lower()) + [None]
    f = BigramCollocationFinder.from_words(words)
    f.apply_word_filter(lambda w: w is None or w in STOP or len(w) < 3)
    f.apply_freq_filter(min_freq)
    return f.nbest(BigramAssocMeasures.likelihood_ratio, n)
```

## Test inputs (3 made-up emails, summarized)
1. Angry follow-up. "This is the THIRD time I'm writing about this. Our dashboard login is still broken and nobody has replied!!! We have a client demo today and I need this fixed ASAP. Honestly this is unacceptable." It is followed by "Thanks,", a signature, and an "On Mon, ... wrote:" quoted reply with `> ` lines.
2. Calm request. "Quick question: can you add two more seats to our plan next month? No rush at all. The new reporting page looks great, nice work." It is followed by "Best,", a `--` signature and a URL.
3. Polite but escalating. "The export job failed again overnight and the dashboard login is still broken for half the team. Thanks for the update, but it still does not work. If the dashboard login is not fixed by Friday we will have to cancel and ask for a refund." It is followed by "Sent from my iPhone".

## Real output (identical on 3.10.4 and 3.9.4)
```
=== email 1 ===
clean: "Hi team,\n\nThis is the THIRD time I'm writing about this. Our dashboard login is still broken\nand nobody has replied!!! We have a client demo today and I need this fixed ASAP.\nHonestly this is unacceptable."
sents: 4 | words: ['Hi', 'team', ',', 'This', 'is', 'the', 'THIRD', 'time']
content: ['third', 'time', 'writing', 'dashboard', 'login', 'still', 'broken', 'nobody', 'replied', 'client']
vader: {'neg': 0.166, 'neu': 0.762, 'pos': 0.071, 'compound': -0.6093, 'min_sentence': -0.6093, 'label': 'negative'}
urgency: {'hits': ['still broken', 'today', 'asap'], 'caps_words': 2, 'exclamations': 3, 'score': 11}
=== email 2 ===
clean: 'Hello,\n\nQuick question: can you add two more seats to our plan next month? No rush at all.\nThe new reporting page looks great, nice work.'
vader: {'neg': 0.069, 'neu': 0.717, 'pos': 0.215, 'compound': 0.6908, 'min_sentence': -0.296, 'label': 'positive'}
urgency: {'hits': [], 'caps_words': 0, 'exclamations': 0, 'score': 0}
=== email 3 ===
clean: 'Hi,\n\nThe export job failed again overnight and the dashboard login is still broken for\nhalf the team. Thanks for the update, but it still does not work. If the dashboard login\nis not fixed by Friday we will have to cancel and ask for a refund.'
vader: {'neg': 0.132, 'neu': 0.829, 'pos': 0.038, 'compound': -0.5789, 'min_sentence': -0.7506, 'label': 'negative'}
urgency: {'hits': ['still broken', 'cancel', 'refund'], 'caps_words': 0, 'exclamations': 0, 'score': 6}

top terms: [('dashboard', 3), ('login', 3), ('still', 3), ('broken', 2), ('fixed', 2), ('work', 2), ('third', 1), ('time', 1)]
top bigrams: [('dashboard', 'login'), ('still', 'broken')]
```

## Gotchas
- **"No rush at all" is a negative sentence** (min_sentence -0.296) because "no" is a negator. Use whole-text `compound` for the label and `min_sentence` only as an extra frustration signal.
- **"Thanks, but it still does not work" alone scores +0.24** (see vader.md). Here the email still came out negative because of "failed", "broken" and "cancel". Never rely on VADER alone; combine it with the urgency score.
- "Hi team," survives cleaning. That is harmless for VADER, and the domain stopwords drop it from the counts.
- The signature regex cuts at the **first** line that is exactly "Thanks," or "Best,". A body line that is only "Thanks," cuts everything after it, so keep the pattern anchored to whole lines (`^...$`). Test on real samples.
- Count `caps_words` on the cleaned text. Signatures often contain acronyms such as "CEO | ACME".
- Build `STOP`, `SIA` and the regexes once at module level, both in the build script and in the Pyodide worker.
- Keep the data loader identical in both environments: `nltk.data.path.insert(0, DATA_DIR)`, and ship `vader_lexicon.zip` zipped.
