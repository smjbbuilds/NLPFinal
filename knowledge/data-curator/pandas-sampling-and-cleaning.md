# pandas: loading, sampling and cleaning the ticket sample

Source (read 2026-12-04; pandas 3.1.2 docs, "3.1 (stable)"):
- https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.sample.html
- https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html
- https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_csv.html
- https://pandas.pydata.org/docs/reference/api/pandas.read_parquet.html
- https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop_duplicates.html
- https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.dropna.html

The read_csv check at the bottom was run locally against `data/sample_tickets.csv` on 2026-12-04 with pandas 3.0.5 (installed locally; the docs read are 3.1.2, so the 3.1 deprecations below are from the docs, not tested here). The full recipe needs the source CSV and was not re-run.

Note: the existing `scripts/make_sample.py` deliberately uses only the standard library (`random.Random(42).sample`), so the sample does not change between pandas versions. Use pandas for analysis, or for a new sample if you accept that trade-off.

## read_csv / read_parquet
- `pd.read_csv(path_or_url, usecols=..., dtype=..., nrows=..., na_values=..., keep_default_na=True, encoding='utf-8', encoding_errors='strict', on_bad_lines='error', engine=None)`. URLs are accepted (http, ftp, s3, gs, file).
- By default, empty string, "NaN", "N/A", "NULL" and other common markers become `NaN`. `keep_default_na=False` plus your own `na_values` gives you control. That matters for a body that literally says "NULL" or "N/A".
- `on_bad_lines`: `'error'` (default), `'warn'`, `'skip'`, or a callable.
- Quoted fields with embedded newlines (our multi-paragraph emails) parse fine with the default `quotechar='"'`, `doublequote=True`.
- `pd.read_parquet(path, columns=None, filters=None, engine=...)` **requires pyarrow**. `filters=[("language","==","en")]` pushes the filter down with the pyarrow engine. Since 3.1.0 the `'fastparquet'` and `'auto'` engines are deprecated.

## DataFrame.sample
`df.sample(n=None, frac=None, replace=False, weights=None, random_state=None, axis=None, ignore_index=False)`
- `n` and `frac` are mutually exclusive. If neither is given, `n` defaults to 1. `frac > 1` needs `replace=True`.
- `random_state`: an int, array-like or BitGenerator is used as a seed; a `RandomState`/`Generator` is used as given. `None` uses numpy's global state, which is **not reproducible**.
- `weights`: a column name or array. Values are normalized, NaN counts as 0, and infinite values are not allowed. Without replacement it refuses weights that would bias the result (`n*max(w)/sum(w) > 1`).
- `ignore_index=True` relabels the result 0..n-1. Keep the original index (or a `source_row` column) if you need traceability.
- Per-group sampling: `df.groupby("priority").sample(n=...)` (DataFrameGroupBy.sample), for stratified samples.

## Filtering and cleaning
```python
en = df[(df["language"] == "en") & df["body"].notna() & (df["body"].str.strip() != "")]
en = en.dropna(subset=["body", "priority"])        # how='any' by default
en = en.drop_duplicates(subset=["subject", "body"], keep="first")
```
- `dropna(axis=0, how='any'|'all', thresh=None, subset=None, ignore_index=False)`. `how` and `thresh` can't be combined.
- `drop_duplicates(subset=None, keep='first'|'last'|False, ignore_index=False)`. The index is ignored when looking for duplicates. `keep=False` drops **all** copies. Subset columns must be hashable.
- `inplace=` on `dropna`/`drop_duplicates` is **deprecated since 3.1.0** (to be removed in 4.0). Assign the result instead.

## to_csv
`df.to_csv(path, index=True, encoding='utf-8', lineterminator=None, quoting=csv.QUOTE_MINIMAL, float_format=None, columns=None, mode='w', compression='infer')`
- `index=False`, or you'll write an unnamed index column.
- `encoding` defaults to utf-8. Use `"utf-8-sig"` only if Excel users need a BOM.
- `lineterminator` defaults to `os.linesep` (`\r\n` on Windows). Set `lineterminator="\n"` so the file hash is the same on every OS.
- `mode='x'` fails if the file exists, which protects a committed sample from being overwritten by accident.
- Create parent folders first (`Path(p).parent.mkdir(parents=True, exist_ok=True)`). to_csv won't do it.
- `compression='infer'` picks gzip/zip/etc. from the extension.

## Reproducible sample recipe
```python
import hashlib, pandas as pd
SRC = "aa_dataset-tickets-multi-lang-5-2-50-version.csv"
df = pd.read_csv(SRC, keep_default_na=False, na_values=[""])
df["source_row"] = df.index
en = df[(df["language"] == "en") & (df["body"].str.strip() != "")]
sample = (en.sample(n=300, random_state=42)
            .sort_values("source_row")
            .reset_index(drop=True))
sample.to_csv("data/sample_tickets_pd.csv", index=False, encoding="utf-8", lineterminator="\n")
print(hashlib.sha256(open("data/sample_tickets_pd.csv", "rb").read()).hexdigest())
print(sample["priority"].value_counts())
```
Checked locally: `pd.read_csv("data/sample_tickets.csv")` gives 300 rows with columns `ticket_id, source_row, subject, body, priority, type, queue, tags` and priority counts medium 129, high 125, low 46.

## Gotchas
- `df.sample(..., random_state=42)` and `random.Random(42).sample(...)` pick **different** rows. Don't mix them and call the results "the same seed".
- Row counts from `wc -l` don't equal the number of records when bodies contain newlines. Our 300-row file has 403 physical lines.
- If you sample after `drop_duplicates`, the sample depends on that order of operations. Write the order down in the datasheet.
- Strings like "NA" or "null" in a ticket body become NaN by default. Set `keep_default_na=False` for free-text columns.
- The default `dtype_backend` is unchanged unless you pass one. Mixed-type columns (for example tags) may come back as `object`.
