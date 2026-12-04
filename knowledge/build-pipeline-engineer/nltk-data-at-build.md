# NLTK data at build time (non-interactive, project-local)

Source (fetched 2026-12-04):
- https://www.nltk.org/data.html
- https://docs.netlify.com/build/configure-builds/file-based-configuration/ (toml values are not env-expanded; build command runs in Bash)

## What the docs say

- NLTK data (corpora, models, lexicons) is separate from the `nltk` pip package. Full list: https://www.nltk.org/nltk_data/
- Collections: `all`, `book`, `all-corpora`, or individual package ids.
- **Command line**: `python -m nltk.downloader all`; use `-d` "to specify a different location (but if you do this, be sure to set the `NLTK_DATA` environment variable accordingly)".
- Default search/creation: an existing `nltk_data` dir, else a central location (admin) or the user's filespace. Recommended system dirs: `/usr/share/nltk_data` (Unix), `/usr/local/share/nltk_data` (Mac), `C:\nltk_data` (Windows).
- **Manual install**: create `nltk_data/` with subfolders (`corpora`, `tokenizers`, `sentiment`, `taggers`, `models`, `stemmers`, ...), download zips from https://www.nltk.org/nltk_data/ and unzip, e.g. `brown.zip` -> `nltk_data/corpora/brown`. Then set `NLTK_DATA` to the top-level folder.
- Proxy: `nltk.set_proxy('http://proxy.example.com:3128', ('USER','PASS'))` before `nltk.download()`.
- `nltk.download()` with no args opens an interactive GUI - never call it in a build.

## Two options for this project

### A. Vendored (preferred - same files as the browser)

The browser (Pyodide) needs the same zips served from `/nltk_data/`, so commit them under `vendor/nltk_data/` and point the build at that folder. No network at build, identical data in build and browser.

```bash
# run once locally (not in the Netlify build)
python -m nltk.downloader -d vendor/nltk_data vader_lexicon stopwords punkt_tab
```
Exact package ids depend on the NLTK version (newer NLTK tokenizers look for `punkt_tab`; the `LookupError` message names the missing resource and path - trust it).

### B. Download during the Netlify build

```toml
[build]
  command = "export NLTK_DATA=\"$PWD/.nltk_data\" && python -m nltk.downloader -d \"$NLTK_DATA\" vader_lexicon stopwords punkt_tab && python scripts/build_site.py"
```
Adds a network fetch every build (to NLTK's GitHub-hosted index) and is not cached unless the dir is in Netlify's cache.

## Make the script independent of the environment

`NLTK_DATA` in `netlify.toml` would be a literal string (no `$PWD` expansion). So also set the path in code, using `nltk.data.path` (a list searched in order):

```python
from pathlib import Path
import nltk

ROOT = Path(__file__).resolve().parent.parent
NLTK_DIR = ROOT / "vendor" / "nltk_data"
nltk.data.path.insert(0, str(NLTK_DIR))

def require(resource: str) -> None:
    try:
        nltk.data.find(resource)        # e.g. "sentiment/vader_lexicon.zip"
    except LookupError as e:
        raise SystemExit(f"NLTK resource missing: {resource}\n{e}")

# resource paths are examples - copy the exact path from a LookupError if one differs
for r in ("sentiment/vader_lexicon.zip", "corpora/stopwords", "tokenizers/punkt_tab"):
    require(r)
```
Fail fast at startup with a clear message instead of deep inside scoring.

## Gotchas

- `-d DIR` without `NLTK_DATA`/`nltk.data.path` -> downloads succeed but lookups fail.
- Don't download `all` (huge, slow, risks the 15-minute build budget).
- Keep `nltk` pinned to the version Pyodide ships (docs/04: 3.9.4) so tokenizer/VADER behaviour matches the browser.
- If data changes, bump the served path (`/nltk_data/v2/`) because the recipe caches `/nltk_data/*` as immutable.
