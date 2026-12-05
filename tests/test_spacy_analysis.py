"""Tests for triage.spacy_analysis (needs spaCy + en_core_web_sm; build time only)."""
import json
import re
from pathlib import Path

import pytest

from triage.spacy_analysis import LABEL_GROUP, analyze_texts, load_nlp

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def nlp():
    return load_nlp()


def run(nlp, text):
    return analyze_texts([text], nlp)[0]


def ents(res, label):
    return [e["text"] for e in res["entities"] if e["label"] == label]


def test_pipeline_order(nlp):
    names = nlp.pipe_names
    assert names.index("entity_ruler") == names.index("ner") - 1


@pytest.mark.parametrize("text,expected", [
    ("Please see #48213 today.", "#48213"),
    ("Re: TKT-10293 is still open.", "TKT-10293"),
    ("Following up on TCK-0001.", "TCK-0001"),
    ("Following up on ticket 55120 please.", "ticket 55120"),
    ("Escalate ticket #77310 now.", "#77310"),
])
def test_ticket_id_patterns(nlp, text, expected):
    assert expected in ents(run(nlp, text), "TICKET_ID")


@pytest.mark.parametrize("text,expected", [
    ("Where is ORD-99812?", "ORD-99812"),
    ("Order 123-4567 shows two payments.", "123-4567"),
    ("Reference PO-7781 please.", "PO-7781"),
    ("About order #5521 from last week.", "#5521"),
])
def test_order_id_patterns(nlp, text, expected):
    assert expected in ents(run(nlp, text), "ORDER_ID")


def test_product_patterns_case_insensitive(nlp):
    res = run(nlp, "the acme billing portal and SyncPro keep failing, also Microsoft Teams.")
    products = [t.lower() for t in ents(res, "PRODUCT")]
    assert "acme billing portal" in products and "syncpro" in products and "microsoft teams" in products


def test_money_includes_currency_symbol(nlp):
    res = run(nlp, "We were charged $49.99 twice and then $1,200 more.")
    assert "$49.99" in ents(res, "MONEY") and "$1,200" in ents(res, "MONEY")


def test_group_mapping(nlp):
    res = run(nlp, "Maria Lopez from Globex Corp wrote on Monday about $20 and ticket #48213 for SyncPro in Chicago, order ORD-1234.")
    by_label = {e["label"]: e["group"] for e in res["entities"]}
    assert by_label["PERSON"] == "person"
    assert by_label["MONEY"] == "money"
    assert by_label["TICKET_ID"] == "ticket_id"
    assert by_label["ORDER_ID"] == "order_id"
    assert by_label["PRODUCT"] == "product"
    assert by_label["DATE"] == "date"
    for e in res["entities"]:
        assert e["group"] == LABEL_GROUP.get(e["label"], "other")


def test_entity_offsets_match_text(nlp):
    text = "Hi, this is Maria Lopez. Ticket #48213 and SyncPro crash since Monday."
    for e in run(nlp, text)["entities"]:
        assert text[e["start"]:e["end"]] == e["text"]


def test_placeholders_and_greetings_skipped(nlp):
    text = "Dear Customer Support Team,\n\nMy account <acc_num> is locked. Call <name> on <tel_num> or write to <email>."
    res = run(nlp, text)
    for e in res["entities"]:
        assert not re.search(r"<[a-z_]+>", e["text"])
        assert not e["text"].lower().startswith("dear")
        assert e["text"].lower() not in {"customer support team", "support team", "customer support"}
    assert not any(re.search(r"<|>|acc_num|tel_num", t) for t in res["topics"])


def test_topics_billing_email(nlp):
    res = run(nlp, "Subject: Duplicate invoice\n\nWe were charged twice on our latest invoice and the billing portal shows the wrong payment. Please refund the extra charge.")
    assert res["topics"] and len(res["topics"]) <= 5
    assert "billing issue" in res["topics"]
    assert "refund request" in res["topics"]


def test_topics_login_email(nlp):
    res = run(nlp, "Hello, our team cannot log in to the dashboard. The password reset link for my account is not working and the login page shows an error.")
    assert res["topics"]
    assert "login problem" in res["topics"]
    for t in res["topics"]:
        assert t == t.lower() and 1 <= len(t.split()) <= 3


