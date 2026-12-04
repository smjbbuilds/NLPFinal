# pip requirements files for the Netlify build

Source (fetched 2026-12-04; pip docs v26.3):
- https://pip.pypa.io/en/stable/reference/requirements-file-format/
- https://pip.pypa.io/en/stable/user_guide/
- https://pip.pypa.io/en/stable/cli/pip_install/
- https://spacy.io/usage/models (installing pipeline packages via pip / requirements.txt)
- https://docs.netlify.com/build/configure-builds/manage-dependencies/ (Netlify runs `pip install`)

## Format essentials

- One item per line: a requirement specifier, an archive URL/path, a local project path, a VCS URL, or a supported option.
- UTF-8 by default. `#` starts a comment (whole line, or after whitespace). A trailing `\` continues the line; comments are stripped *after* continuations.
- "You should not rely on the items in the file being installed by pip in any particular order."
- `-r other.txt` includes another requirements file; `-c constraints.txt` applies a constraints file.
- Env vars: only `${VAR}` form (uppercase, braces) is expanded; `$VAR` / `%VAR%` are not.

Global options allowed in the file (each on its own line, affects the whole run):
`-i/--index-url`, `--extra-index-url`, `--no-index`, `-c`, `-r`, `-e`, `-f/--find-links`, `--no-binary`, `--only-binary`, `--prefer-binary`, `--require-hashes`, `--no-require-hashes`, `--pre`, `--all-releases`, `--only-final`, `--trusted-host`, `--use-feature`.
Per-requirement options: `--config-settings`, `--hash`.

## Direct URL requirements (PEP 508 style)

Official example line: `urllib3 @ https://github.com/urllib3/urllib3/archive/refs/tags/1.26.8.zip`.
spaCy docs show exactly this for models:
```text
spacy>=3.0.0,<4.0.0
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
```
spaCy: "Because pipeline packages are valid Python packages, you can add them to your application's `requirements.txt`" and `spacy download` "is mostly intended as a convenient, interactive wrapper ... if you're downloading pipeline packages as part of an automated build process, this only adds an unnecessary layer of complexity." Model versions must match the installed spaCy minor - pick the model release that matches the pinned spaCy (see https://spacy.io/models).

Local wheel paths also work (`./vendor/wheels/en_core_web_sm-X.Y.Z-py3-none-any.whl`) if you want zero network at build.

## Recommended file for this project

```text
# requirements.txt  (repo root = Netlify base dir; installed automatically)
--only-binary=:all:
nltk==3.9.4
spacy==3.8.X                         # pin exact; X = version checked on PyPI
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
jsonschema==4.26.0
```
(Version numbers other than those printed in docs/04 must be verified on PyPI before use.)

## Pinning and repeatability

- User guide: requirements files commonly hold `pip freeze` output "for the purpose of achieving Repeatable Installs ... a pinned version of everything that was installed". Use `python -m pip freeze > requirements.lock.txt` locally after a clean install if you want transitive pins.
- **Constraints files** (`-c`): "only control which version of a requirement is installed, not whether it is installed"; no extras, no editables, must be named. Good for pinning transitive deps without listing them as top-level.
- pip >= 26.2: constraints no longer affect isolated build environments; use `--build-constraint` for those.
- **Hash-checking**: `--require-hashes` - "implied when any package in a requirements file has a `--hash` option" -> then **every** requirement needs a hash.

## Binary-only installs

`--only-binary`: "Do not use source packages ... Accepts either `:all:` to disable all source packages, `:none:` to empty the set, or one or more package names ... Packages without binary distributions will fail to install when this option is used on them."
Why here: spaCy and friends have compiled extensions; a source build on Netlify would be slow or fail. With `:all:`, a missing wheel for the pinned Python fails fast with a clear error instead of compiling for minutes.
`--prefer-binary`: softer - prefers wheels even if a newer sdist exists.
"Pip prefers wheels where they are available."

## Gotchas

- Netlify only auto-installs `requirements.txt` from the **base directory**; there is no documented `PIP_FLAGS` - put options inside the file.
- `--only-binary=:all:` also applies to pure-Python packages that ship only sdists; if one appears, use `--only-binary=:all:` + an exception is not possible in-file; instead name packages explicitly (`--only-binary=spacy,blis,thinc`).
- A direct-URL requirement fetches from GitHub at build time - that's build-time, not runtime, but it is a network dependency. Vendor the wheel to remove it.
- Don't mix `pip freeze` output that contains local `file://` paths into the committed file.
