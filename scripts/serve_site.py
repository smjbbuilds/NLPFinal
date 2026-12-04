"""Serve site/ locally with the same headers Netlify applies from netlify.toml.

Plain `python -m http.server` sends no CSP or cache headers, so it cannot show whether the
Content-Security-Policy lets Pyodide run. This server reads the [[headers]] rules from
netlify.toml and adds them to every response, using simple Netlify-style glob matching
(`*` matches any characters, including `/`). It also sets the MIME types the site needs.

Usage:
    python scripts/serve_site.py                 # http://127.0.0.1:8888, serves site/
    python scripts/serve_site.py --port 9000
    python scripts/serve_site.py --dir some/folder --toml netlify.toml

Stdlib only. Binds to 127.0.0.1.
"""

from __future__ import annotations

import argparse
import functools
import re
import sys
import tomllib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

REPO = Path(__file__).resolve().parent.parent

# MIME types Netlify would otherwise guess differently (or not know, for .whl).
EXTRA_MIME = {
    ".wasm": "application/wasm",
    ".mjs": "text/javascript",
    ".js": "text/javascript",
    ".whl": "application/zip",
    ".json": "application/json",
}


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Netlify-style path pattern -> regex. '*' matches any run of characters, including '/'."""
    body = ".*".join(re.escape(part) for part in pattern.split("*"))
    return re.compile("^" + body + "$")


def load_rules(toml_path: Path) -> list[tuple[re.Pattern[str], dict[str, str]]]:
    """Return [(compiled_pattern, {header: value}), ...] in file order."""
    with toml_path.open("rb") as fh:
        config = tomllib.load(fh)
    rules = []
    for block in config.get("headers", []):
        pattern = block.get("for")
        values = block.get("values", {})
        if not pattern:
            continue
        rules.append((glob_to_regex(pattern), {str(k): str(v) for k, v in values.items()}))
    return rules


def headers_for(path: str, rules) -> dict[str, tuple[str, str]]:
    """Merge every matching rule. Later rules win, as they do on Netlify.

    Returns {lowercase name: (original name, value)}.
    """
    merged: dict[str, tuple[str, str]] = {}
    for regex, values in rules:
        if regex.match(path):
            for name, value in values.items():
                merged[name.lower()] = (name, value)
    return merged


class NetlifyHeaderHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, **EXTRA_MIME}
    rules: list = []  # filled in by main()

    def _netlify_headers(self) -> dict[str, tuple[str, str]]:
        path = unquote(urlsplit(self.path).path)
        return headers_for(path, self.rules)

    def send_header(self, keyword, value):
        # A rule from netlify.toml replaces any header of the same name, e.g. Content-Type.
        if keyword.lower() in self._netlify_headers():
            return
        super().send_header(keyword, value)

    def end_headers(self):
        for name, value in self._netlify_headers().values():
            super().send_header(name, value)
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--port", type=int, default=8888)
    parser.add_argument("--dir", type=Path, default=REPO / "site", help="folder to serve (default: site/)")
    parser.add_argument("--toml", type=Path, default=REPO / "netlify.toml", help="netlify.toml to read headers from")
    args = parser.parse_args(argv)

    site = args.dir.resolve()
    if not site.is_dir():
        print(f"error: {site} does not exist. Run `python scripts/build.py` first.", file=sys.stderr)
        return 1
    if not args.toml.is_file():
        print(f"error: {args.toml} not found", file=sys.stderr)
        return 1

    NetlifyHeaderHandler.rules = load_rules(args.toml)
    handler = functools.partial(NetlifyHeaderHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Serving {site} with {len(NetlifyHeaderHandler.rules)} header rules from {args.toml}")
    print(f"Open http://127.0.0.1:{args.port}/   (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
