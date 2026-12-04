---
name: netlify-deploy
description: Configure and verify the Netlify deploy for Client Inbox Triage - netlify.toml with PYTHON_VERSION, build command and publish folder, caching and MIME headers for .wasm/.mjs/.whl/.json, a same-origin CSP that allows Pyodide, and a deploy checklist. Use when touching netlify.toml or deploying.
---

# Netlify deploy

Reference: `knowledge/netlify-engineer/`. Architecture: `docs/04-netlify-architecture.md`.

## Netlify's limits
- Netlify runs Python **only at build time**.
- Functions: JS/TS/Go only. Edge Functions: JS/TS only. **Neither is used here.**

## `netlify.toml` essentials
```toml
[build]
  command = "python scripts/build.py"
  publish = "site"
[build.environment]
  PYTHON_VERSION = "3.12"
```
- Netlify auto-installs `requirements.txt` at the repo root.
- **Headers:**
  - `/pyodide/*`: `Cache-Control: public, max-age=31536000, immutable`.
  - `*.wasm` → `application/wasm`.
- **CSP:** `default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:; connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-src 'self'`. Test it, because Pyodide may need `'unsafe-eval'`. Document any loosening.

## Deploy checklist
1. Local: `pip install -r requirements.txt && python scripts/build.py`, then `python -m http.server -d site`.
2. Check that Pyodide's largest file (`pyodide.asm.wasm`, about 9.6 MB) is under Netlify's 10 MB comfort line.
3. Connect the repo in Netlify (Add new project → Import from Git). The settings come from `netlify.toml`.
4. On the deploy preview: the queue renders, Analyze works, and DevTools shows no requests to other hosts.
