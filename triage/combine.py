"""Combine the NLTK and spaCy results into the "NLTK + spaCy" fields."""
from collections import defaultdict

from .scoring import priority


def both_block(nltk_block, entities, lexicon):
    """Priority from NLTK urgency/frustration plus the distinct spaCy entity groups."""
    groups = sorted({e["group"] for e in entities})
    return priority(nltk_block, groups, lexicon)


def top_issues(tickets, n=12):
    """spaCy topics ranked by count x mean priority score (ties: count, then name)."""
    scores = defaultdict(list)
    for t in tickets:
        for topic in set(t["spacy"]["topics"]):
            scores[topic].append(t["both"]["priority_score"])
    rows = []
    for topic, vals in scores.items():
        mean = sum(vals) / len(vals)
        rows.append({"topic": topic, "count": len(vals),
                     "mean_priority": round(mean, 1), "score": round(len(vals) * mean, 1)})
    rows.sort(key=lambda r: (-r["score"], -r["count"], r["topic"]))
    return rows[:n]
