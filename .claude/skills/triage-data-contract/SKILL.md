---
name: triage-data-contract
description: The JSON contract shared by the Python build step, the Pyodide scorer, the UI and the charts in Client Inbox Triage (tickets.json, summary.json, lexicon.json; field names, score ranges, priority bands, NLTK/spaCy/both provenance). Use whenever producing or consuming triage results.
---

# Triage data contract

The build writes these files to `site/data/`. They are also committed to the repo, so the site still works if the Python build fails. Field names are **snake_case**, and every result says which library produced it.

## `site/data/tickets.json`
```json
{
  "generated_at": "ISO-8601 UTC",
  "versions": {"python": "3.12", "nltk": "3.9.4", "spacy": "3.8.x", "model": "en_core_web_sm-3.8.0"},
  "tickets": [{
    "id": "TCK-0001", "subject": "…", "body": "…",
    "label_priority": "high|medium|low", "type": "Incident", "queue": "Technical Support",
    "nltk": {
      "vader": {"neg": 0.0, "neu": 0.0, "pos": 0.0, "compound": 0.0},
      "frustration": 0.0,           // 0..1
      "urgency": 0.0,               // 0..1
      "urgency_hits": [{"term": "asap", "weight": 1.0}],
      "signals": {"caps_words": 0, "exclamations": 0},
      "top_terms": ["invoice", "…"],
      "reasons": ["urgency keyword 'outage' (NLTK)"]
    },
    "spacy": {
      "entities": [{"text": "Acme Corp", "label": "ORG", "group": "company", "start": 0, "end": 9}],
      "topics": ["billing issue", "login problem"],
      "requests": [{"verb": "refund", "object": "order", "negated": false}],
      "html": "<displaCy ent fragment, rendered in a sandboxed iframe>"
    },
    "both": {
      "priority_score": 0,          // 0..100
      "band": "critical|high|medium|low",
      "reasons": ["urgency keyword: asap (NLTK)", "order number mentioned (spaCy)"]
    }
  }]
}
```
Entity `group` is one of `person`, `company`, `product`, `date`, `money`, `ticket_id`, `order_id`, `place`, `other`.

## `site/data/summary.json`
`counts_by_band`, `nltk.top_terms` ([term, count]), `nltk.key_phrases` ([phrase, score]), `spacy.entity_counts` (by group), `spacy.top_entities`, `spacy.top_topics`, `both.top_issues` (`[{topic, count, mean_priority, score}]`, ranked by count × mean priority), and `evaluation` (the metrics the nlp-evaluator computes).

## `site/data/lexicon.json`
The urgency lexicon (`{term: weight}`), band thresholds and score weights. **The single source of truth**, read by both the build step and the Pyodide worker, so their scores match.

Exact shapes are enforced by `scripts/schema/tickets.schema.json` and `summary.schema.json` (`additionalProperties: false`).

## Rules
- Scores are rounded to 3 decimals (`priority_score` to an integer), and outputs are sorted, so builds are deterministic.
- Change the contract only through the orchestrator. Update this skill, `scripts/schema/*.json` and every consumer in the same change.
- Provenance badges in the UI use exactly the labels **NLTK**, **spaCy** and **NLTK + spaCy**.
