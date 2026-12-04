"""Build the committed ``nltk_data/`` folder (stopwords, VADER lexicon, English punkt_tab).

Usage: python scripts/fetch_nltk_data.py [--force]

Downloads the official packages from the nltk_data repo on GitHub, trims stopwords and
punkt_tab to English, and keeps vader_lexicon.zip zipped exactly as NLTK expects.
"""
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/"
OUT = Path(__file__).resolve().parent.parent / "nltk_data"


def fetch(rel):
    with urllib.request.urlopen(BASE + rel, timeout=120) as r:
        return r.read()


def rezip(data, keep, dest):
    """Write a new zip at dest containing only members for which keep(name) is true."""
    src = zipfile.ZipFile(io.BytesIO(data))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as out:
        for info in sorted(src.infolist(), key=lambda i: i.filename):
            if keep(info.filename) and not info.is_dir():
                out.writestr(zipfile.ZipInfo(info.filename, (1980, 1, 1, 0, 0, 0)),
                             src.read(info), zipfile.ZIP_DEFLATED)


def main():
    force = "--force" in sys.argv
    jobs = {
        "corpora/stopwords.zip": lambda n: n.startswith("stopwords/english") or n == "stopwords/README",
        "sentiment/vader_lexicon.zip": lambda n: True,
        "tokenizers/punkt_tab.zip": lambda n: n.startswith("punkt_tab/english/"),
    }
    for rel, keep in jobs.items():
        dest = OUT / rel
        if dest.exists() and not force:
            print("exists", dest)
            continue
        print("fetching", rel)
        rezip(fetch(rel), keep, dest)
        print("wrote", dest, dest.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
