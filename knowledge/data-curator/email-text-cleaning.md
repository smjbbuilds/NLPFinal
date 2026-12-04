# Cleaning email/ticket text: entities, Unicode, quoted replies, signatures, PII

Source (read 2026-12-04, via Firecrawl because docs.python.org is blocked by the proxy):
- https://docs.python.org/3/library/html.html
- https://docs.python.org/3/library/unicodedata.html
- https://docs.python.org/3/library/re.html

The quoted-reply, signature and PII rules below are **project heuristics**, not something the stdlib documents. The code was run locally (`python3 -I`) on 2026-12-04, and the outputs shown are real.

## Stdlib facts [DOC]
- `html.unescape(s)` converts all named and numeric character references (`&gt;`, `&#62;`, `&#x3e;`) to Unicode, "using the rules defined by the HTML 5 standard for both valid and invalid character references". It does **not** strip tags. `html.escape(s, quote=True)` is the reverse, for output.
- `unicodedata.normalize(form, s)` takes forms `NFC`, `NFKC`, `NFD` and `NFKD`. The K forms replace compatibility characters (for example U+2160 ROMAN NUMERAL ONE becomes `I`). Two strings can look identical but compare unequal until normalized. `unicodedata.is_normalized(form, s)` checks without converting.
- `re`: use raw strings (`r"\d+"`). Named groups are `(?P<name>...)`. `\d`, `\w` and `\s` match **Unicode** for str patterns unless you pass `re.ASCII`. `re.M`/`re.MULTILINE` makes `^`/`$` match at every line. `re.I` ignores case. `re.sub(pattern, repl, s, flags=...)`; pass flags by keyword, since the 4th positional argument is `count`.

Verified:
```python
html.unescape("&eacute;&#233;&#x27;&nbsp;") == "éé'\xa0"      # True (note: NBSP, not a space)
unicodedata.normalize("NFKC", "Ⅰ\xa0ﬁ")              # 'I fi'  (NBSP -> space, ligature -> fi)
"é" == "é", unicodedata.normalize("NFC", "é") == "é"  # False, True
```

## Cleaning order for this project
1. `html.unescape`, then turn `<br>` into `\n` (the sample build already replaced literal `\n` and `<br>`; see data/README.md).
2. `NFKC` normalize (fullwidth `ＤＯＷＮ` becomes `DOWN`, NBSP becomes a space). Do this **before** keyword matching.
3. Cut quoted history: the first `On ... wrote:` line, and lines starting with `>`.
4. Cut the signature at the first sign-off line (`-- `, `Best regards`, `Thanks,`, `Sent from my ...`).
5. Scrub PII, then collapse whitespace.

```python
import html, re, unicodedata
QUOTE_HDR = re.compile(r"^On .{1,200}wrote:\s*$", re.M)
SIG = re.compile(r"^(-- ?$|Best regards,?|Kind regards,?|Thanks,?|Sent from my \w+)", re.M | re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")

def clean(t: str) -> str:
    t = unicodedata.normalize("NFKC", html.unescape(t))
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    if m := QUOTE_HDR.search(t): t = t[:m.start()]
    t = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith(">"))
    if m := SIG.search(t): t = t[:m.start()]
    t = PHONE.sub("<tel_num>", EMAIL.sub("<email>", t))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", t)).strip()
```
Run on `"Hi &amp; hello,<br>Server is ＤＯＷＮ since 09:00. Call +1 (555) 123-4567 or mail j.doe@example.co.uk\n\nBest regards,\nJohn\n\nOn Mon, Jan 1, 2024 at 9:00 AM Bob <b@x.com> wrote:\n> old text"`
it gave `'Hi & hello,\nServer is DOWN since 09:00. Call <tel_num> or mail <email>'`.

## PII placeholders
Use the dataset's own tokens (`<name>`, `<email>`, `<tel_num>`, `<acc_num>`) so scrubbed and original rows look the same to the NLP code. Names can't be found reliably with a regex. If you need them, use spaCy PERSON entities and review the output by hand; the model misses and over-tags names.

## Gotchas
- The phone regex also matches ISO dates: `PHONE.findall("ticket on 2024-01-15 and ORD-99812 and 48213")` gave `['2024-01-15']` (the IDs were left alone). Scrub dates first, or require at least 9 digits.
- `html.unescape` turns `&nbsp;` into U+00A0, which `str.split()` treats as whitespace but `" "` comparisons don't. NFKC fixes it.
- NFKC also changes `²` to `2` and `ﬁ` to `fi`. That's fine for analysis, but keep the original body for display.
- Use `\b` for keywords: `re.findall(r"\bdown\b", "downloaded, server down")` gave `['down']`.
- Signature cutting on `Thanks,` can remove real content when a customer writes "Thanks, but it is still broken". Only cut when the line is short, or only in the last ~5 lines.
- After `html.unescape`, text like `&lt;script&gt;` becomes real `<script>`. Escape it (or use `textContent`) when you render it in the web app.
- Don't scrub the placeholders themselves: `<email>` contains no `@`, so EMAIL leaves it alone (good). Keep a test for this.
