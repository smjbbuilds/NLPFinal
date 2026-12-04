---
name: task-delegation
description: Break Client Inbox Triage work into parallel waves, pick the right expert subagent, write self-contained briefs and verify what comes back. Use when planning or coordinating multi-agent work.
---

# Delegating work to the expert team

1. **Plan in waves by dependency.** Launch every expert whose inputs are ready **at the same time**, in one message with several Agent calls. Wait only when one expert needs another's output.
   - Wave 1: `data-curator`, `nltk-expert`, `spacy-expert`.
   - Wave 2: `build-pipeline-engineer`, `pyodide-engineer`, `frontend-engineer`, `dataviz-engineer`, `netlify-engineer`.
   - Wave 3: `qa-engineer`, `nlp-evaluator`.
   - Peer reviews run in parallel too.
2. **Write self-contained briefs.** A subagent starts with a fresh context. Every brief includes:
   - the goal;
   - the exact files to read and write;
   - the contract (`triage-data-contract`);
   - what is already done or ruled out;
   - the acceptance check ("`python scripts/build.py` exits 0 and `pytest` passes").
3. **Give each expert distinct files.** Two agents never edit the same file at once.
4. **Verify, don't trust.** Re-run the expert's check yourself. Read the diff, look for stubs, TODOs and silently skipped work, and send concrete defects back.
5. **Report honestly.** Pass failures and weak metrics through as-is. Never claim something passed that you did not see pass.
