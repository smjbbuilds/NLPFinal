# 03 – Dataset research

## Summary

We need free, public, downloadable English customer emails or support tickets to demo and evaluate the Client Inbox Triage app. The app scores frustration and urgency, finds top issues and key phrases, and extracts entities. We evaluated five candidates (checked 2026-12-04).

**Pick: `Tobi-Bueck/customer-support-tickets`** (Hugging Face, CC BY-NC 4.0). It is the only candidate whose texts look like real client **emails**, with a subject line, greeting, multi-paragraph body and sign-off. It also has a **priority label** (`low`/`medium`/`high`) we can use as weak ground truth for urgency, plus `queue`, `type` and `tags` for checking topics. It has 16,338 English rows, and the CSV downloads without a login.

We saved a reproducible 300-row English sample (seed 42) to `data/sample_tickets.csv`. `data/README.md` documents it and `scripts/make_sample.py` reproduces it.

## Comparison

Fit score: 1 = poor to 5 = excellent fit for an email triage demo with an urgency sanity check.

| Name | Link | Licence | Rows | Columns | Labels usable for us | Login needed? | Downloaded here? | Fit |
|---|---|---|---|---|---|---|---|---|
| **Tobi-Bueck/customer-support-tickets** (Softoft) | https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets | CC BY-NC 4.0 | 28,587 in the file we used (16,338 EN + 12,249 DE). The HF viewer shows 61.8k across all three CSVs. | subject, body, answer, type, queue, priority, language, version, tag_1…tag_8 | **priority** (low/medium/high), queue (10), type (4), tags | No (HF `resolve` URL is public, not gated) | Yes, from a byte-identical GitHub copy, hash-verified. huggingface.co itself is blocked by our container's proxy. | **5** |
| Bitext customer-support LLM chatbot training dataset | https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset | CDLA-Sharing-1.0 | 26,872 | flags, instruction, category, intent, response | intent (27), category (10), language-variation flags (e.g. `W` offensive, `Q` colloquial). **No urgency or priority.** | No (single CSV, `Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv`, 19.2 MB) | Not tried (huggingface.co blocked) | 3: good for intent and issue clustering, but the texts are one-line chatbot queries with `{{Order Number}}`-style slots, not emails |
| MakTek/Customer_support_faqs_dataset | https://huggingface.co/datasets/MakTek/Customer_support_faqs_dataset | Apache-2.0 | ~200 FAQs | FAQ question and answer pairs in `train_expanded.json` (exact field names not verified) | None | No | Not tried (huggingface.co blocked) | 1: FAQ pairs, not customer messages, and too small and too clean |
| Customer Support Ticket Dataset (suraj520) | https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset | CC0 (Public Domain) | 8,469 | Ticket ID, Customer Name/Email/Age/Gender, Product Purchased, Date of Purchase, Ticket Type/Subject/Description/Status/Priority/Channel, Resolution, First Response Time, Time to Resolution, Customer Satisfaction Rating (17) | Ticket Priority (Low/Medium/High/Critical), type, product, CSAT | **Yes**: Kaggle account or API token | No (kaggle.com blocked here, and a login is needed anyway) | 2: synthetic and templated. Descriptions contain unfilled `{product_purchased}` placeholders and unrelated appended sentences, and priority looks randomly assigned. Only strength: product and date fields for entity testing. |
| Customer Support on Twitter (Thought Vector) | https://www.kaggle.com/datasets/thoughtvector/customer-support-on-twitter | CC BY-NC-SA 4.0 (commercial use: contact the author) | "over 3 million tweets and replies" (one 17 KB `sample.csv` preview) | tweet_id, author_id, inbound, created_at, text, response_tweet_id, in_response_to_tweet_id | None (no priority or topic) | **Yes**: Kaggle account or API token | No (kaggle.com blocked) | 2: real, emotional customer text that is great for frustration, but tweets are not emails and have no labels. The full file is large, and real user content raises privacy and ShareAlike duties. |

## Recommendation and reasons

Use **Tobi-Bueck/customer-support-tickets, English rows, 300-row sample**:

1. **Closest to our input format.** Each ticket is an email with a subject line, body, greeting and sign-off. The app can show it as an inbox without faking anything.
2. **Weak ground truth for urgency.** The `priority` label was assigned per ticket. The card defines it as "Urgency and importance of the issue", and its high level covers "system outages, security breaches, data loss". This lets us measure whether our urgency score ranks `high` above `low`.
3. **Ground truth for "top issues".** `queue`, `type` and `tags` give a reference grouping for our key-phrase and topic clustering.
4. **No login and a direct CSV.** The public HF `resolve` URL works without auth and the dataset is not gated. We also confirmed a byte-identical GitHub copy (SHA-256 = HF LFS oid `f187c090…6bc0`), which we used because huggingface.co is blocked in our build container.
5. **No privacy problem.** The data is synthetic. Identifiers are pre-masked (`<tel_num>`, `<acc_num>`, `<name>`, `<email>`), and the sample has no email addresses at all.

