# Data curator knowledge folder: Client Inbox Triage

Reference notes for the agent that owns `data/`: getting the public ticket dataset, drawing and cleaning the ~300-row sample, licensing and attribution, and documenting it. The build-time NLP (NLTK VADER, keywords, FreqDist, collocations; spaCy NER, EntityRuler, noun chunks) and the in-browser NLTK (Pyodide) read this sample. The `priority` column (low/medium/high) is the weak ground truth.

Docs were fetched on **2026-12-04** from official sites. The container's proxy blocks direct `curl`/WebFetch to most doc hosts, so pages were read through the Firecrawl scraper at the same URLs. Code marked as run was executed locally (Python 3, pandas 3.0.5).

## Project facts (from data/README.md and docs/03-dataset-research.md)
- Dataset: `Tobi-Bueck/customer-support-tickets` on Hugging Face, **CC BY-NC 4.0**, synthetic (no real PII).
- File: `aa_dataset-tickets-multi-lang-5-2-50-version.csv`, 28,587 rows, 16,338 of them English.
- Sample: `data/sample_tickets.csv`, 300 rows, made by `scripts/make_sample.py` (stdlib `random.Random(42)`, SHA-256 checked). Columns: `ticket_id, source_row, subject, body, priority, type, queue, tags`. Priority: high 125 / medium 129 / low 46 (checked locally). 403 physical lines, because bodies span several lines.

## Read these before answering
1. **licenses.md**: before publishing anything derived from the data (CSV, JSON, screenshots).
2. **huggingface-datasets-download.md**: before changing how the source is fetched.
3. **email-text-cleaning.md**: before changing any text preprocessing. Cleaning order matters for keyword and VADER results.
4. **pandas-sampling-and-cleaning.md**: for analysis or a re-sample.
5. **datasheets-for-datasets.md**: when writing or updating `data/DATASHEET.md`.

## Index
| File | What it covers |
|---|---|
| [huggingface-datasets-download.md](huggingface-datasets-download.md) | `resolve/{revision}` URLs, `hf_hub_download`, `hf download`, the dataset viewer API (`/splits`, `/rows` max 100, `/parquet`), CDN hosts to allowlist, dataset card YAML and license |
| [pandas-sampling-and-cleaning.md](pandas-sampling-and-cleaning.md) | `read_csv` NA handling, `read_parquet` (pyarrow), `sample(n, random_state)`, `dropna`, `drop_duplicates`, `to_csv(index=False, lineterminator="\n")`, 3.1 `inplace` deprecation |
| [licenses.md](licenses.md) | CC BY 4.0, CC BY-NC 4.0, CC0, Apache-2.0, MIT: what each requires, plus an attribution block for our sample |
| [datasheets-for-datasets.md](datasheets-for-datasets.md) | Gebru et al.'s seven sections as a checklist, prefilled with hints for our sample |
| [email-text-cleaning.md](email-text-cleaning.md) | `html.unescape`, NFKC, quoted-reply and signature cutting, regex PII scrubbing to the dataset's placeholders, tested code |

## Key facts that are easy to get wrong
- BY-NC means **no commercial use** of the sample or the derived `tickets.json`: no ads or paid features on the site. The repo's code license does not cover `data/`.
- `pandas.DataFrame.sample(random_state=42)` and `random.Random(42).sample` choose different rows. The committed sample uses the stdlib one.
- The dataset viewer API returns the **Parquet conversion** (all files in the repo; the viewer shows 61.8k rows), not our single CSV. Use the `resolve` URL plus a hash check for reproducibility.
- `/rows` returns at most 100 rows per call.
- Allowlisting `huggingface.co` alone is not enough to download: files redirect to CDN/xet hosts (list at `https://huggingface.co/.well-known/meta.json`).
- `html.unescape("&nbsp;")` gives U+00A0, not a space. Normalize with NFKC before keyword matching.
- A naive phone regex matches ISO dates (verified). Test PII scrubbing against the real sample.

## Fetch log (failures and workarounds)
- huggingface.co, pandas.pydata.org, docs.python.org, creativecommons.org, choosealicense.com, arxiv.org: direct fetch was blocked by the proxy (CONNECT 403 / DNS failure). All were read via Firecrawl.
- https://huggingface.co/docs/hub/datasets-downloading does **not** spell out the `.../resolve/main/<file>` URL pattern. It's documented by example in the dataset-viewer Parquet docs (`resolve/refs%2Fconvert%2Fparquet/...`) and through `hf_hub_url`/`revision` in https://huggingface.co/docs/huggingface_hub/guides/download. The note says so.
- The CC BY-NC 4.0 legal code (the definition of "NonCommercial") was not fetched. Only the deeds were read.
- Bitext (CDLA-Sharing-1.0) and CC BY-NC-SA terms were not re-read. They are listed only as alternatives.
