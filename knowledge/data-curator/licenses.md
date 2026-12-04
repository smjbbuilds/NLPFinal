# Licenses: what you must do to put a dataset sample in a public repo

Source (read 2026-12-04):
- https://creativecommons.org/licenses/by/4.0/ (deed)
- https://creativecommons.org/licenses/by-nc/4.0/ (deed)
- https://creativecommons.org/publicdomain/zero/1.0/ (deed)
- https://choosealicense.com/licenses/apache-2.0/
- https://choosealicense.com/licenses/mit/

The CC deeds say of themselves that they are summaries, "not a substitute for the license", and not legal advice. For a real decision, read the full legal code linked from each deed. These notes are not legal advice either.

## Summary table
| License | Share sample publicly? | Commercial use | You must | Typical in our search |
|---|---|---|---|---|
| **CC BY 4.0** | yes | yes | credit, link to license, indicate changes | many HF datasets |
| **CC BY-NC 4.0** | yes, non-commercial | **no** | same as BY, plus no commercial use | **Tobi-Bueck/customer-support-tickets (ours)** |
| **CC0 1.0** | yes | yes | nothing required (credit is still polite) | Kaggle suraj520 |
| **Apache-2.0** | yes | yes | include license + copyright notice, state changes | code, some datasets |
| **MIT** | yes | yes | include license + copyright notice | code, some datasets |

## CC BY 4.0 [DOC]
- Freedoms: **Share** (copy and redistribute in any medium or format) and **Adapt** (remix, transform, build upon) "for any purpose, even commercially". The licensor can't revoke them while you follow the terms.
- **Attribution**: "give appropriate credit, provide a link to the license, and indicate if changes were made", and "not in any way that suggests the licensor endorses you or your use".
- **No additional restrictions**: you may not add legal terms or technological measures that stop others from doing what the license permits.
- Notices: you don't have to comply for public-domain elements or exceptions such as fair use. "No warranties are given", and other rights such as **publicity, privacy, or moral rights** may still limit use.

## CC BY-NC 4.0 [DOC]
- Everything in BY, plus **NonCommercial**: "You may not use the material for commercial purposes." The deed does not define "commercial" in detail. The definition is in the legal code (https://creativecommons.org/licenses/by-nc/4.0/legalcode), which was not fetched for these notes.
- For us: a course project on a free Netlify site with no ads or paid tier is non-commercial use. Don't add ads, sponsorships or a paid feature without revisiting this.
- Your adapted sample stays under BY-NC terms for the licensed material. Say so in `data/README.md`, and don't relicense the CSV under the repo's code license.

## CC0 1.0 [DOC]
- The creator dedicated the work to the public domain, so you can "copy, modify, distribute and perform the work, even for commercial purposes, all without asking permission".
- Not affected: patent and trademark rights, and others' rights in the work or in how it is used (publicity, privacy). No warranties. Don't imply endorsement by the author or affirmer.

## Apache-2.0 and MIT [DOC, choosealicense.com]
- **MIT**. Permissions: commercial use, distribution, modification, private use. Condition: include the license and copyright notice. Limitations: liability, warranty.
- **Apache-2.0**. Same permissions plus an express **patent** grant. Conditions: license and copyright notice, **state changes** (and keep a NOTICE file if there is one). Limitations: liability, **trademark use**, warranty.

## Attribution block for our sample (title, author, source, license, changes)
```
Sample of "Customer Support Tickets" by Tobias Bueck (Softoft),
https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets,
licensed CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/).
Changes: 300 English rows sampled with seed 42; literal "\n" and <br> converted to line breaks;
columns renamed/added (ticket_id, source_row). Not endorsed by the author.
```
Put it in `data/README.md` (which already has an attribution section, so check it against this) and in the web app's footer/about page, because the site redistributes derived data in `tickets.json`.

## Gotchas
- The license of the **repo code** (MIT, for example) does not cover `data/`. Say "code: MIT; data/: CC BY-NC 4.0" explicitly.
- "Indicate if changes were made" applies to our sample: we filtered, sampled and reformatted. Write that down.
- The HF card license is self-declared by the uploader. Record in the datasheet the date you checked it.
- Kaggle data (CC0 suraj520) needs a login to download. A public license doesn't help if the build can't fetch it.
- Other candidates from docs/03-dataset-research.md: Bitext (CDLA-Sharing-1.0) and the Twitter support set (CC BY-NC-SA, ShareAlike: adaptations must use the same license). Neither was re-read for these notes.
- data/README.md already has an attribution line ("Customer Support Tickets" by Tobias Bueck (Softoft) ...). Keep the site footer and the README word-for-word the same.
- The card says the tickets are synthetic with no PII, so privacy rights are unlikely to apply. Still keep the masked placeholders, and do not "un-mask" them.