def test_requests_with_negation(nlp):
    res = run(nlp, "I can't reset my password. Please refund my order.")
    reqs = {(r["verb"], r["object"]): r["negated"] for r in res["requests"]}
    assert reqs[("reset", "password")] is True
    assert reqs[("refund", "order")] is False
    assert len(res["requests"]) <= 3


def test_html_fragment(nlp):
    res = run(nlp, "Ticket #48213: SyncPro is down since Monday.")
    assert isinstance(res["html"], str)
    assert "<mark" in res["html"]
    assert "<!DOCTYPE" not in res["html"]
    assert "TICKET_ID" in res["html"]


def test_html_without_entities_is_string(nlp):
    assert isinstance(run(nlp, "ok")["html"], str)


def test_colors_json_is_readable_palette():
    data = json.loads((ROOT / "triage" / "spacy_colors.json").read_text())

    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    fg = lum(data["text"])
    for label in ("TICKET_ID", "ORDER_ID", "PRODUCT", "MONEY", "DATE", "PERSON", "ORG"):
        bg = lum(data["colors"][label])
        assert (bg + 0.05) / (fg + 0.05) >= 7, label


def test_batch_and_determinism(nlp):
    texts = ["Invoice problem with ORD-99812", "Cannot log in to SyncPro"] * 5
    a = analyze_texts(texts, nlp)
    b = analyze_texts(texts, nlp)
    assert len(a) == 10 and a == b


def test_entity_test_cases_report(nlp, capsys):
    """Report-only exact-match P/R per label on data/entity_test_cases.jsonl (no assertions on score)."""
    path = ROOT / "data" / "entity_test_cases.jsonl"
    if not path.exists():
        pytest.skip("entity_test_cases.jsonl not present")
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    results = analyze_texts([c["text"] for c in cases], nlp)
    tp, fp, fn = {}, {}, {}
    for case, res in zip(cases, results):
        gold = {(e["start"], e["end"], e["label"]) for e in case["entities"]}
        pred = {(e["start"], e["end"], e["label"]) for e in res["entities"] if e["group"] != "other"}
        for key, bucket in ((gold & pred, tp), (pred - gold, fp), (gold - pred, fn)):
            for _, _, lab in key:
                bucket[lab] = bucket.get(lab, 0) + 1
    with capsys.disabled():
        print("\nlabel      tp  fp  fn  precision recall")
        for lab in sorted(set(tp) | set(fp) | set(fn)):
            t, f, n = tp.get(lab, 0), fp.get(lab, 0), fn.get(lab, 0)
            print(f"{lab:10} {t:3} {f:3} {n:3}  {t / max(1, t + f):.2f}      {t / max(1, t + n):.2f}")
    assert sum(tp.values()) > 0


def test_products_not_misread_as_people_or_orgs(nlp):
    res = run(nlp, "Subject line\n\nThe Mac Mini and Ableton Live crash. Implementing Redis with Rails is slow.")
    products = ents(res, "PRODUCT")
    assert "Mac Mini" in products and "Ableton Live" in products and "Redis" in products
    assert not ents(res, "PERSON")


def test_generic_phrases_are_not_companies(nlp):
    res = run(nlp, "Slow Loading Times\n\nUsers report problems. Digital Strategies need work at Medical Systems.")
    assert not [e for e in res["entities"] if e["group"] in ("company", "person", "place")]


def test_version_numbers_and_durations_are_not_dates(nlp):
    res = run(nlp, "We upgraded Oracle Database 19c and Microsoft Office 2021. It fails daily during peak hours.")
    assert not ents(res, "DATE") and not ents(res, "TIME")


def test_ambiguous_product_words_need_capitals(nlp):
    res = run(nlp, "Put it in a box and zoom in on the notion of an outlook.")
    assert not ents(res, "PRODUCT")


def test_topics_are_capped_and_readable(nlp):
    text = ("Cannot log in\n\nI cannot log in to my account. My password reset fails. "
            "Also the invoice shows a wrong charge and my device is slow with a variety of options.")
    topics = run(nlp, text)["topics"]
    assert 1 <= len(topics) <= 3 and "login problem" in topics and "variety" not in topics
