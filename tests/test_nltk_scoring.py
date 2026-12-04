import json
from pathlib import Path

import pytest

import triage  # noqa: F401  (adds the repo nltk_data folder to nltk.data.path)
from triage.nltk_analysis import corpus_top_terms, key_phrases, ticket_top_terms
from triage.scoring import analyze_message, load_lexicon, make_sia, priority, score_text
from triage.text import clean_email, content_tokens, tokenize

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def lex():
    return load_lexicon(str(ROOT / "triage" / "lexicon.json"))


@pytest.fixture(scope="module")
def sia():
    return make_sia()


def test_clean_removes_quotes_and_signature():
    raw = ("Hi, the export is broken.\n\n> On Monday you said it was fixed\n> it is not\n\n"
           "On Tue, 3 Mar 2026, Bob <b@x.com> wrote:\nold stuff\n")
    out = clean_email(raw)
    assert out == "Hi, the export is broken."
    sig = "The invoice is wrong.\n\nBest regards,\nJane Doe\nCEO | ACME"
    assert clean_email(sig) == "The invoice is wrong."
    assert clean_email("Cheers\nSent from my iPhone") == "Cheers"
    assert clean_email(clean_email(sig)) == clean_email(sig)
    assert clean_email("") == ""


def test_tokenizers():
    assert tokenize("It is DOWN :(") == ["it", "is", "down", ":("]
    assert tokenize("sooooo bad")[0] == "sooo"
    toks = content_tokens("Hi team, the dashboard is not loading, thanks")
    assert "dashboard" in toks and "hi" not in toks and "the" not in toks


def test_vader_on_raw_text_keeps_caps_and_exclamations(lex, sia):
    calm = score_text("This is unacceptable.", lex, sia)["vader"]["compound"]
    loud = score_text("This is UNACCEPTABLE!!!", lex, sia)["vader"]["compound"]
    assert loud < calm < 0


def test_angry_more_frustrated_than_calm(lex, sia):
    angry = score_text("I am furious, this is terrible and awful service. I hate it!", lex, sia)
    calm = score_text("Thanks, great work, I love the new report page.", lex, sia)
    assert angry["frustration"] > calm["frustration"] + 0.3
    assert calm["frustration"] < 0.1


def test_urgent_down_is_critical_or_high(lex, sia):
    r = analyze_message("URGENT!!! site is DOWN", lex, sia)
    assert r["priority"]["band"] in ("critical", "high")
    terms = [h["term"] for h in r["nltk"]["urgency_hits"]]
    assert "urgent" in terms and "down" in terms


def test_polite_brochure_request_is_low(lex, sia):
    r = analyze_message("Hello, could you please send me your brochure and pricing? Thank you.", lex, sia)
    assert r["priority"]["band"] == "low"


def test_caps_and_exclamations_increase_score(lex, sia):
    base = analyze_message("the dashboard is not loading and we need help", lex, sia)
    loud = analyze_message("the dashboard is not loading and we NEED HELP NOW!!!", lex, sia)
    assert loud["nltk"]["signals"]["caps_words"] >= 2
    assert loud["nltk"]["signals"]["exclamations"] == 3
    assert loud["priority"]["priority_score"] > base["priority"]["priority_score"]


def test_negation_is_respected(lex, sia):
    good = score_text("The service is good.", lex, sia)["vader"]["compound"]
    notgood = score_text("The service is not good.", lex, sia)["vader"]["compound"]
    assert good > 0 > notgood


def test_lexicon_multiword_matching(lex, sia):
    r = score_text("We need this as soon as possible, it is not working and we fear data loss. Fix right away.",
                   lex, sia)
    terms = {h["term"] for h in r["urgency_hits"]}
    assert {"as soon as possible", "not working", "data loss", "right away"} <= terms
    # longest match wins: no stray "soon"/"possible" unigrams double counted
    assert len(terms) == len(r["urgency_hits"])


def test_entity_boosts(lex, sia):
    block = score_text("Order is late and the invoice total is wrong, cancel otherwise", lex, sia)
    plain = priority(block, None, lex)
    boosted = priority(block, ["money", "order_id", "ticket_id", "date"], lex)
    delta = sum(lex["entity_boosts"].values())
    assert boosted["priority_score"] == min(100, plain["priority_score"] + delta)
    assert any("money amount mentioned (spaCy)" in s for s in boosted["reasons"])
    assert priority(block, [], lex) == plain
    assert 0 <= boosted["priority_score"] <= 100


def test_reasons_cite_source(lex, sia):
    r = analyze_message("URGENT outage, this is terrible!!!", lex, sia)
    assert any("urgency keyword 'outage' (NLTK)" in s for s in r["priority"]["reasons"])
    assert all(s.endswith(")") or "points" in s for s in r["priority"]["reasons"])


def test_determinism(lex, sia):
    t = "URGENT: the API is down since 9am!!! Please fix ASAP."
    assert analyze_message(t, lex, sia) == analyze_message(t, lex, make_sia())
    assert analyze_message(t, lex) == analyze_message(t, lex)


def test_analyze_message_shape(lex):
    r = analyze_message("Hi,\nThe invoice export is broken again!\n\nBest regards,\nAnn", lex)
    assert set(r) == {"nltk", "priority"}
    n = r["nltk"]
    assert set(n) == {"vader", "frustration", "urgency", "urgency_hits", "signals", "reasons", "top_terms"}
    assert set(n["vader"]) == {"neg", "neu", "pos", "compound"}
    assert set(n["signals"]) == {"caps_words", "exclamations"}
    assert 0 <= n["frustration"] <= 1 and 0 <= n["urgency"] <= 1
    assert isinstance(r["priority"]["priority_score"], int)
    assert r["priority"]["band"] in ("critical", "high", "medium", "low")
    assert "invoice" in n["top_terms"] and "ann" not in n["top_terms"]
    json.dumps(r)


def test_lexicon_shape(lex):
    assert lex["version"] == 1
    assert set(lex["bands"]) == {"critical", "high", "medium"}
    assert set(lex["entity_boosts"]) == {"money", "order_id", "ticket_id", "date"}
    assert all(0 < v <= 1 for v in lex["urgency_terms"].values())


def test_corpus_functions():
    texts = ["The password reset email never arrives.", "Password reset link is broken.",
             "Please help: password reset fails.", "Password reset again, still failing.",
             "Invoice total is wrong"]
    top = corpus_top_terms(texts, 3)
    assert top[0] == ["password", 4]
    assert any(p == "password reset" for p, _ in key_phrases(texts, 5))
    assert ticket_top_terms("login login login broken dashboard", 2) == ["login", "broken"]


