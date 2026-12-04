# Client Inbox Triage: Research Index

Research for the Client Inbox Triage app. It is an NLP final project and also a working tool for **SMJB Implementation Group**: it reads client emails and support tickets and shows a small team (about 8–50 people) what to answer first.

All research was checked against official documentation on 2026-12-04. Each file ends with the sources it relied on.

| # | File | Question it answers |
|---|---|---|
| 1 | [01-nltk-research.md](01-nltk-research.md) | What NLTK does best here: tokenizing, stopwords, VADER sentiment, FreqDist, collocations and urgency keywords. Also covers the Pyodide data packages. |
| 2 | [02-spacy-research.md](02-spacy-research.md) | What spaCy does best here: `en_core_web_sm` entities, an EntityRuler for ticket and order IDs and products, noun-chunk topics, lemmas, dependency parsing and displaCy. |
| 3 | [03-dataset-research.md](03-dataset-research.md) | Which free public ticket dataset to use, and how the 300-row sample in [`../data/`](../data/README.md) was made. |
| 4 | [04-netlify-architecture.md](04-netlify-architecture.md) | What Netlify can and cannot run, how Pyodide fits in, and the recommended architecture. |

## Key findings

1. **Split of work.**
   - NLTK measures tone: VADER frustration, the urgency lexicon, top terms and key phrases.
   - spaCy extracts structure: people, companies, products, dates, money, ticket and order IDs, and request topics.
   - NLTK alone is weak at named entities, and spaCy has no sentiment, so the two libraries cover each other.
2. **VADER is not an urgency detector.**
   - "The dashboard is DOWN!!!" scores 0.0, and "urgent" scores *positive*.
   - Urgency therefore comes from a hand-built, weighted keyword lexicon plus VADER's intensity signals: ALL CAPS, `!`, and negative tone.
3. **Dataset.**
   - We use `Tobi-Bueck/customer-support-tickets`: synthetic emails with a low/medium/high priority label, licensed **CC BY-NC 4.0**.
   - The licence makes it fine for the course, but **non-commercial only**. A paid client deployment must use the client's own data.
   - The sample has no real money amounts or dates, so entity tests need a small hand-written test set.
4. **Netlify can run Python only at build time.**
   - Functions support only JS, TS and Go. Edge Functions support only JS and TS.
   - So the architecture is:
     - NLTK and spaCy run during `netlify build`.
     - Their results are written as static JSON.
     - A static HTML/CSS/JS front end shows them.
     - NLTK runs live in the browser through **Pyodide 314.0.8**, which ships `nltk 3.9.4` as a built-in package.
   - Netlify Functions are not used.
5. **Version alignment.** Pin `nltk==3.9.4` at build time so build-time and browser scores are identical. spaCy is pinned to 3.8.x, and `en_core_web_sm` 3.8.0 is installed from its wheel URL.
6. **No outside servers.** Pyodide (about 15 MB raw, about 8 MB compressed) and the NLTK data zips are self-hosted on the Netlify site instead of loaded from jsDelivr.

## Next documents

- [expert-roster.md](expert-roster.md): the agent team for this architecture (Step 2).
- [agent-brains.md](agent-brains.md): agent names, models and personalities (Step 3).
