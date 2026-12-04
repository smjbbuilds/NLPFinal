# Datasheets for Datasets: checklist for our 300-ticket sample

Source (read 2026-12-04): https://arxiv.org/abs/1803.09010 (Gebru, Morgenstern, Vecchione, Wortman Vaughan, Wallach, Daumé III, Crawford. "Datasheets for Datasets". v8; published in Communications of the ACM, Dec 2021). The question list below is condensed from the paper's full text (sections 3.1 to 3.7).

## Why [DOC]
The paper proposes that "every dataset be accompanied with a datasheet" documenting its motivation, composition, collection process, recommended uses, and so on. The two audiences are dataset **creators** (reflect on the process) and **consumers** (decide whether it fits their task). The authors say the questions are not prescriptive. Skip the ones that don't apply, and answer "N/A" with a reason rather than leaving a gap.

## Checklist (answer each in `data/DATASHEET.md`)
Prefilled hints in *italics* come from data/README.md and docs/03-dataset-research.md. Verify them before you copy them.

**1. Motivation**
- [ ] Why was the dataset created, and for what task? Was there a gap it filled? *(our sample: a demo of rule-based triage scoring; upstream: the author's synthetic ticket generator)*
- [ ] Who created it, on behalf of whom, and who funded it?

**2. Composition**
- [ ] What does an instance represent, and how many are there? *(one support email: subject + body + labels; 300)*
- [ ] Is it all possible instances, or a sample? If a sample, from what larger set, and is it representative? How was that checked? *(random 300 of 16,338 English rows from a 28,587-row file; seed 42)*
- [ ] What data does each instance have (raw text, features)? Is there a label or target? *(priority low/medium/high, used as weak ground truth; type, queue, tags)*
- [ ] Is any information missing from instances, and why?
- [ ] Are relationships between instances explicit (threads, same customer)?
- [ ] Recommended splits? *(none; the whole sample is used for evaluation only)*
- [ ] Errors, noise, redundancy? *(synthetic text; label noise is unknown; check duplicates)*
- [ ] Self-contained, or does it rely on external resources? Are those archived, and under what restrictions?
- [ ] Confidential data? Offensive, insulting or threatening content, or content that might cause anxiety?
- [ ] Does it identify subpopulations (age, gender)? Can individuals be identified, directly or indirectly? Is there sensitive data (race, health, finances, location, ID numbers)? *(synthetic; placeholders `<name>`, `<email>`, `<tel_num>`, `<acc_num>`; 6 in the sample)*

**3. Collection process**
- [ ] How was the data acquired (observed, reported, derived)? Was it validated? *(upstream: generated; ours: downloaded file, SHA-256 checked)*
- [ ] What mechanisms or procedures were used (hardware, software, APIs)? How were they validated? *(`scripts/make_sample.py`, stdlib `random.Random(42).sample`)*
- [ ] If sampled: what strategy (deterministic, probabilistic, stratified)? *(simple random, not stratified)*
- [ ] Who was involved, and how were they paid? Over what timeframe?
- [ ] Ethical review? For data about people: were they notified, did they consent, can they revoke consent? Was an impact analysis done? *(N/A for synthetic text. Say why.)*

**4. Preprocessing, cleaning, labeling**
- [ ] What was done (tokenization, removal, missing values)? *(EN filter; literal `\n` and `<br>` turned into line breaks; ticket_id/source_row added)*
- [ ] Was the raw data saved? Where? *(no: the source is re-downloadable; its URL and hash are recorded)*
- [ ] Is the preprocessing software available? *(yes, in the repo)*

**5. Uses**
- [ ] Prior uses, and a link to a list of papers or systems that use it.
- [ ] Other tasks it could be used for.
- [ ] Could the composition or preprocessing affect future uses (unfair treatment, risks)? How can users reduce that?
- [ ] Tasks it **should not** be used for. *(training production triage models on real customers; any commercial use under BY-NC; claims about real customer behaviour)*

**6. Distribution**
- [ ] Distributed to third parties? How (tarball, API, GitHub)? DOI? When? *(public GitHub repo + Netlify site, as CSV and derived JSON)*
- [ ] License or terms of use? *(CC BY-NC 4.0; see licenses.md)*
- [ ] Third-party IP restrictions? Export controls or other regulatory restrictions?

**7. Maintenance**
- [ ] Who maintains it? How can they be contacted? Is there an erratum?
- [ ] Will it be updated (fix errors, add or delete instances)? How will users be told?
- [ ] Retention limits for data about people?
- [ ] Will older versions stay available? *(pin the upstream file by SHA-256)*
- [ ] Can others contribute or extend it? How are contributions validated?

## Gotchas
- A datasheet describes **our sample** and its upstream source. Answer for both, clearly labelled, rather than copying the HF card.
- "Representative" is a claim you have to check. Compare the sample's priority, type and queue distribution with the 16,338 English rows, and report it (our sample: high 125 / medium 129 / low 46).
- Synthetic does not mean "no issues". Generator artefacts (templated phrasings, unrealistic label balance) affect how much the urgency-vs-priority evaluation can tell you. Mention this under Uses.
- Keep the datasheet in version control next to the CSV, and update it whenever `make_sample.py` changes.
