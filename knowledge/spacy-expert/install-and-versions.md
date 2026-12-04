# Installing spaCy, current versions, Python support, and why spaCy runs at build time (Pyodide status)

Source:
- https://pypi.org/project/spacy/ (data read from https://pypi.org/pypi/spacy/json on 2026-12-04)
- https://spacy.io/usage#installation (official source `website/docs/usage/index.mdx`; spacy.io itself was blocked by the sandbox proxy)
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html (scraped via Firecrawl on 2026-12-04; page version "314.0.8")
- https://raw.githubusercontent.com/explosion/spacy-models/master/compatibility.json
- Local check: `pip install spacy` in a fresh Python 3.13.18 venv, 2026-12-04

## Current version (2026-12-04)
| Item | Value |
|---|---|
| Latest spaCy on PyPI | **3.8.18** (uploaded 2026-10-26); `pip install spacy` installed 3.8.18 |
| 3.8.20 | exists on PyPI but **all files are yanked** (uploaded 2026-11-21); pip skips it. explosion/spaCy master `about.py` already says 3.8.20 |
| Requires-Python | `>=3.10,<3.16` |
| Python classifiers / wheels | 3.10, 3.11, 3.12, 3.13, 3.14, 3.15 (cp310-cp315 wheels + sdist) |
| Matching model | en_core_web_sm **3.8.0** (compatibility.json: spaCy 3.8 maps to ["3.8.0"]) |
| Key deps (3.8.18 metadata) | thinc>=8.3.12,<8.4.0, cymem, preshed, murmurhash, blis (via thinc), srsly, pydantic>=2,<3, numpy>=1.19, typer, weasel, confection |

The spacy.io install page still says "**64-bit CPython 3.7+**". That text is stale; PyPI metadata (3.10 to 3.15) is the authority.

## Install
```bash
python -m venv .venv && source .venv/bin/activate
pip install -U pip setuptools wheel
pip install -U spacy                       # or: conda install -c conda-forge spacy
python -m spacy download en_core_web_sm    # interactive / dev convenience
python -m spacy validate                   # checks installed models against the spaCy version
```
Extras: `spacy[lookups]` (spacy-lookups-data), `spacy[transformers]`, `spacy[cuda...]`, `spacy[apple]`, `spacy[ja]`, `spacy[ko]`, `spacy[th]`. None are needed for this project.

Pinned `requirements.txt` for the build (the docs recommend direct wheel URLs over `spacy download` for automated builds):
```text
spacy>=3.8.18,<3.9
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
nltk            # sentiment, separate step
```
Verified locally: the venv with spacy + en_core_web_sm is about 304 MB of site-packages (the model itself is about 15 MB).

## Pyodide (in-browser Python) status
- The Pyodide **314.0.8** "Packages built in Pyodide" list (stable, fetched 2026-12-04) does **not** include `spacy`, nor its compiled
  dependencies `thinc`, `blis`, `cymem`, `preshed`, `murmurhash` or `srsly`. It **does** include `nltk 3.9.4`, `numpy 2.4.6`, `regex`, `pydantic`.
- `micropip.install()` can only load **pure-Python** wheels from PyPI. spaCy ships only CPython-specific compiled wheels (cp310 to cp315
  manylinux/macOS/Windows), with 12 compiled `.so` extension modules across blis/thinc/cymem/preshed (verified), so micropip cannot install it in Pyodide.
- Conclusion: spaCy **cannot run in the browser** via stock Pyodide today. (NLTK could, but we also run it at build time for consistency.)

## Why spaCy runs at BUILD time in this project
1. Netlify hosts static files only (no servers), and spaCy needs native CPython extensions plus a 12 MB model, so it cannot run client-side.
2. A few hundred tickets process in seconds on the build machine. The output is plain JSON + displaCy HTML (inline styles, no JS, no external assets).
3. Deterministic results: same model version means the same entities. Pin spaCy 3.8.x + en_core_web_sm 3.8.0.
4. The browser downloads kilobytes of JSON instead of a ~300 MB Python stack.

Build outline:
```bash
pip install -r requirements.txt
python scripts/build_triage.py   # spaCy + NLTK -> site/data/*.json, site/ents/*.html
```
Set the build image's Python to a version inside 3.10 to 3.15 (check Netlify's docs for how to select it; not verified here).

## Gotchas
- A **yanked** release (3.8.20) still shows in the PyPI JSON `releases` and in the master branch source. Check `info.version` / `pip index versions spacy` (shows 3.8.18).
- Python 3.9 and older cannot install spaCy 3.8.18 (Requires-Python >=3.10). 3.8.17 still allowed >=3.9.
- spaCy minor bumps (3.9) need new model wheels. Pin `<3.9` so a future release doesn't break `spacy.load("en_core_web_sm")`.
- The model wheel declares no dependency on spacy (verified), so always list spacy explicitly.
- `python -m spacy download` calls pip in a subprocess. In CI it needs network access to github.com (the release assets); the direct URL in requirements.txt has the same need but is cacheable by pip.
- Don't install `spacy[transformers]` or `en_core_web_trf` for this project: torch adds gigabytes, and sm is enough together with the rules.
