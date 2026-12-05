# Deploying Client Inbox Triage to Netlify

The site is static. Netlify runs `scripts/build.py` once per deploy, which writes `site/data/*.json`, and then serves the `site/` folder. Nothing runs on a server. The browser runs Python (NLTK through Pyodide) from files on the same site.

Architecture and the reasons behind it: `docs/04-netlify-architecture.md`. Config: `netlify.toml` at the repo root.

## 1. First-time setup on Netlify

1. Sign in at https://app.netlify.com.
2. Click **Add new project**, then **Import an existing project**.
3. Choose **GitHub** and authorize Netlify if asked.
4. Pick the repository **smjbbuilds/NLPFinal**.
5. On the settings screen, do not change anything. Netlify reads the build command, publish folder and Python version from `netlify.toml`:
   - Build command: `python scripts/build.py`
   - Publish directory: `site`
   - `PYTHON_VERSION = 3.12`
   - Netlify installs `requirements.txt` with pip before the build command runs.
6. Click **Deploy**. The first build takes a few minutes. Open the **Deploy log** to follow it.
7. When the deploy finishes, open the site URL (`https://<your-site>.netlify.app`) and run the checklist in section 5.

Later pushes to the default branch deploy automatically. Pull requests get a Deploy Preview at `deploy-preview-<PR#>--<site>.netlify.app`. Docs: https://docs.netlify.com/deploy/deploy-types/deploy-previews/

Docs for the setup flow: https://docs.netlify.com/build/configure-builds/file-based-configuration/ and https://docs.netlify.com/deploy/deploy-overview/

## 2. Run it locally

```bash
# Python 3.12 is the target. Use the repo venv, or any 3.12 environment.
pip install -r requirements.txt
python scripts/build.py                 # writes site/data/*.json

python scripts/serve_site.py --port 8888
# open http://127.0.0.1:8888/
```

`scripts/serve_site.py` serves `site/` and adds the same headers that `netlify.toml` sets (CSP, Cache-Control, the WASM and module MIME types). `python -m http.server` sends none of them, so use `serve_site.py` to test the CSP and Pyodide. It binds to 127.0.0.1 only.

