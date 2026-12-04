# NLTK tokenizers: word, sentence, Treebank, Tweet and Regexp

Source (fetched 2026-12-04):
- https://www.nltk.org/api/nltk.tokenize.html
- https://www.nltk.org/api/nltk.tokenize.punkt.html
- https://www.nltk.org/api/nltk.tokenize.casual.html
- https://www.nltk.org/api/nltk.tokenize.treebank.html
- https://www.nltk.org/api/nltk.tokenize.regexp.html
- https://www.nltk.org/howto/tokenize.html

The fetches went through Firecrawl, because direct HTTP to www.nltk.org is blocked from this sandbox. Outputs marked "(tested)" come from NLTK 3.10.4 on CPython 3.13 with the `punkt_tab` data package.

## word_tokenize and sent_tokenize
```python
nltk.tokenize.sent_tokenize(text, language='english')
nltk.tokenize.word_tokenize(text, language='english', preserve_line=False)
```
- `sent_tokenize` uses "NLTK's recommended sentence tokenizer (currently PunktSentenceTokenizer for the specified language)". `language` is "the model name in the Punkt corpus".
- `word_tokenize` is "an improved TreebankWordTokenizer along with PunktSentenceTokenizer". It splits into sentences first unless `preserve_line=True`.
- Both functions need the **`punkt_tab`** data package, and raise `LookupError: Resource 'punkt_tab' not found` without it (tested).
```python
>>> sent_tokenize("Hi team, I can't log in!!! This is URGENT. Mr. Smith said it'd be fixed by 5 p.m. yesterday.")
["Hi team, I can't log in!!!", 'This is URGENT.', "Mr. Smith said it'd be fixed by 5 p.m. yesterday."]   # (tested)
>>> word_tokenize(same)
['Hi','team',',','I','ca',"n't",'log','in','!','!','!','This','is','URGENT','.','Mr.','Smith',...]   # (tested)
>>> word_tokenize(same, preserve_line=True)   # no sentence split: the inner "URGENT." keeps its period
[..., 'This', 'is', 'URGENT.', 'Mr.', ...]   # (tested)
```

## PunktTokenizer (loads punkt_tab)
```python
from nltk.tokenize import PunktTokenizer
PunktTokenizer(lang='english')          # subclass of PunktSentenceTokenizer; reads params from data files
.tokenize(text)  .span_tokenize(text)
PunktSentenceTokenizer(train_text=None, verbose=False, lang_vars=None, token_cls=PunktToken)
nltk.tokenize.punkt.load_punkt_params(lang_dir); save_punkt_params(params, dir='/tmp/punkt_tab')
```
The docs say that Punkt "knows that the periods in Mr. Smith and Johann S. Bach do not mark sentence boundaries". Whitespace and newlines inside a sentence are kept. Trailing punctuation is attached to the sentence (realign_boundaries). The data folder `tokenizers/punkt_tab/english/` holds `abbrev_types.txt`, `collocations.tab`, `ortho_context.tab` and `sent_starters.txt`, all plain text with no pickles (tested).

## TreebankWordTokenizer
```python
from nltk.tokenize import TreebankWordTokenizer
TreebankWordTokenizer().tokenize(text, convert_parentheses=False, return_str=False) -> list[str]
TreebankWordTokenizer().span_tokenize(text) -> Iterator[tuple[int, int]]
TreebankWordDetokenizer().detokenize(tokens, convert_parentheses=False) -> str
```
This tokenizer splits contractions (`don't` becomes `do n't`) and makes most punctuation separate tokens. It only separates a period at the **end of a line**, so call it per sentence:
```python
>>> TreebankWordTokenizer().tokenize("They'll save and invest more.")
['They', "'ll", 'save', 'and', 'invest', 'more', '.']            # docs
>>> TreebankWordTokenizer().tokenize("hi, my name can't hello,")
['hi', ',', 'my', 'name', 'ca', "n't", 'hello', ',']               # docs
```

