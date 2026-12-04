# Deploys, Deploy Previews, branch deploys, Netlify CLI, deploy logs

Source (fetched 2026-12-04):
- https://docs.netlify.com/deploy/deploy-types/deploy-previews.md
- https://docs.netlify.com/deploy/deploy-types/branch-deploys.md
- https://docs.netlify.com/deploy/deploy-overview.md
- https://docs.netlify.com/deploy/create-deploys.md
- https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli/ (redirect target of https://docs.netlify.com/cli/get-started/)
- https://cli.netlify.com/commands/deploy/
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md

## Atomic deploys

Every deploy is a full new version; Netlify uploads only changed files and switches atomically. Each deploy also gets a permanent permalink `<deployid>--<site>.netlify.app`.

## Deploy Previews

- Built automatically for pull/merge requests (GitHub, GitLab, Bitbucket, Azure DevOps, Cursor Origin) and for Agent Runner runs. Base branch must be production or a branch with branch deploys enabled.
- URL: `deploy-preview-<PR#>--<site>.netlify.app` (agent runs: `agent-<id>--<site>.netlify.app`). 404 until the first preview build finishes.
- Toggle: Project configuration > Developer settings > Continuous deployment > Branches and deploy contexts.
- Context name `deploy-preview` -> use `[context.deploy-preview]` in toml.
- Netlify adds `X-Robots-Tag: noindex` to Deploy Previews.
- Fork PRs follow the site's untrusted deploys policy.

## Branch deploys

- Off by default; enable for specific branches (wildcards like `features/*`) or All.
- URL: `<branch>--<site>.netlify.app`. Context `branch-deploy` or `[context.<branch>]`.
- The **latest** deploy of each branch does **not** get `noindex` - protect with password/private project if needed.

## Deploy contexts

`production`, `deploy-preview`, `branch-deploy`, `preview-server`, `dev`, plus branch names. Only explicitly set options are overridden.

## Netlify CLI

Install (Node.js >= 18.14.0): `npm install -g netlify-cli` (in CI prefer `npm install netlify-cli --save-dev`). Auth: `netlify login` or `NETLIFY_AUTH_TOKEN`; link: `netlify link` (writes `.netlify/state.json`) or `NETLIFY_SITE_ID`.

```bash
netlify build                           # run the build locally like Netlify (uses netlify.toml + UI env vars)
netlify build --dry                     # list stages without running
netlify build --context deploy-preview  # use that context's settings/env
netlify deploy                          # DRAFT deploy (unique draft URL); builds locally first
netlify deploy --no-build --dir=site    # upload already-built folder
netlify deploy --alias=pr-test          # predictable draft subdomain (<=37 chars)
netlify deploy --prod                   # production
netlify deploy --remote                 # build on Netlify instead of locally
netlify deploy --allow-anonymous --dir ./site --no-build   # no account; claim within 1 hour
DEBUG=* netlify deploy                  # verbose
```
Deploy dir lookup order: CLI flags > `netlify.toml` at project root > UI settings. Paths are relative to the current dir (a leading `/` means filesystem root).

**Important caveat for this project:** `netlify build` locally runs *your* Python, not the Noble image's. Locally it does not reproduce Netlify's automatic `pip install` environment exactly - match `PYTHON_VERSION` and install `requirements.txt` yourself first. Docs also warn that local vs Netlify Node version mismatches cause errors (the CLI itself is Node).

## Deploy logs

- On every deploy's detail page: build image details, dependency caching, full stdout of the build command, plugin output, success/failure.
- Deploy summary (successful deploys): files uploaded, header/redirect rule status, functions count. **Invalid header/redirect rules are reported here but do not fail the deploy.**
- Private-repo sites: logs visible to site members; public repos: configurable "Deploy log visibility".
- "Why did it fail?" AI diagnosis is free; "Fix with agent" uses credits.
- Retry with **Clear cache and deploy site** when dependency caching is suspect.

## Checklist when a deploy fails

1. Read the log top-down: Python version line, `pip install` output, then the build command output.
2. Reproduce locally with the same Python + `pip install -r requirements.txt` + the exact build command.
3. Check publish dir exists and contains `index.html` ("Page not found" usually = wrong publish dir).
4. Check the deploy summary for rejected header rules.

## Gotchas

- Manual (CLI) deploys don't run the Netlify build command and have no build time limit.
- `netlify deploy` without `--prod` never touches production.
- Case-sensitive filesystem on Netlify; macOS/Windows case mismatches break paths only after deploy.
