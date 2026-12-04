# Downloading Hugging Face dataset files without logging in

Source (read 2026-12-04, via the Firecrawl scraper because the container's proxy blocks huggingface.co):
- https://huggingface.co/docs/hub/datasets-downloading
- https://huggingface.co/docs/hub/datasets-cards
- https://huggingface.co/docs/dataset-viewer/index
- https://huggingface.co/docs/dataset-viewer/quick_start
- https://huggingface.co/docs/dataset-viewer/rows
- https://huggingface.co/docs/dataset-viewer/parquet
- https://huggingface.co/docs/huggingface_hub/guides/download (read because the hub page does not spell out the `resolve` URL; this page covers `hf_hub_url` / `revision`)

## Ways to get the files (official)
1. **`huggingface_hub`**: `hf_hub_download(repo_id=..., filename=..., repo_type="dataset", revision=...)` downloads one file into the HF cache and returns the local path. `repo_type="dataset"` is required; the default is a model repo. `revision` takes a branch, tag, `refs/pr/N`, or a **full-length** commit hash. `local_dir=` copies into a folder (and creates `.cache/huggingface/` metadata there). `hf_hub_url()` builds the download URL that `hf_hub_download` uses internally.
2. **CLI**: `hf download <repo> --repo-type dataset`, or a URI `hf download hf://datasets/<id>[@rev]/<path>`; `--dry-run` lists what would be fetched.
3. **Git**: `git xet install; git lfs install; git clone git@hf.co:datasets/<id>`.
4. **pandas** (from the hub docs):
```python
from huggingface_hub import hf_hub_download
import pandas as pd
df = pd.read_csv(hf_hub_download(repo_id=REPO_ID, filename=FILENAME, repo_type="dataset"))
```

## The `resolve` URL pattern (no login for public, non-gated repos)
`https://huggingface.co/datasets/{owner}/{name}/resolve/{revision}/{path/in/repo}`
- This shape appears throughout the official docs. The dataset-viewer `/parquet` responses return URLs like `https://huggingface.co/datasets/ibm/duorc/resolve/refs%2Fconvert%2Fparquet/SelfRC/train/0000.parquet`, and the docs' own images are served from `.../datasets/huggingface/documentation-images/resolve/main/...`. Use `main` for the latest version, or pin a commit hash for reproducibility. A `/` inside a revision is URL-encoded (`refs%2Fconvert%2Fparquet`).
- Our project file (from data/README.md): `https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets/resolve/main/aa_dataset-tickets-multi-lang-5-2-50-version.csv`
- Downloads **redirect** from huggingface.co to storage/CDN hosts. The doc lists `cas-server.xethub.hf.co`, `transfer.xethub.hf.co`, `us.aws.cdn.hf.co`, `us.gcp.cdn.hf.co`, `cdn-lfs-us-1.hf.co`, the EU equivalents, and more, so "allowlisting `huggingface.co` alone is not sufficient". The current list is published at `https://huggingface.co/.well-known/meta.json`. A `ReadTimeoutError` partway through usually means a CDN host is blocked.

```bash
curl -L -o tickets.csv \
  "https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets/resolve/main/aa_dataset-tickets-multi-lang-5-2-50-version.csv"
sha256sum tickets.csv   # compare with the LFS oid shown on the file page / data/README.md
```

## Dataset viewer REST API (base `https://datasets-server.huggingface.co`)
"There is no installation or setup required." Public datasets need no token. Gated and private datasets need `Authorization: Bearer <token>`.

| Endpoint | Params | Notes |
|---|---|---|
| `/is-valid` | `dataset` | which features (preview, viewer, search, filter, statistics) work |
| `/splits` | `dataset` | lists config (subset) and split names. Call this first |
| `/first-rows` | `dataset, config, split` | first 100 rows plus feature types |
| `/rows` | `dataset, config, split, offset, length` | `length` **max 100**. The response has `features`, `rows[{row_idx,row,truncated_cells}]`, `num_rows_total`, `partial` |
| `/search`, `/filter` | `+ query` / `where`, `orderby` | same response format as `/rows` |
| `/parquet` | `dataset` | `parquet_files[{config,split,url,filename,size}]` |
| `/size`, `/statistics`, `/croissant` | | sizes, column stats, Croissant metadata |

```python
import requests, pandas as pd
BASE = "https://datasets-server.huggingface.co"
ds = "Tobi-Bueck/customer-support-tickets"
splits = requests.get(f"{BASE}/splits", params={"dataset": ds}, timeout=30).json()["splits"]
cfg, split = splits[0]["config"], splits[0]["split"]
rows = requests.get(f"{BASE}/rows", params={"dataset": ds, "config": cfg, "split": split,
                    "offset": 0, "length": 100}, timeout=30).json()
df = pd.DataFrame([r["row"] for r in rows["rows"]])
pq = requests.get(f"{BASE}/parquet", params={"dataset": ds}, timeout=30).json()["parquet_files"]
df_all = pd.read_parquet(pq[0]["url"])   # needs pyarrow
```
- Parquet conversions live on the `refs/convert/parquet` branch. Big splits are sharded (~500 MB). If the source is not Parquet or is > 5 GB, the conversion may be **partial** (directory `partial-train`, and `"partial": true`).
- Shortcut: `https://huggingface.co/api/datasets/{id}/parquet[/{config}/{split}]` lists the Parquet URLs, and `.../parquet/{config}/{split}/0.parquet` redirects to the shard.
- The viewer only produces Parquet for datasets that are public (or owned by PRO / Enterprise accounts).

## Dataset cards and licenses
- The card is the repo's `README.md`, with YAML metadata between `---` lines: `license`, `language`, `pretty_name`, `task_categories`, `tags`, and data-file configs.
- A license given with an identifier from the Hub's license table is shown on the dataset page (our dataset: `cc-by-nc-4.0`). You can read it programmatically from `https://huggingface.co/api/datasets/{id}` (cardData/tags); the team used this endpoint in docs/03-dataset-research.md.
- The card is where you check for gating, PII statements, intended use, and citation. Copy the license and attribution into `data/README.md` (see licenses.md).

## Gotchas
- The viewer's "subset" is called `config` in the API. Get the exact name from `/splits`; don't guess `default`.
- `/rows` can return a different row order or column types than the raw CSV, because it's the Parquet conversion. For a hash-verified sample, download the original file with `resolve`.
- The viewer counts **all** data files in the repo. Our docs note 61.8k rows in the viewer versus 28,587 in the one CSV we used.
- A short commit hash in `revision` does not work for `hf_hub_download`. Use the full 40-character hash.
- In this sandbox huggingface.co is blocked, so the team used a byte-identical copy that was verified by SHA-256 (data/README.md). Keep that verification step whenever you use a mirror.
