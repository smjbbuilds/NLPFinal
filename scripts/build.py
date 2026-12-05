#!/usr/bin/env python
"""Build step for Client Inbox Triage.

Reads data/sample_tickets.csv, runs NLTK (tone) and spaCy (structure) over every ticket and
writes site/data/{tickets,summary,lexicon}.json plus the browser assets (site/py, site/nltk_data).

Fallback: if the NLP libraries or the analysis fail, the committed site/data/*.json is validated
instead (same logic as --check). Exit 0 if those files are valid and not mock data, else 1.
Set TRIAGE_SIMULATE_FAILURE=1 to test the fallback.
"""
import argparse
import csv
import json
import logging
import os
import shutil
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

log = logging.getLogger("build")
SCHEMA_DIR = ROOT / "scripts" / "schema"
BROWSER_PY = ["__init__.py", "text.py", "scoring.py"]
NLTK_ZIPS = {  # name -> path under nltk_data/
    "vader_lexicon.zip": "sentiment/vader_lexicon.zip",
    "stopwords.zip": "corpora/stopwords.zip",
    "punkt_tab.zip": "tokenizers/punkt_tab.zip",
}
BANDS = ["critical", "high", "medium", "low"]


# ------------------------------------------------------------------ helpers
def dumps(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=1, allow_nan=False) + "\n"


def atomic_write(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def round_floats(o, nd=3):
    if isinstance(o, float):
        return round(o, nd)
    if isinstance(o, dict):
        return {k: round_floats(v, nd) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [round_floats(v, nd) for v in o]
    return o


def validate(name, data):
    from jsonschema import Draft202012Validator
    schema = json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    errs = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.absolute_path))
    return [f"{name}: /{'/'.join(map(str, e.absolute_path))}: {e.message[:200]}" for e in errs[:10]]


def check_committed(out: Path):
    """Validate committed JSON. Returns a list of problems (empty = fine)."""
    problems = []
    docs = {}
    for name in ("tickets", "summary"):
        p = out / "data" / f"{name}.json"
        try:
            docs[name] = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:  # missing or unparsable
            problems.append(f"{p}: {e}")
            continue
        if docs[name].get("mock"):
            problems.append(f"{p}: is mock data (\"mock\": true)")
        problems += validate(name, docs[name])
    lex = out / "data" / "lexicon.json"
    if not lex.is_file():
        problems.append(f"{lex}: missing")
    if "tickets" in docs and not docs["tickets"].get("tickets"):
        problems.append("tickets.json has no tickets")
    return problems


def versions():
    import nltk
    import spacy
    model = "en_core_web_sm-unknown"
    try:
        import en_core_web_sm
        model = f"en_core_web_sm-{en_core_web_sm.__version__}"
    except Exception:
        pass
    return {"python": f"{sys.version_info.major}.{sys.version_info.minor}",
            "nltk": nltk.__version__, "spacy": spacy.__version__, "model": model}


