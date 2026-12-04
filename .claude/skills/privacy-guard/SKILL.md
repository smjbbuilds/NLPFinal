---
name: privacy-guard
description: Protect client data in Client Inbox Triage - text typed in the analyze box never leaves the browser, only the licensed synthetic sample ships, fixtures contain no real PII, no analytics or third-party requests, CSP enforces same-origin. Use when handling data, adding network calls, or reviewing a change for privacy.
---

# Privacy guard

This tool will be pointed at real client inboxes. The rules:

1. **The analyze box runs fully in the browser** (Pyodide). No `fetch`, beacon or log carries the user's text.
2. **No third-party requests:** no CDN, fonts, analytics or error trackers. The CSP is `default-src 'self'`.
3. **Committed data:** only the licensed synthetic sample and hand-written test cases are committed. Real client exports stay local (in `.gitignore`: `data/private/`).
4. **Fixtures and docs** use made-up names (Acme Corp, Maria Lopez) and fake IDs. Never use real emails or phone numbers.
5. **Licence:** the sample is **CC BY-NC 4.0**. Show the attribution on the Resources page, and never ship it in a paid deployment.
6. **When reviewing a change**, grep for `fetch(`, `http://`, `https://` and `navigator.sendBeacon`. Every outside URL must be a plain `<a href>` link on the Resources page, never a resource load.
