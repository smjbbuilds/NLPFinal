# csv, json and pathlib for the build script

Source (fetched 2026-12-04; Python docs edition 3.15.2):
- https://docs.python.org/3/library/csv.html
- https://docs.python.org/3/library/json.html
- https://docs.python.org/3/library/pathlib.html

## csv.DictReader

`csv.DictReader(f, fieldnames=None, restkey=None, restval=None, dialect='excel', *args, **kwds)`
- If `fieldnames` is omitted, the **first row** is used as keys (and not returned as data).
- Row longer than fieldnames -> extras go in a list under `restkey` (default `None` key!).
- Non-blank row shorter than fieldnames -> missing values filled with `restval` (default `None`).
- Rows are plain `dict` since 3.8 (OrderedDict in 3.6-3.7).
- File objects "should be opened with `newline=''`" (multi-line quoted fields depend on it).
- `reader.line_num` = lines read, which is **not** the record count (quoted fields can span lines).
- Encoding: the 3.15 docs say files are decoded as UTF-8 by default; on older Pythons (e.g. 3.12 on Netlify) `open()` uses the locale encoding - so **always pass `encoding=`**.

```python
import csv
from pathlib import Path

REQUIRED = {"ticket_id", "subject", "body"}  # adjust to data/README.md

def read_tickets(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as f:   # -sig strips a BOM if present
        reader = csv.DictReader(f)
        missing = REQUIRED - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path}: missing columns {sorted(missing)}")
        rows = []
        for row in reader:
            if None in row:                       # restkey default -> too many fields
                raise SystemExit(f"{path}:{reader.line_num}: extra fields")
            rows.append({k: (v or "").strip() for k, v in row.items()})
    return rows
```

## json.dump / json.dumps

Signature: `json.dump(obj, fp, *, skipkeys=False, ensure_ascii=True, check_circular=True, allow_nan=True, cls=None, indent=None, separators=None, default=None, sort_keys=False, **kw)`

| param | behaviour (docs) | our choice |
|---|---|---|
| `ensure_ascii` | `True` escapes all non-ASCII; `False` outputs as-is (except `"`, `\`, U+0000-U+001F) | `False` (readable, smaller) + write file as UTF-8 |
| `indent` | int/str pretty-prints; `None` = no newlines; `0`/`""` = newlines only | `2` for debuggable files, `None` + compact separators for big files |
| `separators` | default `(', ', ': ')` if indent is None, else `(',', ': ')`; `(',', ':')` = most compact | compact for large payloads |
| `sort_keys` | sorts dict keys (numeric keys by value, before str conversion) | `True` -> deterministic output |
| `allow_nan` | default `True` emits `NaN`/`Infinity` (invalid JSON!); `False` raises `ValueError` | `False` - browsers' `JSON.parse` rejects `NaN` |
| `default` | callable for unsupported types | e.g. convert `Path`/`set` explicitly instead |

- `json` "always produces `str` objects", so `fp` must accept `str` (open in text mode).
- Calling `dump()` repeatedly on the same file produces **invalid JSON** (not a framed protocol).
- Non-str dict keys become strings, so `loads(dumps(x)) != x` for int keys.
- `sort_keys` does not sort **lists** - sort them yourself.

```python
import json
from pathlib import Path

def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
```

## pathlib

- `Path.mkdir(mode=0o777, parents=False, exist_ok=False, *, parent_mode=None)`:
  - `parents=True` creates missing parents ("mimicking the POSIX `mkdir -p`").
  - `exist_ok=True` suppresses `FileExistsError` **unless** the path exists and is not a directory.
  - `parents=False` + missing parent -> `FileNotFoundError`. (`parent_mode` added in 3.15 - don't use on 3.12.)
- `Path.write_text(data, encoding=None, errors=None, newline=None)` overwrites; params mean the same as `open()` -> pass `encoding="utf-8"`. (`newline` param exists since 3.10.)
- `Path.iterdir()` yields children "in arbitrary order"; `glob()` results come "in no particular order. If you need a specific order, sort the results." -> `sorted(p.glob("*.html"))`.

```python
ROOT = Path(__file__).resolve().parent.parent     # repo root, independent of cwd
OUT = ROOT / "dist"
(OUT / "data").mkdir(parents=True, exist_ok=True)
```

## Gotchas

- Forgetting `newline=''` on CSV can mangle quoted fields with embedded newlines; on writing it can add extra `\r`.
- Writer default `lineterminator` is `'\r\n'` - irrelevant for JSON output but matters if you emit CSV.
- `ensure_ascii=False` + default platform encoding can crash or corrupt; always `encoding="utf-8"`.
- `allow_nan=True` (default) lets a stray `float('nan')` sentiment score ship invalid JSON - set `False`.
- Resolve paths from `__file__`, not cwd; Netlify's cwd is the base dir but local runs may differ.
