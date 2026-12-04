# Determinism, CLI and logging for the build script

Source (fetched 2026-12-04; Python docs edition 3.15.2):
- https://docs.python.org/3/library/random.html
- https://docs.python.org/3/library/argparse.html
- https://docs.python.org/3/howto/logging.html

Goal: same CSV + same pinned deps -> byte-identical `dist/data/*.json`, so diffs between deploys show only real changes.

## random (docs)

- Module-level functions share **one hidden global** `Random` instance. "You can instantiate your own instances of `Random` to get generators that don't share state."
- `random.seed(a)`: with the same seed, "the same sequence" is reproduced "as long as multiple threads are not running".
- Reproducibility notes: "Most of the random module's algorithms and seeding functions are subject to change across Python versions, but two aspects are guaranteed not to change": the seeding algorithm for compatible seeders, and `random()` producing the same sequence for the same seed. So `shuffle`/`sample`/`choice` results **may differ across Python versions** -> pin `PYTHON_VERSION`.
- Not for security ("use the `secrets` module").

```python
import random
rng = random.Random(42)            # same seed as data/sample_tickets.csv sampling
sample = rng.sample(sorted(rows, key=lambda r: r["ticket_id"]), k=min(50, len(rows)))
```
Sort the input before sampling: same seed + different input order = different sample.

## Other sources of non-determinism (project rules)

- **IDs**: use `ticket_id` from the CSV; never `uuid4()`, `id()`, row index after filtering, or `hash()`.
- **`hash()` of str** is salted per process; `PYTHONHASHSEED=0` (set in netlify.toml) removes that, but don't rely on it - avoid `hash()` for output.
- **Set iteration order** -> wrap in `sorted()` before writing (`sorted({(e.text, e.label_) for e in doc.ents})`).
- **Dict key order** -> `json.dumps(..., sort_keys=True)`; lists need explicit sorting.
- **Filesystem order** -> `sorted(path.glob(...))` (pathlib: "no particular order").
- **Timestamps** -> don't embed `datetime.now()` in data files; if needed, put it in one `build_info.json` only (a commit hash from a Netlify build env var is stable per commit - check the Netlify env-var docs for the name).
- **Floats** -> `round(score, 4)` before writing to avoid noisy diffs.

## argparse CLI (docs)

```python
import argparse
from pathlib import Path

def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="build_site", description="Build static triage data into dist/")
    p.add_argument("--csv", type=Path, default=Path("data/sample_tickets.csv"))
    p.add_argument("--out", type=Path, default=Path("dist"))
    p.add_argument("--limit", type=int, default=None, help="process only first N tickets (debug)")
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args(argv)
```
- `action="store_true"` -> `False` default, `True` when present. `argparse.BooleanOptionalAction` gives `--x/--no-x`.
- `choices=[...]` restricts values; `type=` converts (a failing conversion becomes a usage error, exit status 2).
- `allow_abbrev=True` by default accepts prefixes like `--ou`; set `allow_abbrev=False` for a stable CLI.
- `parse_args(argv)` with an explicit list makes the CLI testable.

## logging (HOWTO)

- Default level is **WARNING** - `info()`/`debug()` are dropped unless configured.
- Use `logger = logging.getLogger(__name__)` per module.
- `basicConfig()` must be called **before** any logging call; later calls are no-ops if handlers already exist (`force=True` overrides).

```python
import logging, sys
log = logging.getLogger("build_site")

def main(argv=None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")
    try:
        n = build(args)                      # returns ticket count
    except Exception:
        log.exception("build failed")        # traceback in the Netlify deploy log
        return 1
    log.info("wrote %d tickets to %s", n, args.out)
    return 0

if __name__ == "__main__":
    sys.exit(main())
```
Non-zero exit = failed Netlify build = previous deploy stays live.

## Verify determinism

```bash
python scripts/build_site.py --out /tmp/a && python scripts/build_site.py --out /tmp/b
diff -r /tmp/a/data /tmp/b/data && echo deterministic
```

## Gotchas

- `random.seed()` on the global generator is affected by any library that also calls `random`; use a private `random.Random(seed)`.
- Same seed on a different Python minor may change `sample()` results - pin the Python version.
- Logging with f-strings formats even when the level is off; use `%s` args.
- `print()` mixed with logging (stderr by default) interleaves unpredictably in the deploy log.