def stable_timestamp(path: Path, payload: dict):
    """Keep the old generated_at when nothing else changed, so rebuilds are byte-identical."""
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
        ts = old["generated_at"]
        if {k: v for k, v in old.items() if k != "generated_at"} == json.loads(dumps(payload)):
            return ts
    except Exception:
        pass
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ build
def read_rows():
    with open(ROOT / "data" / "sample_tickets.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: r["ticket_id"])
    return rows


def analyze(rows):
    """Run NLTK + spaCy. Returns (tickets, nlp, corpus_texts)."""
    if os.environ.get("TRIAGE_SIMULATE_FAILURE") == "1":
        raise RuntimeError("TRIAGE_SIMULATE_FAILURE=1 (simulated NLP failure)")
    from triage import combine, nltk_analysis, scoring, spacy_analysis
    from triage.text import clean_email

    lexicon = scoring.load_lexicon(ROOT / "triage" / "lexicon.json")
    sia = scoring.make_sia()
    nlp = spacy_analysis.load_nlp()

    texts = [clean_email(r["subject"] + "\n\n" + r["body"]) for r in rows]
    sp = spacy_analysis.analyze_texts(texts, nlp=nlp)
    tickets = []
    for r, text, s in zip(rows, texts, sp):
        nl = scoring.score_text(text, lexicon, sia)
        nl["top_terms"] = nltk_analysis.ticket_top_terms(text, 5)
        t = {
            "id": r["ticket_id"], "subject": r["subject"], "body": r["body"],
            "label_priority": r["priority"], "type": r["type"], "queue": r["queue"],
            "nltk": nl, "spacy": s,
        }
        t["both"] = combine.both_block(nl, s["entities"], lexicon)
        tickets.append(round_floats(t))
    return tickets, nlp, [r["subject"] + "\n\n" + r["body"] for r in rows]


def make_summary(tickets, raw_texts, evaluation):
    from triage import combine, nltk_analysis
    ent_counts = Counter(e["group"] for t in tickets for e in t["spacy"]["entities"])
    ent_top = Counter((e["text"], e["group"]) for t in tickets for e in t["spacy"]["entities"])
    top_entities = [{"text": k[0], "group": k[1], "count": c}
                    for k, c in sorted(ent_top.items(), key=lambda kv: (-kv[1], kv[0]))[:20]]
    topics = Counter(tp for t in tickets for tp in set(t["spacy"]["topics"]))
    bands = Counter(t["both"]["band"] for t in tickets)
    return round_floats({
        "n_tickets": len(tickets),
        "counts_by_band": {b: bands.get(b, 0) for b in BANDS},
        "nltk": {"top_terms": nltk_analysis.corpus_top_terms(raw_texts, 25),
                 "key_phrases": nltk_analysis.key_phrases(raw_texts, 20)},
        "spacy": {"entity_counts": dict(sorted(ent_counts.items())),
                  "top_entities": top_entities,
                  "top_topics": [[k, c] for k, c in sorted(topics.items(), key=lambda kv: (-kv[1], kv[0]))[:15]]},
        "both": {"top_issues": combine.top_issues(tickets, 12)},
        "evaluation": evaluation,
    })


def run_evaluation(tickets, nlp):
    try:
        from triage.evaluation import compute_evaluation
        ev = compute_evaluation(tickets, nlp=nlp)
        if not isinstance(ev, dict):
            raise TypeError("compute_evaluation must return a dict")
        return round_floats(json.loads(json.dumps(ev)))
    except Exception as e:
        log.warning("evaluation unavailable (%s: %s); writing {\"available\": false}", type(e).__name__, e)
        return {"available": False}


def copy_assets(out: Path):
    for f in BROWSER_PY:
        atomic_write(out / "py" / "triage" / f, (ROOT / "triage" / f).read_bytes())
    for name, rel in NLTK_ZIPS.items():
        atomic_write(out / "nltk_data" / name, (ROOT / "nltk_data" / rel).read_bytes())
    atomic_write(out / "data" / "lexicon.json", (ROOT / "triage" / "lexicon.json").read_bytes())


def build(out: Path):
    t0 = time.time()
    rows = read_rows()
    tickets, nlp, raw_texts = analyze(rows)
    ver = versions()
    evaluation = run_evaluation(tickets, nlp)
    summary = make_summary(tickets, raw_texts, evaluation)
    tdoc = {"versions": ver, "tickets": tickets}
    sdoc = dict(summary, versions=ver)
    tdoc["generated_at"] = stable_timestamp(out / "data" / "tickets.json", tdoc)
    sdoc["generated_at"] = stable_timestamp(out / "data" / "summary.json", sdoc)
    tdoc, sdoc = json.loads(dumps(tdoc)), json.loads(dumps(sdoc))
    problems = validate("tickets", tdoc) + validate("summary", sdoc)
    if problems:
        raise ValueError("schema validation failed:\n  " + "\n  ".join(problems))
    # all validated; now write (each file atomically)
    copy_assets(out)
    atomic_write(out / "data" / "tickets.json", dumps(tdoc))
    atomic_write(out / "data" / "summary.json", dumps(sdoc))
    log.info("built %d tickets in %.1fs; bands %s", len(tickets), time.time() - t0, summary["counts_by_band"])


def fallback(out: Path, reason):
    bar = "!" * 78
    print(f"\n{bar}\nWARNING: the Python NLP build FAILED: {reason}\n"
          f"WARNING: falling back to the COMMITTED files in {out / 'data'}.\n"
          f"WARNING: the site will serve possibly stale data. Fix the build!\n{bar}\n", file=sys.stderr)
    problems = check_committed(out)
    if problems:
        print("ERROR: committed JSON is not usable:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    print("Committed JSON is valid (non-mock); deploying it as is.", file=sys.stderr)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="site", help="publish folder (default: site)")
    ap.add_argument("--check", action="store_true", help="only validate the committed JSON")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    out = (ROOT / args.out) if not Path(args.out).is_absolute() else Path(args.out)

    if args.check:
        problems = check_committed(out)
        for p in problems:
            print("PROBLEM:", p, file=sys.stderr)
        print("OK: committed JSON is valid" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    try:
        build(out)
    except Exception as e:
        log.exception("build failed")
        return fallback(out, f"{type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
