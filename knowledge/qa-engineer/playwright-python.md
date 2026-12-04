# Playwright for Python: end-to-end tests of the static triage site

Source (read 2026-12-04):
- https://playwright.dev/python/docs/intro
- https://playwright.dev/python/docs/locators
- https://playwright.dev/python/docs/test-assertions
- https://playwright.dev/python/docs/network
- https://docs.python.org/3/library/http.server.html (serving the built folder)

Fetch note: read through the Firecrawl scraper because the container's proxy blocks direct fetches. All pages returned HTTP 200.

## Install and run
```bash
pip install pytest-playwright      # the recommended pytest plugin
playwright install                 # downloads the browsers (chromium is enough for us)
pytest                             # headless chromium by default
```
- System requirements listed: Python 3.8+, Debian 12/13, Ubuntu 22.04/24.04/26.04, macOS 14+, Windows 11+.
- The plugin gives you a `page` fixture (`from playwright.sync_api import Page, expect`). Test files and functions use the `test_` prefix.

## Serving the built site locally
`python -m http.server [port] --bind 127.0.0.1 --directory DIR` (default port 8000; by default it binds to **all** interfaces, so pass `--bind`). The docs warn that `http.server` "is not recommended for production". That's fine for tests.

```python
# tests/e2e/conftest.py
import subprocess, sys, time, urllib.request, pytest

@pytest.fixture(scope="session")
def site_url():
    port = 8765
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port),
                             "--bind", "127.0.0.1", "--directory", "dist"])
    url = f"http://127.0.0.1:{port}/"
    for _ in range(50):                       # wait until it answers
        try:
            urllib.request.urlopen(url); break
        except OSError:
            time.sleep(0.1)
    yield url
    proc.terminate(); proc.wait()
```
MIME types come from `SimpleHTTPRequestHandler.extensions_map`, which falls back to `mimetypes`. If Pyodide's `.wasm` is served with the wrong type, streaming compilation can fail. Assert the `content-type` in a response listener if you see this.

## Locators (recommended order)
`page.get_by_role()`, `get_by_text()`, `get_by_label()`, `get_by_placeholder()`, `get_by_alt_text()`, `get_by_title()`, `get_by_test_id()` (the `data-testid` attribute by default; change it with `playwright.selectors.set_test_id_attribute("data-pw")`). CSS/XPath via `page.locator()` is a fallback.
- Locators are **strict**: an action on a locator that matches more than one element throws. Narrow it with `.filter(has_text=...)`, chaining, or `.first` / `.nth(i)`. The docs warn that `nth` is brittle.
- Lists: `expect(loc).to_have_count(n)`, `loc.all()`, `loc.evaluate_all("els => els.map(e => e.textContent)")`.

## Assertions (auto-retrying)
- `expect(locator).to_have_text()`, `to_contain_text()`, `to_be_visible()`, `to_be_hidden()`, `to_have_count()`, `to_have_attribute()`, `to_have_value()`, `to_be_enabled()`; `expect(page).to_have_title()` / `to_have_url()`.
- These retry until they pass or time out. The **default timeout is 5 s**. Pass `timeout=` per assertion, or set it globally in `conftest.py` with `expect.set_options(timeout=10_000)`.
- `expect(loc, "custom message")`. `expect.soft(...)` records the failure and keeps going (needs pytest-playwright 0.8.0+).

## Waiting for the Pyodide worker result
Pyodide plus the NLTK load can take far longer than 5 s on a cold start. Don't use `time.sleep`. Wait on the UI state the worker produces:
```python
from playwright.sync_api import Page, expect

def test_analyze_box(page: Page, site_url):
    page.goto(site_url)
    page.get_by_label("Your message").fill("This is UNACCEPTABLE!!! Order ORD-99812 is late.")
    page.get_by_role("button", name="Analyze").click()
    result = page.get_by_test_id("analysis-result")
    expect(result).to_be_visible(timeout=90_000)          # first Pyodide load
    expect(result).to_contain_text("ORD-99812")
    score = float(page.get_by_test_id("vader-compound").inner_text())
    assert score < -0.05
```
(The labels and test ids above are proposed names. Align them with the real markup.)

## Network: proving there are no third-party requests
- Listen to everything: `page.on("request", lambda r: ...)` / `page.on("response", ...)`. This includes XHR/fetch.
- Intercept: `page.route(glob_or_regex, handler)` or `context.route(...)` (applies to popups too). In the handler call `route.continue_()`, `route.fulfill(...)` or `route.abort()`.
- Glob rules: `*` matches anything except `/`, `**` matches anything, `{a,b}` is alternation, and `?` is a literal `?`. The glob must match the **entire URL**.
- Service Workers can hide requests from `route`. Create the context with `service_workers="block"` when you assert on network traffic.
- Wait for a specific response: `with page.expect_response("**/data/tickets.json") as info: ...`.

```python
from urllib.parse import urlparse

def test_no_external_requests(page, site_url):
    seen = []
    page.on("request", lambda req: seen.append(req.url))
    page.route("**/*", lambda route: route.abort()
               if urlparse(route.request.url).hostname not in {"127.0.0.1", "localhost"}
               else route.continue_())
    page.goto(site_url)
    # ...run an analysis so the worker loads Pyodide and its packages...
    external = [u for u in seen
                if urlparse(u).scheme in ("http", "https")
                and urlparse(u).hostname not in {"127.0.0.1", "localhost"}]
    assert external == [], external
```
Allow `data:` and `blob:` URLs (workers are often created from blobs). Record requests **before** `goto`, otherwise early requests are missed.

## Gotchas
- Pyodide served from a CDN (for example `cdn.jsdelivr.net`) **will** fail the no-external-request test. The site must self-host the Pyodide files and NLTK data for that test to pass.
- Requests made inside a Web Worker do appear as page requests in Chromium. Still, verify this once by deliberately loading an external URL from the worker and checking that the test catches it.
- Headers such as `Cookie`, `Host` and `Sec-Fetch-*` are added after the route handler runs, so they are not reliable in `request.headers` when routes are installed.
- Strictness errors usually mean the locator is ambiguous. Fix the locator; don't reach for `.first` by reflex.
