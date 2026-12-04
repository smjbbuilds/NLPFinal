# NLTK data: downloads, nltk.data.path, build-time installs, punkt -> punkt_tab

Source (fetched 2026-12-04):
- https://www.nltk.org/data.html
- https://www.nltk.org/install.html
- https://www.nltk.org/news.html
- https://pypi.org/project/nltk/ (read as https://pypi.org/pypi/nltk/json)
- https://raw.githubusercontent.com/nltk/nltk/develop/ChangeLog
- https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/index.xml

GitHub release pages could not be read: the `gh api` call returned 403 because this repo isn't enabled for the session. The ChangeLog file was used instead. Outputs marked "(tested)" come from NLTK 3.10.4 on 2026-12-04.

## Versions (as of 2026-12-04)
- PyPI latest: **nltk 3.10.4**, released 2026-10-21. `requires_python >=3.10`; the classifiers list 3.10 through 3.14.
- The ChangeLog mentions an unreleased 3.10.5 that adds Python 3.15.
- install.html still says "Python versions 3.9, 3.10, 3.11, 3.12 or 3.13". It is out of date; trust PyPI.
- news.html stops at 3.9.2 (Oct 2025). The ChangeLog covers 3.9.3 through 3.10.4.
- Pyodide stable (314.0.8) bundles **nltk 3.9.4**. See pyodide-notes.md.

## Packages this app needs
| id | subdir | zipped | URL |
|---|---|---|---|
| `punkt_tab` | tokenizers | 4,319,076 B | https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/tokenizers/punkt_tab.zip |
| `stopwords` | corpora | 37,733 B | https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/stopwords.zip |
| `vader_lexicon` | sentiment | 90,486 B (`unzip="0"`) | https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/sentiment/vader_lexicon.zip |

index.xml also publishes `sha256_checksum` values (for example punkt_tab `e57f6418...0e0106`). data.html's manual-install pattern is: unzip `packages/<subdir>/<id>.zip` into `nltk_data/<subdir>/<id>`.

## Downloading
```python
import nltk
nltk.download(info_or_id=None, download_dir=None, quiet=False, force=False,
              prefix='[nltk_data] ', halt_on_error=True, raise_on_error=False,
              print_error_to=sys.stderr, hf=False, extract=None)      # signature from 3.10.4 (tested)
nltk.download(['punkt_tab', 'stopwords', 'vader_lexicon'], download_dir='nltk_data', quiet=True, raise_on_error=True)
```
Command line, per data.html. `-d` sets the target directory; data.html adds "be sure to set the NLTK_DATA environment variable accordingly".
```bash
python -m nltk.downloader -d ./nltk_data punkt_tab stopwords vader_lexicon
```
Result (tested): `tokenizers/punkt_tab/<lang>/{abbrev_types.txt,collocations.tab,ortho_context.tab,sent_starters.txt}`, `corpora/stopwords/<lang>`, `sentiment/vader_lexicon/vader_lexicon.txt`. Each package's `.zip` is also kept next to its folder, with mode 0600.

## Where NLTK looks
- `nltk.data.path` is a list searched in order. `NLTK_DATA` (env var) entries come first, then `~/nltk_data`, then `<sys.prefix>/nltk_data`, `<sys.prefix>/share/nltk_data`, `<sys.prefix>/lib/nltk_data`, and finally `/usr/share`, `/usr/local/share`, `/usr/lib` and `/usr/local/lib` `/nltk_data` (tested LookupError listing).
- Add a directory in code with `nltk.data.path.insert(0, "/abs/path/nltk_data")`, before the first resource is used.
- Check for a resource with `nltk.data.find('tokenizers/punkt_tab/english/')`, which raises `LookupError` when it is missing.

## punkt -> punkt_tab (security change)
- news.html, 3.9 (Aug 2024): "Avoid need for pickled models, resolves security vulnerability CVE-2024-39705".
- ChangeLog, 3.9: "Fix security vulnerability CVE-2024-39705 (breaking change)" and "Replace pickled models (punkt, chunker, taggers) by new pickle-free '_tab' packages".
- The ChangeLog has no separate 3.8.2 section. Its 3.8.2 contributor list sits under the 3.9 entry. 3.9.1 fixed WordNet loading.
- Effect: `sent_tokenize` and `word_tokenize` load `tokenizers/punkt_tab/<lang>/`. With only the old `punkt` installed you get `LookupError: Resource 'punkt_tab' not found` (tested).
- In 3.10.4, asking for `punkt` also downloads `punkt_tab` (PR #3505). The unreleased 3.10.5 will make loading retired pickles raise `ValueError`.

## 3.10.x security sandbox (affects builds)
- **Proxied downloads are refused.** Behind an HTTPS proxy you get `Security Violation [pathsec.urlopen]: refusing a proxied fetch ...` (tested). Opt in with `NLTK_ALLOW_PROXIED_URLOPEN=1` (or `nltk.pathsec.ALLOW_PROXIED_FETCH = True`), and only when the proxy is trusted.
- **Writable data directories are skipped.** If a data root can be written by another account (for example after `chmod 777`), you get `RuntimeWarning: NLTK will not read data from ... chmod go-w` and then a `LookupError` (tested). The ChangeLog adds that "/tmp is not a data root". A private subdirectory worked in testing.
- Downloaded archives are 0600. `extract=True` / `--extract` controls whether the archive is unpacked.

## Build-time recipe (Netlify, no servers)
```bash
pip install "nltk==3.10.4"        # pin; Pyodide side is 3.9.4
python -m nltk.downloader -d "$PWD/build/nltk_data" punkt_tab stopwords vader_lexicon
export NLTK_DATA="$PWD/build/nltk_data"
python scripts/build_scores.py
```
Alternatively, commit a trimmed `nltk_data/` folder so the build never needs the network: `tokenizers/punkt_tab/english/`, `corpora/stopwords/english` and `sentiment/vader_lexicon.zip`. **Keep the VADER zip.** The default lexicon path points inside it, and the unzipped folder alone raises `LookupError` (tested). The same folder, zipped (193 KB), is the Pyodide bundle.

## Gotchas
- `nltk.download()` **returns False and does not raise** on failure (tested). In CI, pass `raise_on_error=True`, or call `nltk.data.find(...)` afterwards.
- The CLI asks "Retry? [n/y/e]" on errors and crashes with `EOFError` when there is no TTY (tested). Treat any non-zero exit as a failure.
- The full `punkt_tab` is about 10.9 MB unzipped across 19 languages. For the browser, ship only `punkt_tab/english/` (and its README). Unzipped sizes on disk (tested): `punkt_tab/english` about 248 KB, `stopwords` about 172 KB, `vader_lexicon` about 428 KB.
- Keep the data folder in the browser bundle **outside** any path that is world-writable in the build container (3.10 sandbox).
- `NLTK_DATA` must be set before Python starts, or use `nltk.data.path.insert`. Setting `os.environ` after `import nltk` has no effect (tested).