To check the exact Netlify build with the Netlify CLI: `netlify build` (https://cli.netlify.com/commands/deploy/). Locally, your Python is used, not Netlify's image, so match Python 3.12 and install `requirements.txt` first.

## 3. Build fallback

Netlify's build can fail when NLTK or spaCy cannot run on its image. The site must not go down in that case, so:

- `site/data/*.json` is **committed**. The build writes new JSON over it. If the Python steps cannot run, `scripts/build.py` keeps the committed JSON, prints a loud `WARNING` in the deploy log, and the deploy still succeeds.
- Read the deploy log for that `WARNING`. A deploy with the warning serves the last committed data, not the data from the current CSV.
- A build that writes partial or invalid JSON fails instead of deploying it. The schema check runs before the files are replaced.

The fallback behaviour is set by the build script (`scripts/build.py`, owned by the build-pipeline engineer). If the warning is missing from a deploy that should have failed, check that script before trusting that deploy.

## 4. What the config does

| Setting | Where | Why |
|---|---|---|
| `command = "python scripts/build.py"` | `netlify.toml` `[build]` | Netlify runs this in Bash after `pip install -r requirements.txt`. https://docs.netlify.com/build/configure-builds/file-based-configuration/ |
| `publish = "site"` | `netlify.toml` `[build]` | The folder that gets deployed. |
| `PYTHON_VERSION = "3.12"` | `netlify.toml` `[build.environment]` | Netlify only documents the default as "3.x". Pinning it keeps spaCy and NLTK wheels available. https://docs.netlify.com/build/configure-builds/manage-dependencies/ |
| `/pyodide/*`, `/nltk_data/*`: 7 days, `must-revalidate` | `[[headers]]` | Big files (about 15 MB) are cached by the browser. The paths are not versioned, so we revalidate weekly instead of marking them `immutable`. https://docs.netlify.com/build/caching/caching-overview/ |
| `*.wasm`: `application/wasm` | `[[headers]]` | Needed for WebAssembly streaming compilation. |
| `*.mjs`: JavaScript MIME; `*.whl`: zip | `[[headers]]` | Pyodide loads ES modules in a module worker. |
| `/data/*`: `max-age=0, must-revalidate` | `[[headers]]` | Regenerated each deploy, so visitors always revalidate. |
| `/*`: CSP, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff` | `[[headers]]` | Same-origin only. `'wasm-unsafe-eval'` lets Pyodide compile WebAssembly. `frame-ancestors 'self'` stops other sites framing the app. The displaCy frames are `srcdoc` iframes, which inherit this policy. |

Header rules are not per deploy context: Deploy Previews get the same CSP as production. Netlify reports invalid header rules in the deploy summary, and they do not fail the deploy. https://docs.netlify.com/manage/routing/headers/

## 5. Post-deploy checklist

Run these on the production URL, and on a Deploy Preview URL when a PR changes the front end or the build.

1. **Queue renders.** The home page shows the ticket queue with priority bands. The data came from `/data/tickets.json`.
2. **Analyze works.** Paste a message and click Analyze. The first run loads Pyodide (several MB); the status shows progress. The result shows the NLTK scores.
3. **No outside requests.** In DevTools → Network, reload and click Analyze. Every request is to the site's own host. Nothing goes to jsDelivr, PyPI or GitHub.
4. **No CSP errors.** DevTools → Console has no `Content-Security-Policy` violations.
5. **Headers.** Check them with curl:

   ```bash
   curl -sI https://<your-site>.netlify.app/pyodide/v314.0.8/pyodide.asm.wasm | grep -iE 'content-type|cache-control'
   # expect: content-type: application/wasm
   #         cache-control: public, max-age=604800, must-revalidate

   curl -sI https://<your-site>.netlify.app/data/tickets.json | grep -i cache-control
   # expect: cache-control: public, max-age=0, must-revalidate

   curl -sI https://<your-site>.netlify.app/ | grep -iE 'content-security-policy|referrer-policy|x-content-type-options'
   ```

6. **Deploy log.** No `WARNING` from the build (section 3), and the deploy summary lists no rejected header rules.

Netlify header docs: https://docs.netlify.com/manage/routing/headers/ · Troubleshooting: https://docs.netlify.com/build/configure-builds/troubleshooting-tips/

## 6. Limits

- **Python runs only at build time.** Netlify runs the Python in `scripts/build.py` during the build. Nothing runs Python on a request. The browser runs Python through Pyodide.
- **No Netlify Functions.** Functions support TypeScript, JavaScript and Go only (https://docs.netlify.com/build/functions/overview/). Edge Functions are also TypeScript/JavaScript (https://docs.netlify.com/build/edge-functions/overview/). This project uses neither.
- **File size.** Netlify says files over 10 MB are "not well-supported by our CDN and may fail to upload", and that can fail the whole deploy (https://docs.netlify.com/build/configure-builds/troubleshooting-tips/). The largest file is `pyodide.asm.wasm`, 9,597,892 bytes for Pyodide 314.0.8, which is under the limit but close. Check sizes before upgrading Pyodide:

  ```bash
  find site -type f -size +9M -exec ls -l {} \;
  ```

- **File count.** Netlify allows up to 54,000 files per directory (https://docs.netlify.com/deploy/deploy-overview/). This site has far fewer.
- **Build time.** Netlify documents no timeout on docs.netlify.com. A support-forum guide says to plan for about 15 minutes (https://answers.netlify.com/t/support-guide-how-long-should-netlify-builds-take/151). Keep the build to a few minutes. Free plans run one build at a time.
- **Pyodide and spaCy.** spaCy is not in Pyodide's package list, so the browser has NLTK only. The entity and displaCy results come from the build (https://pyodide.org/en/stable/usage/packages-in-pyodide.html).
