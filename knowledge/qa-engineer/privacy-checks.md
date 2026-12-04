# Privacy checks: no third-party requests, no analytics, CSP

Source (read 2026-12-04):
- https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP. This now redirects to https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP, which is the page that was read.
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy (directive reference: `connect-src`, `worker-src`, `'wasm-unsafe-eval'`, `<meta>`)
- https://docs.netlify.com/manage/routing/headers/ (how to send headers from Netlify)
- https://playwright.dev/python/docs/network (request monitoring; see playwright-python.md)

## Goal for this app **[PROJECT]**
The site is static (Netlify, no functions). The "Analyze your own message" text never leaves the browser. That means: zero requests to hosts other than the site's own origin, no analytics, no fonts or CDNs, no cookies or storage of message text.

## CSP basics **[DOC]**
- Deliver the policy in the `Content-Security-Policy` **response header**, "on all responses to all requests, not just the main document". A `<meta http-equiv="Content-Security-Policy">` tag also works and suits static SPAs, but it "does not support all CSP features". A **report-only** policy "cannot be delivered in a `<meta>` element". Prefer the header; frame-ancestors is also generally ignored in `<meta>`, but the pages read here did not state that, so verify it on the frame-ancestors page before relying on it.
- Multiple policies (header + `<meta>`, or repeated headers) can "only further restrict". The strictest directive wins, for example `connect-src 'none'`.
- The syntax is a list of directives separated by `;`. `default-src` is the fallback for the other fetch directives. A source list is `'none'` or source expressions (`'self'`, hosts, schemes, nonces, hashes).
- `connect-src` restricts `fetch`/XHR/WebSocket ("URLs which can be loaded using script interfaces"). This is the directive that stops exfiltration of typed text.
- `worker-src` covers `Worker`/`SharedWorker`/`ServiceWorker` scripts. The Pyodide worker needs it.
- If a policy has `default-src` or `script-src`, inline scripts and `eval()`/`new Function()` are blocked. WebAssembly compilation is blocked too unless you add `'wasm-unsafe-eval'`, which MDN calls "a much safer alternative to `'unsafe-eval'`". Pyodide needs `'wasm-unsafe-eval'`. Check whether it also needs `'unsafe-eval'` in the Pyodide version you use, and test this with the policy enforced.
- `frame-ancestors 'none'` blocks embedding (clickjacking) and is a more flexible replacement for `X-Frame-Options`.
- Test first with `Content-Security-Policy-Report-Only`: it is not enforced, and violations are only reported.

Candidate policy **[PROJECT, must be tested]**:
```
default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:;
connect-src 'self'; img-src 'self' data:; style-src 'self'; font-src 'self';
object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
```

## Sending it from Netlify **[DOC]**
Either a `_headers` file in the **publish directory**, or `[[headers]]` in `netlify.toml`:
```toml
[[headers]]
  for = "/*"
  [headers.values]
    Content-Security-Policy = "default-src 'self'; connect-src 'self'; ..."
    Referrer-Policy = "no-referrer"
```
Netlify notes: custom headers apply only to files Netlify serves itself (not proxied or function responses). Header rules apply to all deploy contexts unless you use the documented copy-per-context workaround.

## Checks to automate
1. **Static scan (pytest)** over `dist/**/*.html|js|css`: no `http://` or `https://` URLs except an allow-list (for example the dataset attribution link in an `<a href>`, which is only fetched if the user clicks). Fail on known tracker hosts and keywords: `google-analytics`, `googletagmanager`, `gtag(`, `plausible`, `segment`, `hotjar`, `fonts.googleapis`, `cdn.jsdelivr`, `unpkg`.
2. **Runtime (Playwright)**: record every request from page load through one full analysis. Assert all `http(s)` hosts are `127.0.0.1`/`localhost`. Create the context with `service_workers="block"` so nothing is hidden.
3. **Storage**: after analysis, `localStorage`, `sessionStorage`, `document.cookie` and IndexedDB hold no message text. Search for a unique canary string such as `CANARY-7f3a` that you typed in.
4. **Header check on deploy**: `curl -sI https://<site>/ | grep -i content-security-policy`, and the same for a `.js` and a `.wasm` URL ("all responses").
5. **CSP actually enforced**: in Playwright, listen for `page.on("console")` messages containing "Content Security Policy" and fail on any. Also run one negative test: inject `fetch("https://example.com")` via `page.evaluate` and expect it to be blocked or rejected.
6. **Referrer**: `Referrer-Policy: no-referrer` so that clicking the external attribution link leaks no page URL. This is a standard header. Its MDN page was not re-read for these notes.

## Gotchas
- A local `python -m http.server` sends **no** CSP header, so local Playwright runs don't test the CSP. Either test against `netlify dev` / a deploy preview, or inject the header with `page.route(..., route.fulfill(response=route.fetch(), headers={...}))`.
- Blocking does not prove there was no attempt. Assert on recorded requests **and** on CSP violation messages.
- Workers built from `blob:` URLs need `blob:` in `worker-src` (or `script-src`, as the fallback).
- If you use both a `<meta>` CSP and a Netlify header, both are enforced, and the stricter one wins. Keep them identical, or use only one.
