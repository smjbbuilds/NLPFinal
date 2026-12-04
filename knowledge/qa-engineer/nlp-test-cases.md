# Concrete NLP test cases for Client Inbox Triage

Source (read 2026-12-04):
- VADER README: https://github.com/cjhutto/vaderSentiment. The github.com HTML page returned 403 to curl here, so the identical README was read from https://raw.githubusercontent.com/cjhutto/vaderSentiment/master/README.rst
- spaCy EntityRuler API: https://spacy.io/api/entityruler (scraped earlier by the team; see knowledge/spacy-expert)
- pytest and Playwright notes in this folder.

Tags: **[DOC]** = behaviour stated in official docs. **[VERIFIED]** = I ran it locally on 2026-12-04 (vaderSentiment from PyPI, NLTK 3.10.4, spaCy 3.8.18 with en_core_web_sm 3.8.0). **[PROJECT]** = a project-specific rule we choose. Treat it as a spec, not a fact.

## 1. VADER sanity (NLTK `SentimentIntensityAnalyzer`)
README facts **[DOC]**: `compound` is a normalized score in [-1, 1]. The usual thresholds are positive `>= 0.05`, neutral `(-0.05, 0.05)`, negative `<= -0.05`. `pos`/`neu`/`neg` are proportions that sum to about 1 and **ignore** the rule-based boosts (caps, punctuation, negation). VADER handles negation ("not good"), contractions ("wasn't"), punctuation emphasis ("Good!!!"), ALL CAPS emphasis, degree modifiers ("very", "kind of"), and the contrastive "but".

README examples **[DOC]** (vaderSentiment): "VADER is smart, handsome, and funny." 0.8316 → with "!" 0.8439 → "VERY SMART ... FUNNY." 0.9227 → "...FUNNY!!!" 0.9342.

Project expectations **[VERIFIED]**. NLTK and vaderSentiment gave identical values for all of these:

| Input | compound | Test assertion |
|---|---|---|
| "Thank you so much for the quick help, much appreciated." | 0.8176 | `> 0.05` |
| "This is terrible. I am furious, nothing works." | -0.7783 | `< -0.05` |
| "This is unacceptable" | -0.4588 | baseline |
| "This is UNACCEPTABLE" | -0.5766 | `abs(caps) > abs(base)` |
| "This is unacceptable!!!" | -0.5962 | `abs(bang) > abs(base)` |
| "The service was good" / "...not good" / "...not bad" | 0.4404 / -0.3412 / 0.431 | sign flips under negation |

Assert **relations** (angry < 0 < polite, caps and "!!!" increase |compound|), not exact numbers. Use `pytest.approx(x, abs=1e-4)` only when you pin the lexicon version.

```python
@pytest.mark.parametrize("base,emph", [("This is unacceptable", "This is UNACCEPTABLE"),
                                       ("This is unacceptable", "This is unacceptable!!!")])
def test_vader_intensifies(vader, base, emph):
    b, e = vader.polarity_scores(base)["compound"], vader.polarity_scores(emph)["compound"]
    assert abs(e) > abs(b) and (e < 0) == (b < 0)
```

## 2. Frustration and urgency **[PROJECT]**
- Frustration = `max(0, -compound)` (or similar). An angry message must score above a polite one. A neutral info request ("Could you send the brochure?") must score below 0.2.
- Urgency keywords (for example urgent, asap, immediately, critical, outage, down, "as soon as possible", deadline): one test per keyword that it is detected case-insensitively, plus **no** hit inside unrelated words ("downloaded" must not count as "down"). Use word boundaries `\b`.
- Multi-word keywords ("as soon as possible") must match across a single space and a line break.
- Monotonic: adding "URGENT:" to a subject never lowers the urgency score.
- Dataset check: mean urgency over `priority == "high"` > mean over `"low"` (see evaluation-metrics.md).

## 3. EntityRuler IDs and statistical NER
Tokenization facts **[VERIFIED]**, spaCy 3.8.18 English tokenizer: `"#48213"` → `["#", "48213"]` (two tokens). `"TKT-10293"` and `"ORD-99812"` stay **one** token. `"$1,200"` → `["$", "1,200"]`.

So token patterns must look like this **[VERIFIED]** (they matched; EntityRuler added `before="ner"`):
```python
patterns = [
  {"label": "TICKET_ID", "pattern": [{"ORTH": "#"}, {"TEXT": {"REGEX": r"^\d{4,6}$"}}]},
  {"label": "TICKET_ID", "pattern": [{"TEXT": {"REGEX": r"^TKT-\d+$"}}]},
  {"label": "ORDER_ID",  "pattern": [{"TEXT": {"REGEX": r"^ORD-\d+$"}}]},
]
```