## TweetTokenizer (casual)
```python
from nltk.tokenize import TweetTokenizer, casual_tokenize
TweetTokenizer(preserve_case=True, reduce_len=False, strip_handles=False, match_phone_numbers=True)
casual_tokenize(text, preserve_case=True, reduce_len=False, strip_handles=False, match_phone_numbers=True)
```
- `preserve_case=False` lowercases everything except emoticons.
- `reduce_len=True` replaces repeated character runs of length 3 or more with runs of length 3.
- `strip_handles=True` removes @handles.
- The tokenizer keeps emoticons, #hashtags, URLs and contractions as single tokens. It needs **no data download**.
```python
>>> TweetTokenizer(strip_handles=True, reduce_len=True).tokenize('@remy: This is waaaaayyyy too much for you!!!!!!')
[':', 'This', 'is', 'waaayyy', 'too', 'much', 'for', 'you', '!', '!', '!']     # docs
>>> TweetTokenizer(preserve_case=False, reduce_len=True, strip_handles=True).tokenize("@support this is sooooo BAD!!!! :( #fail can't")
['this', 'is', 'sooo', 'bad', '!', '!', '!', ':(', '#fail', "can't"]         # (tested)
```

## RegexpTokenizer and friends
```python
from nltk.tokenize import RegexpTokenizer, regexp_tokenize, wordpunct_tokenize, WhitespaceTokenizer, BlanklineTokenizer
RegexpTokenizer(pattern, gaps=False, discard_empty=True, flags=re.UNICODE|re.MULTILINE|re.DOTALL)
regexp_tokenize(text, pattern, gaps=False, discard_empty=True, flags=...)   # NOTE: text first, pattern second
```
- `gaps=False`: the pattern matches tokens.
- `gaps=True`: the pattern matches separators.
```python
>>> RegexpTokenizer(r'\w+|\$[\d\.]+|\S+').tokenize("Good muffins cost $3.88\nin New York.")
['Good', 'muffins', 'cost', '$3.88', 'in', 'New', 'York', '.']                 # docs
>>> RegexpTokenizer(r"[A-Za-z]+(?:'[a-z]+)?").tokenize("Hi team, I can't log in!!! This is URGENT. Mr. Smith said it'd be fixed by 5 p.m. yesterday.")
['Hi','team','I',"can't",'log','in','This','is','URGENT','Mr','Smith','said',"it'd",'be','fixed','by','p','m','yesterday']  # (tested; digits dropped, p.m. split)
```
`wordpunct_tokenize` uses `\w+|[^\w\s]+`, so `$3.88` becomes `'$','3','.','88'`. `BlanklineTokenizer` splits on blank lines, which is useful for email paragraphs.

## Which tokenizer for triage
- For VADER, pass the raw sentence string. VADER does its own splitting, so don't pre-tokenize.
- For term and phrase counts, use a lowercase `RegexpTokenizer`. It is fast, needs no data download, and behaves the same in Pyodide.
- For sentence-level scores, use `sent_tokenize` (needs `punkt_tab`).
- For chatty tickets with emoticons, use `TweetTokenizer`.

## Gotchas
- **Use `punkt_tab`, not `punkt`.** NLTK 3.9+ replaced the pickled `punkt` with `punkt_tab` (CVE-2024-39705). Downloading only `punkt` gives `LookupError ... punkt_tab`. See data-downloads.md.
- The Treebank tokenizer and `word_tokenize` split `can't` into `ca` + `n't`. If you count terms this way, `ca` and `n't` show up as junk. Filter them out or use a regex tokenizer.
- `RegexpTokenizer` patterns must not contain capturing groups; use `(?:...)`. With a named or capturing group, the tokenizer returns the group contents (howto shows `['p','b','b','p']`).
- `regexp_tokenize(text, pattern)` takes its arguments in the reverse order from Python's `re` functions.
- Since 3.10.4, every regex NLTK compiles goes through `nltk.redos` on the `regex` engine. A match that runs longer than 5 seconds raises `TimeoutError`, and huge or deeply nested patterns are refused (ChangeLog).
- Pyodide currently ships nltk **3.9.4**, so the 3.10 ReDoS guard does not apply in the browser. Keep patterns simple.
- Sentence splitting depends on case. `sent_tokenize("a. b.")` returns `['a. b.']` (tested), because a lowercase start is not treated as a new sentence. Ticket text that is all lowercase may come back as one sentence.
