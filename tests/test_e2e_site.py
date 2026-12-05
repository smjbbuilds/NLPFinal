"""End-to-end browser tests of the built site (Playwright, headless Chromium).

The site is served by scripts/serve_site.py, so the real netlify.toml headers (including the
Content-Security-Policy) apply. One shared "journey" session loads the inbox, opens a ticket,
runs the Analyze box (boots Pyodide), and records every request, console message and page error.
Checklist: .claude/skills/browser-testing/SKILL.md
"""
import json
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(not (SITE / "index.html").exists(), reason="site/ missing"),
]
sync_api = pytest.importorskip("playwright.sync_api")
expect = sync_api.expect

LOCAL = {"127.0.0.1", "localhost"}
MESSAGE = "This is URGENT!!! Our site is down and we lose money every hour."
SITE_DATA = json.loads((SITE / "data" / "tickets.json").read_text())
IS_MOCK = bool(SITE_DATA.get("mock"))


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def base_url():
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / "serve_site.py"), "--port", str(port)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/index.html", timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    else:
        proc.kill()
        pytest.fail("serve_site.py did not start")
    yield url
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:
            b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        yield b
        b.close()


@pytest.fixture(scope="module")
def journey(browser, base_url):
    """Load index, open the first ticket, run the Analyze box. Record everything."""
    rec = {"requests": [], "console": [], "pageerrors": [], "csp_headers": {}}
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
    page = ctx.new_page()
    page.on("request", lambda r: rec["requests"].append(r.url))
    page.on("console", lambda m: rec["console"].append((m.type, m.text)))
    page.on("pageerror", lambda e: rec["pageerrors"].append(str(e)))
    page.on("response", lambda r: rec["csp_headers"].setdefault(r.url, r.headers.get("content-security-policy")))
    page.goto(base_url + "/index.html")
    expect(page.locator("#queue li button.item").first).to_be_visible(timeout=15_000)
    rec["rows"] = page.locator("#queue li button.item").evaluate_all(
        "els => els.map(e => ({id: e.dataset.id, text: e.innerText}))")
    rec["header_text"] = page.locator("body").inner_text()
    page.locator("#queue li button.item").first.click()
    expect(page.locator("#detail iframe")).to_be_visible(timeout=10_000)
    rec["iframe_title"] = page.locator("#detail iframe").get_attribute("title")
    rec["iframe_srcdoc_len"] = len(page.locator("#detail iframe").get_attribute("srcdoc") or "")
    rec["detail_text"] = page.locator("#detail").inner_text()
    rec["svgs"] = page.locator("#insights-root svg").evaluate_all(
        """els => els.map(e => ({role: e.getAttribute('role'),
            name: (e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') || '').split(' ')
              .map(i => (document.getElementById(i) || {}).textContent || '').join(' ')).trim()}))""")
    rec["insights_text"] = page.locator("#insights").inner_text()
    rec["mock_visible"] = page.locator("#mock-notice").is_visible()
    # Analyze (first load boots Pyodide)
    page.locator("#a-text").fill(MESSAGE)
    t0 = time.time()
    page.locator("#a-go").click()
    try:
        expect(page.locator("#a-result .block").first).to_be_visible(timeout=120_000)
        rec["analyze_ok"] = True
    except AssertionError:
        rec["analyze_ok"] = False
    rec["analyze_seconds"] = round(time.time() - t0, 1)
    rec["analyze_status"] = page.locator("#a-status").inner_text()
    rec["analyze_text"] = page.locator("#a-result").inner_text()
    # Negative CSP test: a fetch to another host must be blocked by connect-src
    rec["external_fetch"] = page.evaluate(
        """() => fetch('https://example.com/').then(() => 'ALLOWED', e => 'BLOCKED: ' + e.message)""")
    ctx.close()
    return rec


def test_inbox_lists_all_tickets_sorted(journey):
    rows = journey["rows"]
    assert len(rows) == len(SITE_DATA["tickets"]), "inbox row count must equal tickets.json"
    scores = [int(re.search(r"Score (\d+)", r["text"]).group(1)) for r in rows]
    assert scores == sorted(scores, reverse=True), "inbox not sorted by priority_score desc"
    assert re.search(r"critical|high", rows[0]["text"], re.I), rows[0]["text"]
    by_id = {t["id"]: t["both"]["priority_score"] for t in SITE_DATA["tickets"]}
    assert scores == [by_id[r["id"]] for r in rows]


def test_provenance_badges_and_legend(journey):
    text = journey["header_text"]
    assert "Where each result comes from" in text
    for label in ("NLTK", "spaCy", "NLTK + spaCy"):
        assert label in text, label


