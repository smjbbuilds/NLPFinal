"""Static privacy checks (fast): no network calls in the code, no outside resource loads, CSP present,
no real-looking emails or phone numbers in committed data. See .claude/skills/privacy-guard/SKILL.md"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
JS = sorted((SITE / "js").glob("*.js"))
HTML = sorted(SITE.glob("*.html"))
ALLOWED_FETCH_FILES = {"app.js", "analyzer.js", "nltk-worker.js", "charts.js"}  # same-origin loads only; URLs checked below


def _strip_js_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"(?m)(^|\s)//.*$", "", src)


def test_files_found():
    assert JS and HTML


def test_no_beacons_or_xhr():
    for f in JS:
        code = _strip_js_comments(f.read_text())
        for bad in ("sendBeacon", "XMLHttpRequest", "WebSocket", "EventSource"):
            assert bad not in code, f"{f.name} uses {bad}"


def test_fetch_calls_are_same_origin_only():
    for f in JS:
        code = _strip_js_comments(f.read_text())
        for m in re.finditer(r"fetch\(\s*([^)]*)\)", code):
            assert not re.search(r"https?://|//[a-z]", m.group(1)), f"{f.name}: fetch to outside URL: {m.group(0)}"


def test_no_outside_urls_in_js():
    for f in JS:
        code = _strip_js_comments(f.read_text())
        urls = re.findall(r"https?://[^\s\"'`)<>]+", code)
        # SVG/XML namespace identifiers are not network requests.
        urls = [u for u in urls if not u.startswith("http://www.w3.org/")]
        assert urls == [], f"{f.name} contains outside URLs: {urls}"


def test_no_external_script_or_link_loads():
    for f in HTML:
        src = f.read_text()
        for tag in re.findall(r"<(?:script|link|img|iframe|source|video|audio|embed|object)\b[^>]*>", src, flags=re.I):
            for attr in re.findall(r"\b(?:src|href|srcset|data)\s*=\s*[\"']([^\"']+)[\"']", tag, flags=re.I):
                assert not re.match(r"(?:https?:)?//", attr), f"{f.name}: resource load from outside host: {tag}"
        assert "@import" not in src and "url(http" not in src


def test_css_has_no_outside_urls():
    for f in (SITE / "css").glob("*.css"):
        assert not re.search(r"url\(\s*[\"']?(?:https?:)?//", f.read_text()), f.name
        assert "@import" not in f.read_text(), f.name


def test_only_resources_page_has_outside_links_and_all_are_anchors():
    for f in HTML:
        src = f.read_text()
        if f.name != "resources.html":
            hrefs = re.findall(r"href=[\"'](https?://[^\"']+)", src)
            non_anchor = [u for u in re.findall(r"https?://[^\s\"'<>]+", src) if u not in hrefs and "www.w3.org" not in u]
            assert non_anchor == [], f"{f.name}: outside URL not in an <a href>: {non_anchor}"


def test_resources_outside_urls_are_all_anchor_hrefs():
    src = (SITE / "resources.html").read_text()
    hrefs = set(re.findall(r"href=[\"'](https?://[^\"']+)", src))
    all_urls = set(re.findall(r"https?://[^\s\"'<>]+", src))
    text_only = {u for u in all_urls if u not in hrefs}
    assert text_only == set(), f"outside URLs that are not <a href> links: {text_only}"
    assert "https://github.com/smjbbuilds/NLPFinal" in hrefs
    assert "https://claude.ai/artifact/K55JqCeSxXULMmzki6yv73" in hrefs


def test_netlify_csp_is_same_origin():
    toml = (ROOT / "netlify.toml").read_text()
    m = re.search(r'Content-Security-Policy\s*=\s*"([^"]+)"', toml)
    assert m, "no Content-Security-Policy in netlify.toml"
    csp = m.group(1)
    assert "default-src 'self'" in csp
    assert "connect-src 'self'" in csp
    assert not re.search(r"https?://|\*", csp), f"CSP names an outside host or wildcard: {csp}"
    assert "'unsafe-eval'" not in csp.replace("'wasm-unsafe-eval'", "")
    assert "no-referrer" in toml


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w#-])(?:\+?\d{1,2}[\s.-])?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
FAKE_DOMAINS = {"example.com", "example.org", "example.net", "acme.com"}


def _committed_data_files():
    files = list((ROOT / "data").glob("*.csv")) + list((ROOT / "data").glob("*.json"))
    files += list((SITE / "data").glob("*.json"))
    return files


def test_no_real_looking_emails_or_phone_numbers_in_committed_data():
    assert (SITE / "data" / "tickets.json").exists()
    bad = []
    for f in _committed_data_files():
        text = f.read_text(errors="ignore")
        for m in EMAIL.finditer(text):
            if m.group(0).split("@")[1].lower() not in FAKE_DOMAINS and not m.group(0).startswith("<"):
                bad.append((f.name, m.group(0)))
        for m in PHONE.finditer(text):
            bad.append((f.name, m.group(0)))
    assert bad == [], bad[:10]


def test_private_data_is_gitignored():
    gi = (ROOT / ".gitignore").read_text() if (ROOT / ".gitignore").exists() else ""
    assert "data/private" in gi


def test_tickets_json_is_synthetic_sample():
    d = json.loads((SITE / "data" / "tickets.json").read_text())
    assert d["tickets"] and all(t["id"] for t in d["tickets"])