Runner-up: **Bitext**. Use it if we later want an intent classifier or many short, colloquial or offensive variants to stress-test the frustration lexicon. Its offensive-language flag `W` makes a neat frustration probe.

## Caveats

- **Synthetic data.** The emails were generated by an LLM-based ticket generator. They are polite and formulaic ("I hope this message finds you well…"), much less angry than real client mail, and highly repetitive. Frustration scores will cluster low, so expect few really hot emails. For the demo, consider adding a handful of hand-written angry emails and clearly marking them as ours.
- **Few hard entities.** In the 300-row sample there are **no** money amounts, explicit dates or email addresses, only 31 rows contain any digit, and order or ticket numbers are masked (`<acc_num>`). Products and companies appear as text ("Laser Printer", "MacBook Pro", "macOS 15"). So the sample is a weak test of money, date and ticket-number extraction. Test those with a small hand-made fixture.
- **Label noise.** `priority` is a weak, generator-assigned label. Example: TCK-0003 has the subject "Urgent: Cannot Submit Performance Marketing Analytics Report" but is labelled `medium`. Of the 21 sample rows that contain urgent/ASAP/immediately/critical, 12 are `high` and 9 are `medium`. Class balance is skewed (high 125 / medium 129 / low 46), so report per-class results, not only accuracy. `type` and `queue` are also noisy, e.g. a "Question About … Compatibility" labelled `Problem`.
- **Missing subjects.** 34 of 300 rows have an empty subject, so the UI must handle that.
- **Licence obligations (CC BY-NC 4.0):** (a) attribute the author and link the dataset and licence (see `data/README.md`), (b) say that we changed the data (subset, reformatted line breaks), and (c) **non-commercial use only**. The university project is fine. A paid consulting deployment must not bundle this data. Use the client's own mail or a commercially licensed set (for example the CC0 Kaggle set, despite its quality) instead.
- **Versioning.** The author has re-uploaded new versions under similar names. Our script pins the source SHA-256 and fails loudly if the file changes.

## How we use `priority` to sanity-check the urgency score

The urgency score is computed **without** looking at `priority`, `type`, `queue` or `tags`.

1. Run the app's urgency scorer (0–1 or 0–100) on all 300 sample tickets.
2. Map `priority` to an ordinal: low = 0, medium = 1, high = 2.
3. Report:
   - **Spearman ρ** between the urgency score and the ordinal priority. Success is ρ clearly above 0, roughly 0.3 or more given the label noise.
   - **ROC-AUC for high vs. low**, dropping medium. This is the cleanest test. Above 0.7 is good and 0.5 means no better than chance.
   - **Mean or box plot of urgency per priority class.** It should increase monotonically from low to medium to high.
   - A **3×3 confusion matrix** after thresholding the score into terciles, or at thresholds tuned on a separate 100-row dev slice (seed 43) so we do not tune on the test set.
4. Read 10 disagreements by hand (high score but `low`, and low score but `high`) and sort them into *our error* vs. *label noise*. Put examples in the report.
5. Sanity-check the type as well: `Incident` tickets should score higher on average than `Request` or `Change`.
6. Frustration has no label. We will hand-annotate about 50 tickets (two annotators, Cohen's κ) and present the priority correlation only as a proxy, because urgency and frustration are related but not the same.

## Sources (URLs actually read)

- https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets (dataset card and viewer)
- https://huggingface.co/api/datasets/Tobi-Bueck/customer-support-tickets (licence tag `cc-by-nc-4.0`, not gated)
- https://huggingface.co/api/datasets/Tobi-Bueck/customer-support-tickets/tree/main (file list, sizes and LFS SHA-256)
- https://raw.githubusercontent.com/CHANDRADEEP2007/feedback-to-backlog-ai-copilot/main/data/aa_dataset-tickets-multi-lang-5-2-50-version.csv (downloaded and hash-verified against the HF LFS oid)
- https://raw.githubusercontent.com/ProjectStudioAI/Customer_Support_-Automation/main/aa_dataset-tickets-multi-lang-5-2-50-version.csv (checked, but its 25,967,766 bytes do not match HF, so not used)
- https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset (dataset card)
- https://huggingface.co/api/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset (licence `cdla-sharing-1.0`) and `/tree/main` (file list)
- https://huggingface.co/api/datasets/MakTek/Customer_support_faqs_dataset (licence apache-2.0, description, files)
- https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset (data card, licence CC0, column list, preview rows)
- https://www.kaggle.com/datasets/thoughtvector/customer-support-on-twitter (data card, licence CC BY-NC-SA 4.0, columns)
- https://creativecommons.org/licenses/by-nc/4.0/ (licence referenced; terms as commonly known, not re-read)
