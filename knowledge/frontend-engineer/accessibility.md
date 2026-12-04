# Accessibility for the triage inbox (WCAG 2.2, live regions, sortable table)

Source (fetched 2026-12-04):
- https://www.w3.org/TR/WCAG22/ (W3C Recommendation 12 December 2024)
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Guides/Live_regions (current MDN path)
- https://www.w3.org/WAI/ARIA/apg/patterns/table/examples/sortable-table/

## WCAG 2.2 criteria that matter here (quoted)

| SC | Level | Text |
|---|---|---|
| 1.4.1 Use of Color | A | "Color is not used as the only visual means of conveying information, indicating an action, prompting a response, or distinguishing a visual element." |
| 1.4.3 Contrast (Minimum) | AA | Text contrast "at least 4.5:1"; "Large-scale text and images of large-scale text have a contrast ratio of at least 3:1"; incidental/decorative/inactive text has no requirement. Large-scale = "at least 18 point or 14 point bold". |
| 1.4.11 Non-text Contrast | AA | UI components and states, and meaningful graphics: "at least 3:1 against adjacent color(s)". |
| 1.3.1 Info and Relationships | A | Structure conveyed visually must be programmatically determinable (real `<table>`, `<th>`, labels). |
| 2.4.7 Focus Visible | AA | "Any keyboard operable user interface has a mode of operation where the keyboard focus indicator is visible." |
| 2.4.11 Focus Not Obscured (Minimum) | AA (new in 2.2) | Focused component "is not entirely hidden due to author-created content" (watch sticky headers). |
| 2.5.8 Target Size (Minimum) | AA (new in 2.2) | Pointer targets "at least 24 by 24 CSS pixels" (or spacing/equivalent exceptions). Filter chips! |
| 4.1.3 Status Messages | AA | Status messages "can be programmatically determined through role or properties" so AT can present them without focus. |

Contrast ratio = (L1 + 0.05) / (L2 + 0.05) (WCAG definition).

## Urgency color bands without failing 1.4.1 (PROJECT-SPECIFIC)

Every band shows **text + shape/icon**, not color alone. Ratios computed with the WCAG formula:

| Band | Badge text / background | Ratio | Extra non-color cue |
|---|---|---|---|
| Critical | `#ffffff` on `#a50e0e` | 7.87:1 | label "Critical" + "!!" icon, bold |
| High | `#5c2b00` on `#fde3c4` | 9.42:1 | label "High" + "!" |
| Medium | `#3d3000` on `#fff3b0` | 11.53:1 | label "Medium" |
| Low | `#1e4620` on `#dff0d8` | 9.01:1 | label "Low" |

Light badge backgrounds vs a white page are below 3:1 (e.g. `#fff3b0` vs white = 1.12:1). That is fine
because the badge text carries the information, but if the badge outline itself is meant to be seen, add
a border with 3:1 vs white (e.g. `#8a6d00` = 4.92:1). Row tinting by band is decoration only.

```html
<span class="badge badge--critical"><span aria-hidden="true">!!</span> Critical</span>
```

## Live region for the async analysis result (MDN)

- "Establish the live region before updating its content... The most reliable way to ensure that live
  regions are registered is to include them in the initial markup."
- `aria-live="polite"`: "The screen reader will speak changes whenever the user is idle." Use this.
- `assertive` "should only be used for time-sensitive/critical notifications"; it interrupts.
- `role="status"` is an implicit polite live region; MDN: "To maximize compatibility, add a redundant
  `aria-live="polite"`". `aria-atomic="true"` announces the whole region, not just the changed part.
- "Live regions are typically announced as plain text" - keep the message a short sentence.
- `role="alert"` is announced even if present at load; it may be prefixed "Alert". Do not combine
  `role="alert"` with `aria-live="assertive"` ("double speaking issues in VoiceOver on iOS").

```html
<p id="nlp-status" role="status" aria-live="polite" aria-atomic="true"></p>  <!-- in initial HTML -->
```
```js
statusEl.textContent = "Loading Python runtime (first visit only)…";      // stage updates
statusEl.textContent = `Analysis complete. Urgency high, sentiment negative.`;   // final summary
```
Put the detailed result in a normal (non-live) container right after it.

## Sortable table (APG example)

- Use real HTML table markup "for all elements of the table structure, e.g., cells, rows, column headers,
  and caption".
- "The `aria-sort` attribute is set on the column header of the currently sorted column" (`ascending` /
  `descending`); remove it from the previous column when sorting changes.
- "the header text of sortable columns is wrapped in a `button` element" -> keyboard support comes free.
- Sort arrows (`▼`/`▲`) are in `<span aria-hidden="true">` so they are not part of the button name.
- An off-screen note "(column headers with buttons are sortable)" is added to the `<caption>`, not to
  each button, "to prevent repetitious verbosity".
- Unsorted-but-sortable icon (e.g. ♢) must differ "in more than just color and size" from ▼/▲.
- Make the button fill the whole header cell; style `:hover` and `:focus` the same.

```html
<th aria-sort="descending"><button type="button">Priority <span aria-hidden="true">▼</span></button></th>
```

## Gotchas

- APG: "No ARIA is better than Bad ARIA"; the example "is not intended for production" without AT testing.
- A live region inserted by JS at the same moment as its text is often not announced.
- Do not announce every keystroke or progress tick; announce stage changes and the final result.
- Disabled buttons are exempt from contrast (inactive) but still explain why via the status text.
- Check focus outlines are visible against both white and tinted rows (2.4.7, 1.4.11).
