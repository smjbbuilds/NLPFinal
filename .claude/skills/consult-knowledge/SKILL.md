---
name: consult-knowledge
description: Read your own knowledge/<agent-name>/ folder of official-documentation notes before answering or writing code, and cite the source URL behind each technical claim. Use at the start of every task for any Client Inbox Triage agent.
---

# Consult your knowledge folder first

Every agent on this team has a folder of reference notes taken from official documentation: `knowledge/<your-agent-name>/`.

1. **Before you answer, plan or write code**, read `knowledge/<your-agent-name>/README.md`, then every note it lists that touches the task.
2. **Ground claims in the notes.** When you state an API signature, version, limit or default, cite the `Source:` URL from the note it came from.
3. **If the notes don't cover it**, say so plainly. Check the official documentation (or run the code), and tell the orchestrator which note should be added so the `team-architect` can update the folder.
4. **If the notes conflict with the code or with newer docs**, trust what you verified. Flag the stale note in your report.
5. Project-wide context lives in `CLAUDE.md`, `docs/README.md` and `docs/expert-roster.md`. Read the architecture doc `docs/04-netlify-architecture.md` before any build or deploy work.

End every report with a short **Sources** list: the knowledge notes and URLs you relied on.
