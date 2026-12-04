# Build and deploy limits (as documented)

Source (fetched 2026-12-04):
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md
- https://docs.netlify.com/deploy/deploy-overview.md
- https://answers.netlify.com/t/support-guide-how-long-should-netlify-builds-take/151 (official Netlify Support Guide, "Last updated by Netlify Support in July 2025")
- https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/credit-based-pricing-plans.md
- https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/billing-faq-for-credit-based-plans.md
- https://docs.netlify.com/build/environment-variables/overview.md

Only numbers stated in those pages are recorded here. If a number is not here, it was not found.

## Build time

- docs.netlify.com did **not** state a build timeout in any page read.
- Netlify Support Guide (forum, staff post): "You should count on your builds having only **15 minutes** to complete their build command." Post-processing/upload time is added on top. Manual (CLI) deploys "don't have a build time limit because there is no build step".
- Same guide: when load is high, builds on Starter/Pro may **queue up to 15 minutes**; "Your build is guaranteed only **4 CPUs and 8 GiB memory**."
- Rapid pushes: only the first and the newest build actually run; intermediate ones become "skipped".

## Concurrency and queues

Credit-based plans (all new accounts since 2025-09-04), from the pricing-plans doc:
- **Free**: 1 concurrent build ("only 1 build can run at the same time" for the whole team).
- **Personal**: 1 included; add-ons available ($40/month each per the doc).
- **Pro**: 3 included; more at $40/month each.
(The doc's two tables word the Personal/Pro caps slightly differently; check the live pricing page before quoting a cap.)

Queue types (troubleshooting doc): **system queue** (platform capacity), **team queue** (team concurrent-build cap; "Enqueued: Awaiting Capacity"), **context queue** (same deploy context builds run sequentially; newest wins, others skipped).

## Credits (credit-based plans)

From the billing FAQ table: **15 credits per production deploy**; bandwidth 20 credits/GB; compute 10 credits/GB-hour; Free plan has 300 monthly credits (pricing doc). Deploy Preview / branch deploy credit cost was not stated in the pages read.

## Deploy size / files

- "Netlify doesn't have a limit on the number of files per deploy" but **54,000 files per directory** max - more and the deploy fails.
- "Files over **10 MB** in size are not well-supported by our CDN and may fail to upload ... causing your entire deploy to fail." Relevant to Pyodide: check sizes of `pyodide.asm.wasm`, the stdlib zip and any `.whl` you self-host; split or host elsewhere if any exceed 10 MB.
- Sites with tens of thousands of HTML files: long processing, not a failure.
- Post-processing failures retry up to 4 times before failing the deploy.
- Failed and canceled deploys older than 6 months are deleted automatically.

## Env vars
Keys <= 255 chars, values <= 5,000 chars.

## Functions / Edge (for completeness; this project uses neither)
Functions: sync 60 s, scheduled 30 s, background 15 min, 1024 MB default memory, 6 MB buffered payload, 20 MB streamed. Edge: 20 MB compressed code, 512 MB memory, 50 ms CPU/request, 40 s response-header timeout. See `functions-cannot-run-python.md`.

## Implications for this project

- Keep the Python build well under 15 minutes: pin wheels (no source builds), use `nlp.pipe` with disabled unused components, small `n_process`.
- On Free plan builds are serialized team-wide - avoid many pushes in a row.
- Measure Pyodide asset sizes against the 10 MB guidance before deploying.

## Gotchas

- The 15-minute figure comes from the forum, not the docs site; Netlify can change it per account (support can raise it).
- `CI=true` is set in builds; some tools turn warnings into errors under CI.
- Don't name the build command literally `build` - troubleshooting doc says it fails with a strange log.
