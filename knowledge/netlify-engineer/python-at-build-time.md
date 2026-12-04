# Python at build time on Netlify

Source (fetched 2026-12-04):
- https://docs.netlify.com/build/configure-builds/manage-dependencies/
- https://docs.netlify.com/build/configure-builds/available-software-at-build-time/
- https://docs.netlify.com/build/configure-builds/overview/ (build image selection)
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md (build cache)
- https://www.netlify.com/blog/announcing-configurable-python-versions-in-netlify-builds/ (Oct 2024)
- https://github.com/netlify/build-image (archived)

## Build image

- "Our current build is based on Ubuntu version **24.04 (Noble Numbat)**."
- Build image is chosen per site: Project configuration > Developer settings > Continuous deployment > Build image selection.
- Exact versions used by a build are printed in the **deploy log**.
- `github.com/netlify/build-image` was archived on **2023-01-25** (last public image `focal`, Ubuntu 20.04). Code moved private; README points to the docs page. Do not use its `included_software.md` for current versions.

## Default Python version

Available-software table, Python row (verbatim):

| | Default version | Available versions | Set the version using |
|---|---|---|---|
| Python | `3.x` | Any official Python version | Build environment variable `PYTHON_VERSION`, `Pipfile` file, or `runtime.txt` file |

So the docs give **no exact minor**. Practical rule: **always pin `PYTHON_VERSION`** and confirm in the deploy log.
(Unofficial evidence only: a 2024 GitHub issue reported builds moving to Python 3.13 by default. Treat as unverified.)

Note: Netlify docs say Node, Ruby, Go and Yarn are **pinned** to the image default on a site's first build; Python is **not** in that list, so an unpinned Python can change when the image default changes.

## How to choose the version (official list)

1. `PYTHON_VERSION` build env var (UI or `netlify.toml`):
   ```toml
   [build.environment]
     PYTHON_VERSION = "3.12"
   ```
2. `runtime.txt` in the base dir - "must include the version number only: `x.y`, with no trailing newline".
   ```bash
   printf '3.12' > runtime.txt   # printf, not echo, to avoid the newline
   ```
3. `Pipfile` (Pipenv `python_version`) in the base dir.

`.python-version` is **not mentioned** in Netlify's docs - do not rely on it.
Precedence between the three is not documented; use exactly one (prefer `PYTHON_VERSION` in `netlify.toml`, which also overrides a UI value).

Blog (Oct 2024): previously only Python 2.7 and 3.8 were supported; now "any version" via `PYTHON_VERSION`. A forum thread title ("Deploy is building python from source...") suggests non-preinstalled versions may be installed during the build and add minutes - watch build time in the log.

## Dependencies

- **pip**: commit `requirements.txt` in the **base directory**; Netlify "will use [it] to install your dependencies by running `pip install`" before your build command. Docs point to pip's requirements-file-format reference.
- **Pipenv**: commit `Pipfile` (+ `Pipfile.lock` for exact versions); Netlify runs `pipenv install`.
- Executables from installed deps are on `PATH` for the rest of the build.
- pip version "corresponds with the installed Python version"; Pipenv defaults to latest.
- No documented `PIP_FLAGS`-style variable for Python (npm/yarn/pnpm/bun have `*_FLAGS`). Put extra pip options **inside `requirements.txt`** (e.g. `--only-binary=:all:` on its own line) or run your own `pip install` in the build command.

## Caching

- "After the initial build, we'll cache the dependencies"; a changed requirement re-runs the install, but cached deps may be kept if they still satisfy it.
- Which dirs are cached is defined by `$NETLIFY_CACHE_DIR` in the image's `run-build-functions.sh` (no longer public). Pip cache behaviour is **not** documented specifically.
- Fix weird failures with **Deploys > Trigger deploy > Clear cache and deploy site** ("Retry without cache").
- Cache keys: production branch cache; branch deploys and Deploy Previews get their own cache, falling back to production's on first build.

## Other software on the image (from the table)

Node `24` default (nvm), Ruby `3.x`, Go `1.x`, PHP 7.4-8.3, Java `25`, Deno `1.x`, Bun `1.x`, GNU Make 4.3, libvips 8.15.1, Hugo/Zola any version, pip/Pipenv per Python. Rust/Swift not preinstalled by default.

## Gotchas

- `runtime.txt` with a trailing newline is explicitly disallowed.
- Build resources are limited (forum guide: guaranteed 4 CPUs / 8 GiB) - keep spaCy `n_process` small.
- `requirements.txt` must be in the **base dir**, not a subfolder like `scripts/`.
- Large wheels (spaCy + the `en_core_web_sm` model wheel) download on every uncached build; pin exact versions so the cache stays valid.
