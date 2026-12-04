# Safe HTML: rendering ticket text and embedding displaCy output without XSS

Source (fetched 2026-12-04):
- https://developer.mozilla.org/en-US/docs/Web/API/Element/innerHTML (Security considerations)
- https://developer.mozilla.org/en-US/docs/Web/HTML/Element/iframe (now served at
  https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe - sandbox, srcdoc)
- https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html

## Threat model (PROJECT-SPECIFIC)

Ticket subjects/bodies are written by clients (or are dataset text) and end up in `tickets.json`; the
"Analyze your own message" box takes arbitrary input. OWASP: "Untrusted data is anything your application
did not create itself, such as form input, URL parameters, data stored by users, and responses from other
services." All of it is untrusted - including text that passed through our build.

## Rule 1: text goes in with textContent

- MDN: "`innerHTML` property is probably the most common vector for cross-site scripting (XSS) attacks".
  It blocks injected `<script>`, but e.g. `"<img src='x' onerror='alert(1)'>"` "shows the alert".
- MDN note: "`Node.textContent` should be used when you know that the user-provided content should be
  plain text. This prevents it being parsed as HTML."
- OWASP safe sinks: `elem.textContent = x`, `elem.insertAdjacentText("beforeend", x)`, `elem.className = x`,
  `elem.setAttribute(safeName, x)`, `formfield.value = x`, `document.createTextNode(x)`.
- OWASP: "Pass the original text without pre-encoding it" (textContent does not need `&lt;` escaping).

```js
function ticketRow(t) {
  const tr = document.createElement("tr");
  for (const value of [t.id, t.subject, t.priority_label]) {
    const td = document.createElement("td");
    td.textContent = value;                    // never td.innerHTML = value
    tr.append(td);
  }
  return tr;
}
```
Verified in headless Chrome (2026-12-04): assigning a string containing `<img onerror>` and `<script>`
to `textContent` created 0 child elements and no dialog; the analyzer UI (results built with
`createElement` + `textContent`) showed `<img src=x onerror=alert(1)>` input as plain text.

## Rule 2: no untrusted values in dangerous places

- OWASP "dangerous contexts": inside `<script>`, HTML comments, `<style>`, attribute *names*, tag names,
  event-handler strings, `eval()`/`setTimeout(string)`. "Don't place variables into dangerous contexts".
- `document.createElement(name)`: use a constant or allowlist for the name.
- URLs (e.g. a ticket link): allow only `http:`/`https:`; build query parts with `encodeURIComponent()`.
- Attach handlers with `addEventListener`, never `onclick="..."` strings.

## Rule 3: if HTML is genuinely needed, sanitize or isolate

- OWASP recommends DOMPurify for user-authored HTML: `elem.innerHTML = DOMPurify.sanitize(dirty)`;
  "If you sanitize content and then modify it afterwards, you can easily void your security efforts."
- MDN/OWASP: Trusted Types (`require-trusted-types-for 'script'` CSP) make `innerHTML` reject plain strings.
- CSP is "an additional layer of defense", not the primary one (OWASP).

## Embedding displaCy HTML (built at build time by spaCy)

displaCy output contains the ticket text inside markup we did not write. Treat it as untrusted.
Preferred: emit entity spans as JSON (`{start, end, label}`) at build time and render `<mark>` elements
with `textContent` (Rule 1). If the displaCy HTML/SVG itself must be shown, isolate it:

```js
const frame = document.createElement("iframe");
frame.setAttribute("sandbox", "");                 // empty = "apply all restrictions" (no scripts)
frame.title = `Entity highlights for ticket ${t.id}`;   // MDN accessibility: label iframes
frame.srcdoc = displacyHtml;                       // property: no attribute escaping needed
container.append(frame);
```
- MDN `sandbox`: "can either be empty to apply all restrictions, or space-separated tokens to lift
  particular restrictions". Do not add `allow-scripts`; displaCy markup needs only HTML + inline CSS.
- MDN: with same-origin content "it is **strongly discouraged** to use both `allow-scripts` and
  `allow-same-origin`, as that lets the embedded document remove the `sandbox` attribute".
- MDN `srcdoc`: "Inline HTML to embed, overriding the `src` attribute"; location is `about:srcdoc`, and
  relative URLs resolve against the embedding page. Writing `srcdoc` *in HTML markup* requires escaping
  `&` as `&amp;` and `"` as `&quot;`; setting the DOM property from JS avoids that.
- Verified in headless Chrome (2026-12-04): with `sandbox=""` + `srcdoc`, an injected `<script>` and
  `<img onerror>` did not run and the parent could not read `contentDocument`; the same markup in an
  un-sandboxed iframe ran both and opened an alert.

## Gotchas

- `insertAdjacentHTML`, `outerHTML`, `document.write`, `setHTMLUnsafe` are injection sinks too.
- Template literals do not escape: ``el.innerHTML = `<b>${subject}</b>` `` is XSS.
- MDN: "Sandboxing is useless if the attacker can display content outside a sandboxed iframe - such as if
  the viewer opens the frame in a new tab" - do not also link to raw displaCy `.html` files on our origin,
  or serve them from a separate origin.
- Sandbox blocks the PDF viewer, popups and forms - irrelevant for displaCy, but remember if reused.
- Size the iframe yourself (it does not auto-grow); give it a visible border and the `title`.
- Pyodide results are rendered with `textContent` too; keywords come from user text.
