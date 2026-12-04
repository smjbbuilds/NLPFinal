# Noun chunks, lemmas, dependency parse and token flags (request topics)

Source:
- https://spacy.io/usage/linguistic-features#pos-tagging, #lemmatization, #dependency-parse, #noun-chunks, #navigating (official source `website/docs/usage/linguistic-features.mdx`)
- https://spacy.io/api/token (`website/docs/api/token.mdx`)
- https://spacy.io/api/span (`website/docs/api/span.mdx`)
- https://spacy.io/models/en (parser label list, scraped via Firecrawl)

Fetch note: direct spacy.io requests were blocked by the sandbox proxy (403); the pages were read from the official .mdx sources in explosion/spaCy master.
Outputs marked "verified" come from spaCy 3.8.18 + en_core_web_sm 3.8.0 (2026-12-04).

## Noun chunks
"Base noun phrases": flat phrases with a noun as head, such as "the lavish green grass". They need the **parser**.
```python
for chunk in doc.noun_chunks:          # Span objects
    chunk.text, chunk.root.text, chunk.root.dep_, chunk.root.head.text, chunk.lemma_
```
Docs example "Autonomous cars shift insurance liability toward manufacturers":
`Autonomous cars / cars / nsubj / shift`, `insurance liability / liability / dobj / shift`, `manufacturers / manufacturers / pobj / toward`.

## Navigating the tree
- Every token has **exactly one head** (`token.head`; ROOT's head is itself). `token.dep_` is the arc label (`token.dep` is the hash).
- `token.children`, `token.lefts`, `token.rights`, `token.n_lefts`, `token.n_rights`, `token.subtree` (ordered phrase), `token.ancestors`, `token.is_ancestor(t)`, `token.conjuncts`.
- Match arcs "from below" (iterate tokens, check `tok.dep_` and `tok.head`). This is simpler than iterating verbs and then their children.
- `doc.has_annotation("DEP")` tells you whether the parse exists; `Span.root` is the head token of any span; `Span.sent` is its sentence.

## Lemmas and POS
- `token.lemma_`: the base form. en_core_web_sm uses the **rule** lemmatizer (`nlp.get_pipe("lemmatizer").mode == "rule"`), which needs `Token.pos` from tagger + attribute_ruler.
- Docs example: "I was reading the paper." gives `['I', 'be', 'read', 'the', 'paper', '.']`.
- `token.pos_` is the coarse Universal POS (VERB, NOUN, PROPN, AUX, ...); `token.tag_` is the fine Penn tag (VBD, NN, ...).
- `Span.lemma_` joins the token lemmas plus whitespace, so you can use `chunk.lemma_` to group "refunds" with "refund".

## Dependency labels that matter for requests (`spacy.explain`, verified)
| Label | Meaning | Use in triage |
|---|---|---|
| `ROOT` | root | main verb ("cancel", "need") or copula "is" |
| `dobj` | direct object | the thing requested: "subscription", "refund", "password" |
| `nsubj` | nominal subject | who/what ("I", "The invoice") |
| `neg` | negation modifier | "n't"/"not": "can't access" means a problem, not a request |
| `xcomp` | open clausal complement | "want to **upgrade**": the real action under want/need/try |
| `aux` | auxiliary | "Can you", "to" before an infinitive |
| `pobj` / `prep` | object of preposition / prepositional modifier | "for the damaged router", "since Monday" |
| `compound`, `amod`, `poss`, `det` | compound, adjectival modifier, possession modifier, determiner | parts of a chunk |
| `acomp` | adjectival complement | "is **wrong**" (complaint) |
Full parser label set (model page): ROOT acl acomp advcl advmod agent amod appos attr aux auxpass case cc ccomp compound conj csubj csubjpass dative dep det dobj expl intj mark meta neg nmod npadvmod nsubj nsubjpass nummod oprd parataxis pcomp pobj poss preconj predet prep prt punct quantmod relcl xcomp.

## Verified parses of support sentences
```text
Please cancel my subscription.          ROOT=cancel  dobj=subscription   chunks: 'my subscription'(dobj->cancel)
I need a refund for the damaged router. ROOT=need    dobj=refund         chunks: 'I','a refund'(dobj),'the damaged router'(pobj->for)
                                        lemma: damaged->damage (VERB, amod)
We can't access the admin dashboard...  ROOT=access  aux=ca(lemma can) neg=n't(lemma not) dobj=dashboard
Can you reset my password?              ROOT=reset   aux=Can nsubj=you dobj=password
I want to upgrade our plan to Enterprise. ROOT=want  xcomp=upgrade (aux 'to')  dobj=plan (head upgrade)
The invoice is wrong.                   ROOT=is(lemma be) acomp=wrong nsubj=invoice   (no dobj)
```

## Request-extraction recipe
```python
def request_of(sent):
    root = sent.root
    verb = next((c for c in root.children if c.dep_ == "xcomp" and c.pos_ == "VERB"), root)  # want/need/like to X
    negated = any(c.dep_ == "neg" for c in verb.children) or any(c.dep_ == "neg" for c in root.children)
    obj = next((c for c in verb.children if c.dep_ in ("dobj", "attr")), None)
    topic = None
    if obj is not None:
        chunk = next((nc for nc in sent.doc.noun_chunks if nc.root == obj), None)
        topic = " ".join(t.lemma_.lower() for t in (chunk or [obj]) if not (t.is_stop or t.is_punct))
    return {"verb": verb.lemma_.lower(), "negated": negated, "object": topic}

topics = [" ".join(t.lemma_.lower() for t in nc if not (t.is_stop or t.is_punct or t.like_num)) for nc in doc.noun_chunks]
topics = [t for t in topics if t]          # 'my subscription' -> 'subscription'; pronoun-only chunks ('I', 'you') -> '' -> dropped
```

## Token flags
`is_stop` (in `nlp.Defaults.stop_words`), `is_punct`, `like_num` ("10.9", "10", "ten"), `is_digit`, `is_alpha`, `like_email`, `like_url`,
`shape_` ("Xxxx", "dddd"; runs are capped at 4 characters), `idx` (character offset), `i` (token index), `text_with_ws`, `whitespace_`, `norm_`.

## Gotchas
- **"Please" is a stop word** in spaCy's English list (verified: `is_stop=True`); so are "my", "can", "the", "since". Stop-word filtering is fine for topics but don't use it to drop politeness cues before sentiment.
- `can't` is tokenized `ca` + `n't`; their lemmas are `can` and `not` (verified). Use `lemma_`, not `text`, for verbs and negation.
- `noun_chunks` includes pronoun chunks ("I", "We", "you"). Filter chunks whose root `pos_ == "PRON"`.
- Copula sentences ("The invoice is wrong") have ROOT=`is`/lemma `be` and **no dobj**. Fall back to the `nsubj` chunk as the topic.
- `Enterprise` (capitalized mid-sentence) was tagged NOUN and lemmatized to `enterprise`, so lowercasing lemmas can lose proper-noun case. Keep `text` for display.
- `doc.noun_chunks` raises **E029** without the parser; `doc.sents` raises **E030** (verified). Don't exclude `parser`.
- Without the tagger, the rule lemmatizer warns **W108** and returns unlemmatized forms.
- Parses of fragments ("Refund pls!!", signature blocks, quoted reply chains) are unreliable. Strip quoted replies and signatures before parsing.
