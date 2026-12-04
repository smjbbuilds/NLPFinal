# netlify.toml - file-based configuration reference

Source (fetched 2026-12-04):
- https://docs.netlify.com/build/configure-builds/file-based-configuration/
- https://docs.netlify.com/build/configure-builds/overview/
- https://docs.netlify.com/manage/routing/headers.md (custom headers)
- https://docs.netlify.com/build/environment-variables/overview.md (override rules)
- https://docs.netlify.com/build/caching/caching-overview.md (default cache headers)

## Location and schema

- Normally at the **repo root**. If elsewhere, set base or package directory so Netlify finds it.
- All paths in the file are **absolute paths relative to the base directory** (root `/` by default).
- Optional schema for editor validation (ignored at build):
  `"$schema" = "https://open-api.netlify.com/netlify.schema.json"`
- Not comprehensive: some settings are UI/CLI/API only.

## [build]

The build command runs in **Bash**, so `&&`, `export`, `$VAR` work inside `command`.

| key | meaning |
|---|---|
| `base` | dir where deps are installed + command runs; default repo root |
| `publish` | dir with deploy-ready files (relative to base) |
| `command` | build command |
| `environment` | build env vars (inline table) |
| `processing` | post-processing (e.g. `[build.processing.html] pretty_urls = true`) |
| `ignore` | custom command deciding whether to skip a build |

```toml
[build]
  command = "python scripts/build_site.py"
  publish = "site"

[build.environment]
  PYTHON_VERSION = "3.12"
```

`$VAR` inside toml values is **not** expanded (`key = "$X"` stays literal), except for signed proxy redirects. Workaround documented: `sed` the toml in the build command - works only for `[[headers]]`/`[[redirects]]` because those are read after the build.

## Deploy contexts

Context-aware keys: `[build]`, `[[plugins]]`. **Not** `[[headers]]` or `[[redirects]]`.
Precedence (most specific wins):
1. `netlify.toml` overrides UI for the same property.
2. `[build]` applies to all contexts unless overridden.
3. `[context.production]`, `[context.deploy-preview]`, `[context.branch-deploy]`, `[context.dev]` override `[build]`.
4. `[context.<branchname>]` (quote names with `/`: `[context."feat/x"]`) is most specific.

Only keys set explicitly are overridden; others inherit.

```toml
[context.deploy-preview]
  command = "python scripts/build_site.py --limit 50"
[context.deploy-preview.environment]
  TRIAGE_MODE = "preview"
```

## Precedence: UI vs file vs env vars

- `netlify.toml` setting beats the UI setting for the same property.
- Base dir in a root-level toml overrides UI.
- **Env vars set in `netlify.toml` override env vars with the same key set in UI/CLI/API.**
- toml env vars reach **builds only** - not Functions/Edge Functions/Server. Scopes can only be set in UI/CLI/API.
- Env var key rules: alphanumeric + `_`, first char a letter; key <= 255 chars, value <= 5,000 chars.
- Netlify sets `CI=true` in builds.

## [[headers]]

```toml
[[headers]]
  for = "/pyodide/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
```
- `for` supports wildcards `*` anywhere in a segment and `:placeholder` at segment start (not both in one segment).
- Multi-value headers: TOML multiline string; collapsed to one comma-joined header.
- Headers are **global** (no per-context). Per-context workaround: keep files like `custom-headers/_previewHeaders` and append `&& cp custom-headers/_previewHeaders site/_headers` to that context's command.
- Alternative: a `_headers` file in the **publish dir** (must end up in the deployed folder).
- Headers apply only to files served from Netlify's store - not to function/edge/proxy responses.
- Ignored/reserved: `Accept-Ranges, Age, Allow, Alt-Svc, Connection, Content-Encoding, Content-Length, Content-Range, Date, Location, Server, Set-Cookie (may be overridden), Trailer, Transfer-Encoding, Upgrade`. `Content-Type` and `Cache-Control` are **not** on that list.
- Default static-asset headers when you set nothing:
  `Cache-Control: public, max-age=0, must-revalidate` and
  `Netlify-CDN-Cache-Control: public, s-maxage=31536000, must-revalidate` (CDN copy invalidated on every deploy).

## [[redirects]]

```toml
[[redirects]]
  from = "/old-path"
  to = "/new-path"
  status = 301        # default 301; 200 = rewrite
  force = false       # true = apply even if a file exists at `from` (shadowing; same as `!`)
```
Also: `query`, `conditions` (Language/Country/Role/Cookie), `signed`, `[redirects.headers]`. Redirects are global (not context-aware).

## Other sections (not needed here)
`[functions]` (directory, node_bundler, included_files), `[dev]` (Netlify Dev; no `environment` - use `[context.dev.environment]`), `[[plugins]]`, `[[integrations]]`, `[server]` (Netlify Server, Node), `[template]`.

## Gotchas

- Unprocessable redirect/header rules do **not** fail the deploy; they show near the end of the deploy log and in the deploy summary. Read it.
- `publish` is relative to `base`, not to the toml file.
- Putting secrets in toml commits them to git; use the UI for secrets.
- `[dev]` does not run in Bash.
