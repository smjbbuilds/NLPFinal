#!/usr/bin/env python3
"""Build a small, reproducible English sample of support tickets.

Source dataset: Tobi-Bueck/customer-support-tickets (Hugging Face), file
aa_dataset-tickets-multi-lang-5-2-50-version.csv, licence CC BY-NC 4.0.

Usage:
    python3 -I scripts/make_sample.py SOURCE [--out data/sample_tickets.csv]
                                             [--n 300] [--seed 42] [--sha256 HEX]
                                             [--exclude data/sample_tickets.csv]
                                             [--id-prefix TCK]

--exclude takes a CSV with a source_row column (e.g. the evaluation sample);
those source rows are removed from the pool before sampling, which makes the
result disjoint from it. The dev slice is made with:
    python3 -I scripts/make_sample.py SOURCE --out data/dev_tickets.csv \\
        --n 100 --seed 43 --exclude data/sample_tickets.csv --id-prefix DEV

SOURCE is a local path or an https:// URL to the CSV. Only the Python
standard library is used, so the result does not depend on pandas versions.
"""
import argparse
import csv
import hashlib
import random
import sys
import tempfile
import urllib.request

EXPECTED_SHA256 = "f187c090e59581c2bbf3aa1377c8db4dd647464ecf2ae51bf8966e42e0ed6bc0"
OUT_COLUMNS = ["ticket_id", "source_row", "subject", "body", "priority", "type", "queue", "tags"]


def fetch(source):
    """Return a local path for SOURCE, downloading it first if it is a URL."""
    if source.startswith(("http://", "https://")):
        tmp = tempfile.NamedTemporaryFile(suffix=".csv", delete=False)
        with urllib.request.urlopen(source, timeout=300) as resp:
            while chunk := resp.read(1 << 20):
                tmp.write(chunk)
        tmp.close()
        return tmp.name
    return source


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def clean(text):
    """The source stores line breaks as a literal backslash-n and some <br> tags."""
    text = (text or "").replace("\\n", "\n").replace("<br>", "\n")
    return text.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="path or URL of aa_dataset-tickets-multi-lang-5-2-50-version.csv")
    ap.add_argument("--out", default="data/sample_tickets.csv")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sha256", default=EXPECTED_SHA256,
                    help="expected SHA-256 of the source file ('' to skip the check)")
    ap.add_argument("--exclude", default="",
                    help="CSV with a source_row column; those rows are not eligible (keeps slices disjoint)")
    ap.add_argument("--id-prefix", default="TCK", help="prefix of the generated ticket_id (default TCK)")
    args = ap.parse_args()

    path = fetch(args.source)
    digest = sha256(path)
    if args.sha256 and digest != args.sha256:
        sys.exit(f"SHA-256 mismatch: got {digest}, expected {args.sha256}")

    csv.field_size_limit(10_000_000)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # source_row = 0-based data row index in the original CSV (header excluded).
    english = [(i, r) for i, r in enumerate(rows) if r.get("language") == "en" and (r.get("body") or "").strip()]
    if args.exclude:
        with open(args.exclude, newline="", encoding="utf-8") as f:
            skip = {int(r["source_row"]) for r in csv.DictReader(f)}
        english = [t for t in english if t[0] not in skip]
    picked = sorted(random.Random(args.seed).sample(english, args.n), key=lambda t: t[0])

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLUMNS)
        w.writeheader()
        for n, (i, r) in enumerate(picked, start=1):
            tags = [r.get(f"tag_{k}", "").strip() for k in range(1, 9)]
            w.writerow({
                "ticket_id": f"{args.id_prefix}-{n:04d}",
                "source_row": i,
                "subject": clean(r.get("subject")),
                "body": clean(r.get("body")),
                "priority": r.get("priority", "").strip(),
                "type": r.get("type", "").strip(),
                "queue": r.get("queue", "").strip(),
                "tags": "|".join(t for t in tags if t),
            })

    print(f"source sha256 {digest}; {len(rows)} rows, {len(english)} English; wrote {len(picked)} to {args.out}")


if __name__ == "__main__":
    main()