| Input | Expected ents | Status |
|---|---|---|
| "Ticket #48213 is broken" | `#48213`/TICKET_ID | VERIFIED |
| "Re: TKT-10293 still open since Monday" | `TKT-10293`/TICKET_ID, `Monday`/DATE | VERIFIED |
| "Where is my order ORD-99812?" | `ORD-99812`/ORDER_ID (the trailing "?" is split off) | VERIFIED |
| "I was charged $1,200 twice and need a refund by next Friday." | MONEY, `next Friday`/DATE | VERIFIED (see gotcha) |
| "see tkt-10293" | no match with the REGEX above | VERIFIED. Decide: xfail, or add `(?i)` |
| "Hi, my name is Sarah Connor and I work at Acme Corp in Berlin." | PERSON, ORG, GPE | VERIFIED (sm model) |

**Gotcha [VERIFIED]:** en_core_web_sm 3.8.0 returned the MONEY span as `"1,200"`, **without** the `$`. Assert `"1,200" in ent.text`, or add a ruler pattern `[{"ORTH": "$"}, {"LIKE_NUM": True}]` with label MONEY if you need the symbol.
- EntityRuler API **[DOC]**: `overwrite_ents=False` by default. If the ruler runs after `ner`, it will not override model entities that overlap. Put it `before="ner"`, or set `overwrite_ents=True`. `phrase_matcher_attr="LOWER"` makes phrase (string) patterns case-insensitive. Token patterns need `LOWER` or a regex instead.
- Noun chunks **[VERIFIED]**: "Where is my order ORD-99812?" → `["my order"]`. Assert that chunks are non-empty and contain no stop-word-only chunk. Don't assert exact chunk lists. They change with the model version.

## 4. Build-vs-browser parity **[PROJECT]**
- The build (CPython + NLTK) and the browser (Pyodide + NLTK) must produce the same VADER `compound` for a fixed list of 20 to 30 strings. Use tolerance `abs=1e-6`; NLTK rounds to 4 decimals, so differences should be 0.
- Same tokenizer: the browser must not use spaCy, so only compare features computed by NLTK in both places (VADER, keyword hits, token counts).
- Pin the versions: record `nltk.__version__` and the vader_lexicon file hash in `site/data/meta.json`, and assert that the browser reports the same values.
- Run it via Playwright: put the strings in a textarea, read the JSON result from a `data-testid` element, and compare with the build output fixture.

## 5. JSON output schema **[PROJECT]**
- Validate `tickets.json` against a JSON Schema (`jsonschema.validate`) in a pytest test. Required keys per ticket: `ticket_id` (pattern `^TCK-\d{4}$`), `priority` (enum low/medium/high), `urgency` (number 0..1), `frustration` (0..1), `entities` (array of `{text,label,start,end}`), `keywords` (array).
- Invariants: 300 tickets, unique `ticket_id`s, `0 <= start < end <= len(body)`, `body[start:end] == text` for every entity.

## 6. No PII leakage **[PROJECT]**
- The sample already masks `<name>`, `<email>`, `<tel_num>`, `<acc_num>` (data/README.md). Assert that the built JSON contains no raw email (`[\w.+-]+@[\w-]+\.[\w.]+`) or phone-like (`\+?\d[\d\s().-]{7,}\d`) strings, except allow-listed demo IDs such as `ORD-\d+`.
- The browser "Analyze your own message" box: assert (Playwright) that no request leaves the origin after analysis, and that nothing is written to `localStorage`/`sessionStorage`/cookies (`page.evaluate("Object.keys(localStorage)") == []`).
- Assert the page has no `<script src>` and no `<link href>` pointing to a non-relative host (static scan of `dist/*.html`).

## Gotchas
- `nltk.download()` through a proxy: NLTK 3.10.4 refuses proxied fetches unless `NLTK_ALLOW_PROXIED_URLOPEN=1` **[VERIFIED]** (the error message says this). Vendor `vader_lexicon` into the repo or the build, and don't download it during tests.
- VADER README values come from the `vaderSentiment` package. The NLTK port matched on our strings, but don't assume this for every input. Pin one implementation for both the build and the browser.
- The phone regex in section 6 also matches ISO dates such as `2024-01-15` and long numbers. Run it on the real build output first, then add an allow-list rather than loosening the test.
- Statistical NER results depend on the model version. Pin `en_core_web_sm==3.8.0` (or whatever the build uses) and mark NER tests `@pytest.mark.slow`.
