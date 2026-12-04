---
name: dataset-sampling
description: Download a public support-ticket dataset without login, record its license, draw a reproducible sample (seed 42), clean email text, keep weak priority labels and maintain a small hand-written entity test set. Use when creating, changing or documenting project data.
---

# Dataset sampling

Reference: `knowledge/data-curator/`. Research: `docs/03-dataset-research.md`. Data card: `data/README.md`.

## Current source
- **`Tobi-Bueck/customer-support-tickets`**: synthetic emails, licensed **CC BY-NC 4.0** (non-commercial; attribution required).
- `data/sample_tickets.csv` holds 300 English rows, reproduced by `scripts/make_sample.py --n 300 --seed 42`. The script checks the source's SHA-256.
- Columns: `ticket_id, source_row, subject, body, priority, type, queue, tags`.

## Rules
1. Never commit the full source file. Commit only the sample, with its attribution.
2. Cleaning keeps meaning:
   - `\n` and `<br>` become real line breaks;
   - whitespace is trimmed;
   - masked placeholders stay as they are.
3. The sample has no real money, dates or order IDs. Entity evaluation therefore uses `data/entity_test_cases.jsonl`, a hand-written set of about 25 messages with gold entity spans.
4. Tuning uses a separate dev slice (seed 43). The seed-42 sample is for evaluation and display.
5. **For commercial client use**, swap in the client's own exported tickets, processed locally, never committed.
