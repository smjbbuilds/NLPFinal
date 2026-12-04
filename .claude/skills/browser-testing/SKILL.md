---
name: browser-testing
description: Test the built Client Inbox Triage site in a real browser with Playwright - queue renders sorted by priority, charts and provenance badges present, Resources and About reachable, Pyodide worker boots and the analyze box returns scores, no requests to outside hosts, no console errors. Use when verifying the front end or a deploy.
---

# Browser testing

Reference: `knowledge/qa-engineer/playwright-python.md`.

## Setup
- Serve the built folder with `python -m http.server 8765 -d site`.
- Use the pre-installed Playwright Chromium (`chromium.launch()`). Do not reinstall browsers. Run with `--trace off`.

## Checks
1. The inbox lists 300 tickets, ordered by `priority_score` descending. The first row's band is critical or high.
2. Badges NLTK, spaCy and NLTK + spaCy are all present, and so is the legend.
3. The charts render as SVG with an accessible name.
4. Resources is linked from the header or footer. It lists the official docs, the GitHub repo and the guide link. About names SMJB Implementation Group and Sade Bobb.
5. **Analyze box:**
   - type "This is URGENT!!! Our site is down and we lose money every hour."
   - wait (up to 120 s on first load) for the result;
   - expect band critical or high, and a negative VADER compound.
6. **No outside hosts:** record every request (`page.on("request")`) and assert that every host is `localhost`.
7. No `console.error` or `pageerror` events.
8. At a 375 px viewport, nothing overflows horizontally.