def test_insights_charts_are_accessible_svgs(journey):
    svgs = journey["svgs"]
    assert len(svgs) >= 3, f"expected several charts, found {len(svgs)}"
    for s in svgs:
        assert s["role"] == "img", s
        assert len(s["name"]) > 3, f"SVG without accessible name: {s}"
    assert re.search(r"NLTK|spaCy", journey["insights_text"])


def test_ticket_detail_has_displacy_iframe(journey):
    assert journey["iframe_title"].startswith("Entity highlights")
    assert journey["iframe_srcdoc_len"] > 100
    for needle in ("Tone (VADER)", "Why this priority", "Entities"):
        assert needle in journey["detail_text"], needle


def test_analyze_box_result_under_csp(journey):
    assert journey["analyze_ok"], f"no result in 120 s. Status: {journey['analyze_status']}"
    text = journey["analyze_text"]
    assert re.search(r"\b(CRITICAL|HIGH)\b", text, re.I), text
    m = re.search(r"Compound\s*(-?\d+\.\d+)", text)
    assert m, text
    assert float(m.group(1)) < -0.05, f"compound {m.group(1)} not negative"
    print(f"\nanalyze first-load time: {journey['analyze_seconds']} s")


def test_no_requests_to_other_hosts(journey):
    external = [u for u in journey["requests"]
                if urlparse(u).scheme in ("http", "https") and urlparse(u).hostname not in LOCAL]
    assert external == [], external
    assert any("pyodide" in u for u in journey["requests"]), "Pyodide was never requested"


def test_csp_header_is_served_and_enforced(journey):
    html = [v for k, v in journey["csp_headers"].items() if k.endswith("/index.html")]
    assert html and "default-src 'self'" in (html[0] or ""), "CSP header missing on index.html"
    assert journey["external_fetch"].startswith("BLOCKED"), journey["external_fetch"]


def test_no_console_errors_or_csp_violations(journey):
    csp = [t for _, t in journey["console"] if "Content Security Policy" in t or "Refused to" in t]
    # The deliberate fetch to example.com in the negative test is expected to be refused. Nothing else may be.
    csp = [t for t in csp if "example.com" not in t]
    assert csp == [], "CSP violations: " + "; ".join(csp)
    errors = [t for ty, t in journey["console"] if ty == "error" and "example.com" not in t]
    assert errors == [], errors
    assert journey["pageerrors"] == [], journey["pageerrors"]


def test_mock_notice(journey):
    if IS_MOCK:
        pytest.skip("site/data/tickets.json is still mock data; the notice is correctly visible: "
                    f"{journey['mock_visible']}")
    assert journey["mock_visible"] is False, "mock-data notice shown although the real build has run"


@pytest.mark.parametrize("path", ["/resources.html", "/index.html"])
def test_resources_linked_header_and_footer(browser, base_url, path):
    page = browser.new_page()
    page.goto(base_url + path)
    expect(page.locator("header a[href='resources.html']")).to_have_count(1)
    expect(page.locator("footer a[href='resources.html']")).to_have_count(1)
    page.close()


def test_resources_lists_required_links(browser, base_url):
    page = browser.new_page()
    page.goto(base_url + "/resources.html")
    hrefs = page.locator("main a").evaluate_all("els => els.map(e => e.href)")
    page.close()
    assert "https://github.com/smjbbuilds/NLPFinal" in hrefs
    assert "https://claude.ai/artifact/K55JqCeSxXULMmzki6yv73" in hrefs
    for host in ("nltk.org", "spacy.io", "pyodide.org", "docs.netlify.com"):
        assert any(host in h for h in hrefs), host


def test_about_names_company_and_author(browser, base_url):
    page = browser.new_page()
    page.goto(base_url + "/index.html")
    about = page.locator("#about").inner_text()
    page.close()
    assert "SMJB Implementation Group" in about
    assert "Sade Bobb" in about


@pytest.mark.parametrize("path", ["/index.html", "/resources.html"])
def test_no_horizontal_overflow_at_375px(browser, base_url, path):
    ctx = browser.new_context(viewport={"width": 375, "height": 800})
    page = ctx.new_page()
    page.goto(base_url + path)
    page.wait_for_timeout(1500)
    if path == "/index.html":
        expect(page.locator("#queue li button.item").first).to_be_visible(timeout=15_000)
        page.locator("#queue li button.item").first.click()
        page.wait_for_timeout(500)
    sw, cw = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
    ctx.close()
    assert sw <= cw, f"horizontal overflow: scrollWidth {sw} > clientWidth {cw}"
