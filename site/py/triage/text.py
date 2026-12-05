"""Email cleaning and tokenizing (NLTK). Pure Python + nltk + stdlib.

Rule: VADER runs on raw (cleaned, not stopword-filtered) text; stopwords are removed
only for counting (content_tokens).
"""
import re

from nltk.tokenize import TweetTokenizer

_TOKENIZER = TweetTokenizer(preserve_case=False, reduce_len=True)

EMAIL_STOPWORDS = frozenset(
    "hi hello hey dear thanks thank thx regards best cheers please team kind sincerely sent "
    "iphone re fw fwd customer support agency would could like also well need needs "
    "require required issue issues request writing write reaching reach contact hope "
    "message assist assistance help know let us get got one two "
    "appreciate appreciated appreciation greatly kindly provide provided providing information details "
    "detailed look looking forward hearing back soon promptly prompt response respond matter might may "
    "despite efforts resolve resolved recent recently regarding concerns experiencing time further "
    "additional guidance advice due problem problems various across particularly informed closely "
    "currently seeking interested enhance still resolving encountered additionally concern potential".split()
)

_QUOTE_HEADER = re.compile(
    r"^\s*(on .{5,200}? wrote:?\s*$|-{2,}\s*original message\s*-{2,}|-{2,}\s*forwarded message\s*-{2,}|"
    r"_{5,}\s*$|from:\s.+|sent:\s.+\d{4}.*|begin forwarded message:?)",
    re.IGNORECASE,
)
_SIGNOFF = re.compile(
    r"^\s*(best regards|kind regards|warm regards|regards|best wishes|sincerely|yours sincerely|"
    r"yours faithfully|thanks|thank you|many thanks|thanks in advance|cheers|best|cordially)\s*[,.!]?\s*$",
    re.IGNORECASE,
)
_SENT_FROM = re.compile(r"^\s*(sent from my .+|get outlook for .+|sent via .+)$", re.IGNORECASE)
_SIG_DELIM = re.compile(r"^\s*(--|__|—)\s*$")
_BLANKS = re.compile(r"\n{3,}")
_TRAIL_WS = re.compile(r"[ \t]+\n")


def clean_email(text):
    """Remove quoted replies, signatures and sign-offs; normalise whitespace.

    Idempotent. The sign-off line ("Best regards,") and everything after it is dropped
    only when real content precedes it.
    """
    if not text:
        return ""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    kept = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(">"):
            continue  # quoted reply line
        if kept and any(k.strip() for k in kept):
            if (_QUOTE_HEADER.match(line) or _SIGNOFF.match(line) or _SENT_FROM.match(line)
                    or _SIG_DELIM.match(line)):
                break
        elif _SENT_FROM.match(line):
            continue
        kept.append(line.rstrip())
    out = "\n".join(kept)
    out = _TRAIL_WS.sub("\n", out)
    out = _BLANKS.sub("\n\n", out)
    return out.strip()


def tokenize(text):
    """TweetTokenizer, lower-cased (emoticons kept), reduce_len=True."""
    return _TOKENIZER.tokenize(text or "")


_STOP = None


def _stopwords():
    global _STOP
    if _STOP is None:
        from nltk.corpus import stopwords

        _STOP = frozenset(stopwords.words("english")) | EMAIL_STOPWORDS
    return _STOP


def content_tokens(text):
    """Alphabetic tokens of length > 2 with English + email stopwords removed."""
    stop = _stopwords()
    return [t for t in tokenize(text) if t.isalpha() and len(t) > 2 and t not in stop]


def top_terms(text, n=5):
    """Most frequent content tokens of one message (ties: first occurrence wins)."""
    counts = {}
    for t in content_tokens(text):
        counts[t] = counts.get(t, 0) + 1
    order = {t: i for i, t in enumerate(counts)}
    ranked = sorted(counts, key=lambda t: (-counts[t], order[t]))
    return ranked[:n]
