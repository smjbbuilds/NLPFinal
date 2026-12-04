---
name: spacy-entity-extraction
description: Extract people, companies, products, dates, money amounts and ticket/order numbers with spaCy en_core_web_sm NER plus an EntityRuler (TICKET_ID, ORDER_ID, PRODUCT) placed before "ner". Use when writing, reviewing or evaluating entity extraction.
---

# spaCy entity extraction

Reference: `knowledge/spacy-expert/entities.md`, `entity-ruler.md` and `en-core-web-sm.md`. Research: `docs/02-spacy-research.md`.

## Setup
- Pin `spacy>=3.8,<3.9` and install `en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl`.
- Add the ruler with `nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True})`.

## Patterns to know
- **Tokenizer splits:** `#48213` becomes `#` + `48213`; `TKT-10293` stays one token; `order 123-4567` becomes four tokens.
- **TICKET_ID:**
  - `[{"TEXT": "#"}, {"TEXT": {"REGEX": "^\\d{4,}$"}}]`
  - `[{"TEXT": {"REGEX": "^(TKT|TCK|INC)-?\\d{3,}$"}}]`
  - `[{"LOWER": "ticket"}, {"TEXT": "#", "OP": "?"}, {"TEXT": {"REGEX": "^\\d{4,}$"}}]`
- **ORDER_ID:** `[{"TEXT": {"REGEX": "^(ORD|PO)-?\\d{3,}$"}}]`, plus `order` followed by the number tokens.
- **PRODUCT:** phrase patterns built from `data/products.json` with `"LOWER"` matching.
- **REGEX vs SHAPE:** use REGEX rather than SHAPE. SHAPE cannot check length.
- **Money:** the model drops `$` from MONEY. Add a `$` pattern, or extend the span by one token to the left.

## Label → group mapping
| spaCy label | group |
|---|---|
| PERSON | person |
| ORG | company |
| PRODUCT (and the ruler's PRODUCT) | product |
| DATE, TIME | date |
| MONEY | money |
| TICKET_ID | ticket_id |
| ORDER_ID | order_id |
| GPE, LOC | place |
| anything else | other (shown only in the detail view) |

## Rules
- Skip masked placeholders (`<name>`, `<acc_num>`, …) and greeting false positives ("Dear", "Hi").
- Use `nlp.pipe(texts, batch_size=64)`.
- In the UI these are labeled **spaCy**.
