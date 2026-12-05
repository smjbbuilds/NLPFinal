"""Checks on the committed build output (run `python scripts/build.py` first if you changed inputs)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def tickets_doc():
    return load(SITE / "data" / "tickets.json")


@pytest.fixture(scope="module")
def summary_doc():
    return load(SITE / "data" / "summary.json")


def errors(schema_name, doc):
    schema = load(ROOT / "scripts" / "schema" / f"{schema_name}.schema.json")
    Draft202012Validator.check_schema(schema)
    return [e.message for e in Draft202012Validator(schema).iter_errors(doc)]


def test_tickets_match_schema(tickets_doc):
    assert errors("tickets", tickets_doc) == []


def test_summary_matches_schema(summary_doc):
    assert errors("summary", summary_doc) == []


def test_not_mock(tickets_doc, summary_doc):
    assert "mock" not in tickets_doc and "mock" not in summary_doc


def test_300_tickets_sorted(tickets_doc, summary_doc):
    ids = [t["id"] for t in tickets_doc["tickets"]]
    assert len(ids) == 300 == summary_doc["n_tickets"]
    assert ids == sorted(ids) and len(set(ids)) == 300


def test_every_ticket_has_all_blocks(tickets_doc):
    for t in tickets_doc["tickets"]:
        assert t["nltk"] and t["spacy"] and t["both"], t["id"]
        assert t["spacy"]["html"]
        assert 0 <= t["both"]["priority_score"] <= 100


def test_band_counts_consistent(tickets_doc, summary_doc):
    counts = {}
    for t in tickets_doc["tickets"]:
        counts[t["both"]["band"]] = counts.get(t["both"]["band"], 0) + 1
    assert {b: counts.get(b, 0) for b in summary_doc["counts_by_band"]} == summary_doc["counts_by_band"]


def test_top_issues_ranked(summary_doc):
    issues = summary_doc["both"]["top_issues"]
    assert 0 < len(issues) <= 12
    assert [i["score"] for i in issues] == sorted((i["score"] for i in issues), reverse=True)


def test_lexicon_copy_identical():
    assert (SITE / "data" / "lexicon.json").read_bytes() == (ROOT / "triage" / "lexicon.json").read_bytes()


@pytest.mark.parametrize("f", ["__init__.py", "text.py", "scoring.py"])
def test_browser_python_identical(f):
    assert (SITE / "py" / "triage" / f).read_bytes() == (ROOT / "triage" / f).read_bytes()


@pytest.mark.parametrize("name,rel", [("vader_lexicon.zip", "sentiment"), ("stopwords.zip", "corpora"),
                                      ("punkt_tab.zip", "tokenizers")])
def test_nltk_zips_identical(name, rel):
    assert (SITE / "nltk_data" / name).read_bytes() == (ROOT / "nltk_data" / rel / name).read_bytes()


def test_check_flag_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
