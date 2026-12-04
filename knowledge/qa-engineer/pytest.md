# pytest: reference notes for the Client Inbox Triage test suite

Source (all read 2026-12-04, pytest "stable" docs, which showed `pytest 9.2.0`):
- https://docs.pytest.org/en/stable/getting-started.html
- https://docs.pytest.org/en/stable/how-to/fixtures.html
- https://docs.pytest.org/en/stable/how-to/parametrize.html
- https://docs.pytest.org/en/stable/how-to/skipping.html
- https://docs.pytest.org/en/stable/how-to/tmp_path.html
- https://docs.pytest.org/en/stable/reference/reference.html (pytest.approx, `markers`, `testpaths`, config files)

Fetch note: direct `curl`/WebFetch to docs.pytest.org was blocked by this container's proxy; pages were read through the Firecrawl scraper (same URLs, HTTP 200).

## Install and discovery
- Install into a venv: `python3 -m venv .venv && . .venv/bin/activate && pip install -U pytest`; check with `pytest --version`.
- `pytest` runs "all files of the form `test_*.py` or `*_test.py` in the current directory and its subdirectories".
- Inside those files it collects `test_`-prefixed functions, and `test_` methods of classes prefixed `Test` (no subclassing needed; a class without the `Test` prefix "will be skipped").
- Each test in a class gets its **own instance** of the class; class-level attributes are shared.
- `pytest --fixtures` lists builtin and custom fixtures (add `-v` for `_`-prefixed ones).
- `testpaths` limits where collection looks when no path is given. Config can live in `pytest.toml` (`[pytest]` table), `pyproject.toml` (`[tool.pytest]` in pytest 9 docs), `pytest.ini`, or `tox.ini`. The docs warn against `setup.cfg`.

```toml
# pytest.toml (pytest 9 format shown in the reference docs)
[pytest]
testpaths = ["tests"]
addopts = ["--strict-markers", "-rxXs"]
markers = ["slow", "browser"]
```

## Fixtures
- A test "requests" a fixture by naming it as an argument. Fixtures can request other fixtures; a fixture's return value is cached within its scope, so requesting it twice in one test gives the same object.
- `scope` values: `function` (default), `class`, `module`, `package`, `session`. A session fixture "is destroyed at the end of the test session".
- Put shared fixtures in `conftest.py`; tests in that directory tree can use them without importing.
- `yield` fixtures are the recommended teardown style: code after `yield` runs at teardown, in reverse order of setup. If the fixture raises before `yield`, its teardown does not run.
- `autouse=True` makes a fixture apply to every test that can see it.
- Parametrized fixtures (`params=[...]`, read with `request.param`) re-run every dependent test once per param. "Pytest only caches one instance of a fixture at a time", so a parametrized higher-scope fixture may be created more than once.

Project pattern: load spaCy and VADER once per run (loading a spaCy pipeline is slow):

```python
# tests/conftest.py
import pytest

@pytest.fixture(scope="session")
def nlp():
    spacy = pytest.importorskip("spacy")
    from triage.pipeline import build_nlp      # project code (assumed name)
    return build_nlp()                         # adds the EntityRuler

@pytest.fixture(scope="session")
def vader():
    from nltk.sentiment.vader import SentimentIntensityAnalyzer
    return SentimentIntensityAnalyzer()
```

## Parametrize
```python
import pytest

@pytest.mark.parametrize(
    "text,label",
    [("Ticket #48213 is broken", "TICKET_ID"),
     ("Re: TKT-10293 still open", "TICKET_ID"),
     pytest.param("see tkt-10293", "TICKET_ID",
                  marks=pytest.mark.xfail(reason="lowercase not in patterns"))],
)
def test_ruler(nlp, text, label):
    assert label in {e.label_ for e in nlp(text).ents}
```
- Stacking two `parametrize` decorators gives the cross product.
- `pytestmark = pytest.mark.parametrize(...)` at module level parametrizes every test in the module.
- "Parameter values are passed as-is to tests (no copy whatsoever)": mutating a list/dict param leaks into later cases.
- An empty parameter list is handled by the `empty_parameter_set_mark` option (default: the test is skipped).
- Non-ASCII ids are escaped in test ids by default.

## pytest.approx
- Signature: `approx(expected, rel=None, abs=None, nan_ok=False)`.
- Defaults: relative tolerance `1e-6`, plus absolute tolerance `1e-12` (so comparisons near 0.0 work).
- Works on scalars, ordered sequences, numpy arrays and dict **values**; not on sets.
- If you pass only `abs`, the relative tolerance is ignored. If you pass both, either one passing is enough.
- `approx` is asymmetric: the tolerance is relative to the expected value (right-hand side).
- `>`, `>=`, `<`, `<=` against `approx` raise `TypeError`. `1 == approx(True)` is `False`.

```python
def test_parity(build_scores, browser_scores):
    # VADER compound from build (CPython) vs browser (Pyodide)
    assert browser_scores == pytest.approx(build_scores, abs=1e-6)
```

## tmp_path
- `tmp_path` is a `pathlib.Path` unique to each test function. `tmp_path_factory` is session-scoped (`tmp_path_factory.mktemp("data")`), good for building the site once per session.
- By default pytest keeps the base temp dirs of the last 3 runs. `--basetemp=DIR` is "cleared blindly before each test run", so use a dedicated directory.

```python
@pytest.fixture(scope="session")
def built_site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_site(out_dir=out)          # project build function (assumed name)
    return out
```

## Markers, skip, xfail
- `@pytest.mark.skip(reason=...)`, `@pytest.mark.skipif(cond, reason=...)`; imperative `pytest.skip("...")`; module-level `pytest.skip(..., allow_module_level=True)`.
- `pytest.importorskip("spacy", minversion="3.7")` skips if the module is missing (version read from `__version__`).
- `@pytest.mark.xfail(reason=..., raises=..., strict=True)`. With `strict=True` an unexpected pass (XPASS) fails the suite. `--runxfail` ignores xfail marks.
- Register custom markers under `markers` and enable `--strict-markers` so a typo in a marker name is an error.
- Select with `-m "not browser"`. Show skip and xfail reasons with `-rxXs`.

## Gotchas
- A `session` fixture must not request a `function`-scoped fixture (such as `tmp_path`). Use `tmp_path_factory` instead.
- Class attributes are shared between tests; instance attributes are not.
- Don't compare floats with `==`. Use `approx` or explicit `abs=` tolerances (VADER values are rounded to 4 decimals).
- The configuration file format changed in pytest 9 (`pytest.toml`, `[tool.pytest]`). Older blog posts show `[tool.pytest.ini_options]`. Check `pytest --version` before copying config.
