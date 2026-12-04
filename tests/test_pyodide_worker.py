"""Live Pyodide + NLTK in headless Chromium, served from localhost. Slow (boots a 10 MB WASM runtime)."""
import functools, http.server, json, sys, threading, time
from pathlib import Path
from urllib.parse import urlparse

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(not (SITE / "pyodide" / "pyodide.asm.wasm").exists(), reason="site/pyodide missing"),
    pytest.mark.skipif(not (SITE / "py" / "triage" / "scoring.py").exists(), reason="site/py/triage missing (run build)"),
]
playwright_sync = pytest.importorskip("playwright.sync_api")

TEXTS = [
    "This is URGENT!!! Our site is down and we lose money every hour.",
    "Hi team, thanks for the quick fix yesterday. Everything works great now. Cheers!",
    "I am furious. This is the THIRD time the invoice #48213 is wrong and nobody replies.",
    "Could you send the Q3 report by Friday? No rush.",
    "ASAP: payment of $12,500 failed, checkout broken for all customers!!",
    "We are disappointed with the delay on order ORD-99812, please escalate immediately.",
    "Love the new dashboard, really helpful and easy to use.",
    "The login page is not working and I cannot access my account. Terrible experience.",
    "Hello, just checking whether the contract renewal is on track for next month.",
    "EMERGENCY outage, production database down, critical, blocked, deadline today!",
]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def base_url():
    http.server.SimpleHTTPRequestHandler.extensions_map.update({".mjs": "text/javascript", ".wasm": "application/wasm"})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser_session(base_url):
    requests, errors = [], []
    with playwright_sync.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception:
            browser = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        page = browser.new_page()
        page.on("request", lambda r: requests.append(r.url))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route(base_url + "/__test__", lambda route: route.fulfill(content_type="text/html", body="<!doctype html><title>t</title>"))
        page.goto(base_url + "/__test__")
        page.evaluate(
            """async () => {
              const { createAnalyzer } = await import('/js/analyzer.js');
              window.__status = [];
              window.__an = createAnalyzer({ onStatus: (t) => window.__status.push(t) });
            }"""
        )
        yield page, requests, errors
        browser.close()


def _flatten(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _flatten(v, f"{p}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _flatten(v, f"{p}[{i}]")
    else:
        yield p, o


def test_boot_and_analyze(browser_session, base_url):
    page, requests, errors = browser_session
    t0 = time.time()
    res = page.evaluate("async (t) => await window.__an.analyze(t)", TEXTS[0])
    boot = time.time() - t0
    t1 = time.time()
    page.evaluate("async (t) => await window.__an.analyze(t)", TEXTS[1])
    warm = time.time() - t1
    print(f"\nboot+first analyze: {boot:.2f}s, warm analyze: {warm * 1000:.0f} ms")
    print("status stages:", page.evaluate("window.__status"))
    print("result:", json.dumps(res)[:600])
    assert page.evaluate("window.__status") == ["Downloading Python runtime…", "Loading NLTK…", "Loading NLTK data…", "Ready"]
    assert isinstance(res, dict) and "nltk" in res and "priority" in res
    assert res["nltk"]["vader"]["compound"] < 0
    assert not errors
    hosts = {urlparse(u).hostname for u in requests if urlparse(u).scheme in ("http", "https")}
    assert hosts == {"127.0.0.1"}, hosts


def test_parity_with_cpython(browser_session):
    sys.path.insert(0, str(ROOT))
    scoring = pytest.importorskip("triage.scoring")
    page = browser_session[0]
    lex = scoring.load_lexicon(str(SITE / "data" / "lexicon.json")) if hasattr(scoring, "load_lexicon") else json.loads((SITE / "data" / "lexicon.json").read_text())
    worst = 0.0
    for t in TEXTS:
        js = page.evaluate("async (t) => await window.__an.analyze(t)", t)
        py = json.loads(json.dumps(scoring.analyze_message(t, lex)))
        a, b = dict(_flatten(js)), dict(_flatten(py))
        assert a.keys() == b.keys(), (t, set(a) ^ set(b))
        for k in a:
            if isinstance(a[k], (int, float)) and not isinstance(a[k], bool):
                worst = max(worst, abs(a[k] - b[k]))
            else:
                assert a[k] == b[k], (t, k, a[k], b[k])
    print(f"\nmax abs difference over {len(TEXTS)} texts: {worst}")
    assert worst < 1e-9
