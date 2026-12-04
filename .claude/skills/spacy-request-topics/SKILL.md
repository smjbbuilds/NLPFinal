---
name: spacy-request-topics
description: Turn spaCy noun chunks, lemmas and the dependency parse into request topics ("billing issue", "login problem") and main asks (verb plus object, with negation) for each ticket. Use when writing or reviewing topic and request extraction.
---

# Request topics and main asks

Reference: `knowledge/spacy-expert/noun-chunks-lemmas-deps.md`.

## Topics from `doc.noun_chunks`
1. Drop determiners, pronouns, possessives and stop words from each chunk. Lemmatize the rest and lower-case it.
2. Keep a chunk only if it ends in a NOUN or PROPN. Discard chunks that are only pronouns, greetings, or generic words (team, support, issue alone, assistance, help, message).
3. Normalize to 1–3 words, for example "the billing page" → "billing page".
4. Map common problem heads into readable topics:
   - "can't log in" or "login failure" → "login problem";
   - "invoice" or "charge" → "billing issue".
   - This uses a small editable map in `data/topic_map.json`, applied after extraction.

## Main asks from the dependency parse
- For each verb with a `dobj` child, record `{verb: lemma, object: lemma, negated: any child.dep_ == "neg"}`. Examples: "refund my order" → refund/order; "can't reset password" → reset/password with negated = true.

## Output rules
- Up to 5 topics and 3 requests per ticket, deterministic order.
- In the UI, topics are labeled **spaCy**. Issue themes that combine topics with NLTK urgency are labeled **NLTK + spaCy**.
