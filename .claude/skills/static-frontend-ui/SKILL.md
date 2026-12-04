---
name: static-frontend-ui
description: Build the Client Inbox Triage static front end in plain HTML, CSS and JavaScript with no framework, no CDN and no tracking - priority-sorted queue, ticket detail, analyze box, Resources and About pages, accessible and XSS-safe. Use when writing or reviewing UI code.
---

# Static front end rules

Reference: `knowledge/frontend-engineer/`.

## Stack
- Plain `site/index.html` and `site/resources.html`, `site/css/app.css`, and ES modules in `site/js/`.
- No build tool, no framework, no third-party scripts, fonts or analytics. Everything is served from the Netlify site.

## Safety
- Ticket and user text is untrusted. Use `textContent` and `createElement`; never use `innerHTML` with data.
- displaCy HTML follows the `displacy-rendering` rules.

## Accessibility
- Never use color alone. Every band badge shows its word (Critical / High / Medium / Low).
- Contrast is at least 4.5:1 for text and 3:1 for UI parts.
- Analysis results appear in an `aria-live="polite"` region.
- Controls are keyboard-usable, with visible focus.

## Provenance
- Every result block carries a badge: **NLTK**, **spaCy** or **NLTK + spaCy**.
- A legend near the top explains the three badges.

## Required pages and sections
- Header with nav (Inbox · Analyze · Insights · Resources · About).
- A footer link to Resources.
- About: "Built by an AI agent team for SMJB Implementation Group by Sade Bobb."

## Behavior
- Load data with `fetch("data/tickets.json")`. Show an error state if it fails.
- Sort by `priority_score` descending by default. Filters: band, queue, entity group.
- Must work on a 375 px-wide screen.
