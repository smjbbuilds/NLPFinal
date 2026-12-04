#!/usr/bin/env python3
"""Verify gold spans in data/entity_test_cases.jsonl.

Checks that text[start:end] == entity text for every span, that labels are
allowed, that spans do not overlap, that urgency labels are valid, that ids are
unique and that PRODUCT spans appear in data/entity_test_products.json.
Exit code 1 on any problem.

Usage: python3 -I scripts/check_entity_cases.py [cases.jsonl] [products.json]
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = {"PERSON", "ORG", "PRODUCT", "DATE", "MONEY", "TICKET_ID", "ORDER_ID"}
URGENCY = {"high", "medium", "low"}


def main(argv):
    cases_path = Path(argv[1]) if len(argv) > 1 else ROOT / "data" / "entity_test_cases.jsonl"
    prod_path = Path(argv[2]) if len(argv) > 2 else ROOT / "data" / "entity_test_products.json"
    products = set(json.loads(prod_path.read_text(encoding="utf-8"))["products"])
    errors, labels, ids, n = [], Counter(), set(), 0
    for ln, line in enumerate(cases_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        n += 1
        c = json.loads(line)
        cid, text = c.get("id"), c["text"]
        if cid in ids:
            errors.append(f"{cid}: duplicate id")
        ids.add(cid)
        if c.get("expected_urgency") not in URGENCY:
            errors.append(f"{cid}: bad expected_urgency {c.get('expected_urgency')!r}")
        prev_end = -1
        for e in sorted(c["entities"], key=lambda e: e["start"]):
            labels[e["label"]] += 1
            if e["label"] not in LABELS:
                errors.append(f"{cid}: unknown label {e['label']}")
            if text[e["start"]:e["end"]] != e["text"]:
                errors.append(f"{cid}: text[{e['start']}:{e['end']}]={text[e['start']:e['end']]!r} != {e['text']!r}")
            if e["start"] < prev_end:
                errors.append(f"{cid}: overlapping span {e['text']!r}")
            prev_end = e["end"]
            if e["label"] == "PRODUCT" and e["text"] not in products:
                errors.append(f"{cid}: product {e['text']!r} not in {prod_path.name}")
            if e["label"] == "MONEY" and "$" not in e["text"] and "dollars" not in e["text"]:
                errors.append(f"{cid}: MONEY span without currency {e['text']!r}")
    missing = LABELS - set(labels)
    if missing:
        errors.append(f"labels never used: {sorted(missing)}")
    print(f"{n} cases, {sum(labels.values())} spans: {dict(sorted(labels.items()))}")
    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
