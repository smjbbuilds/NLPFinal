# Build-pipeline engineer knowledge folder

Reference notes for the agent that writes the **build-time Python pipeline**
(`scripts/build_site.py` and helpers) for Client Inbox Triage. Notes were
written from official docs fetched on **2026-12-04**; each lists exact URLs.

## What the pipeline does

Netlify runs `pip install -r requirements.txt` automatically, then our build
command. The script reads `data/sample_tickets.csv`, runs NLTK (scoring) and
spaCy `en_core_web_sm` (entities, displaCy HTML), and writes deterministic,
schema-valid JSON + HTML into the publish dir (`dist/`). It must finish well
inside Netlify's ~15-minute build-command budget and fail loudly (non-zero exit)
on any error.

## Index

| File | Use it for |
|---|---|
| `pip-requirements.md` | `requirements.txt` syntax, pinning, `name @ https://...whl` (spaCy model), `--only-binary`, hashes, constraints |
| `python-csv-json-pathlib.md` | `csv.DictReader` (`newline=''`, encoding), `json.dump` (`ensure_ascii`, `indent`, `sort_keys`, `allow_nan`), `Path.mkdir(parents=True, exist_ok=True)` |
| `spacy-nlp-pipe-performance.md` | `nlp.pipe(batch_size, n_process, disable, as_tuples)`, `exclude`/`disable` on load, `memory_zone`, `max_length` |
| `nltk-data-at-build.md` | `python -m nltk.downloader -d DIR pkg`, `NLTK_DATA`, `nltk.data.path` |
| `json-schema-validation.md` | `jsonschema.validate`, `Draft202012Validator`, `check_schema`, `iter_errors`, `additionalProperties` |
| `determinism-and-reproducibility.md` | `random.seed`, sorted outputs, stable ids, `argparse`, `logging.basicConfig` |

## Five rules for this pipeline

1. Pin everything in `requirements.txt` (`==`), including the spaCy model wheel URL. Match `nltk` to the version Pyodide ships so build and browser scores agree.
2. Open CSV with `newline=''` and an explicit `encoding="utf-8"` (or `utf-8-sig` if Excel wrote it).
3. Write JSON with `sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False` and sort every list by a stable key.
4. Use `nlp.pipe(..., batch_size=..., n_process=1)` with unneeded components excluded; Netlify gives limited CPU/RAM.
5. Validate every output JSON against a Draft 2020-12 schema before exiting; exit non-zero on failure.

## Fetch notes

- All pages fetched via the Firecrawl scraper (direct `curl` was blocked by the sandbox proxy).
- Python docs fetched were the **3.15.2** edition. Netlify will run whatever `PYTHON_VERSION` we pin (planned 3.12); notes flag version-specific behaviour.
- `https://json-schema.org/understanding-json-schema` redirected to the reference index; content was taken from `.../reference/object`.
