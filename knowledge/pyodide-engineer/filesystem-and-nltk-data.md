# Pyodide file system and shipping NLTK data (vader, stopwords, punkt_tab)

Source (fetched 2026-12-04):
- https://pyodide.org/en/stable/usage/file-system.html
- https://pyodide.org/en/stable/usage/api/js-api.html (`pyodide.FS`, `pyodide.unpackArchive`)
- https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/sentiment/vader_lexicon.zip,
  .../corpora/stopwords.zip, .../tokenizers/punkt_tab.zip (downloaded and inspected)

Items marked **(verified)** were run on 2026-12-04 with CPython 3.13 + nltk 3.9.4 and with Pyodide
314.0.8 (Node 22 and headless Chrome).

## pyodide.FS

- "Pyodide includes a file system provided by Emscripten. In JavaScript, the Pyodide file system can be
  accessed through `pyodide.FS` which re-exports the Emscripten File System API."
- Default is MEMFS: "a virtual in-memory file system. The data stored in MEMFS will be lost when the page
  is reloaded." (IDBFS can persist; not needed - our data is small and HTTP-cached.)

```js
pyodide.FS.mkdirTree("/nltk_data/sentiment");
pyodide.FS.writeFile("/hello.txt", "hello world!", { encoding: "utf8" });
pyodide.FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip", uint8Array);   // binary
pyodide.FS.readFile("/hello.txt", { encoding: "utf8" });
```

## pyodide.unpackArchive(buffer, format, options)

- "Unpack an archive into a target directory." `buffer`: "ArrayBuffer or TypedArray".
- `format`: "one of the formats recognized by `shutil.unpack_archive`. By default the options are
  'bztar', 'gztar', 'tar', 'zip', and 'wheel'."
- `options.extractDir`: "The directory to unpack the archive into. Defaults to the working directory."
  (The working directory is `/home/pyodide`.)

```js
const res = await fetch(new URL("./nltk_data/stopwords.zip", import.meta.url));
if (!res.ok) throw new Error(`stopwords.zip: HTTP ${res.status}`);
pyodide.unpackArchive(await res.arrayBuffer(), "zip", { extractDir: "/nltk_data/corpora" });
```

## What is inside the NLTK zips (inspected)

| Zip | Bytes | Top folder in zip | Must end up at |
|---|---|---|---|
| `vader_lexicon.zip` | 90,486 | `vader_lexicon/vader_lexicon.txt` | `/nltk_data/sentiment/vader_lexicon.zip` (keep zipped!) |
| `stopwords.zip` | 37,733 | `stopwords/english` ... (35 files) | `/nltk_data/corpora/` (unpack or keep zip) |
| `punkt_tab.zip` (all languages) | 4,319,076 | `punkt_tab/<lang>/...` | `/nltk_data/tokenizers/` |
| `punkt_tab.zip` re-zipped with only `punkt_tab/english/` + README | 103,204 | same | `/nltk_data/tokenizers/` |

The zip's own top folder is the package name, so `extractDir` is the **category** dir
(`sentiment`, `corpora`, `tokenizers`), never `/nltk_data` itself.

## Point NLTK at it

```python
import nltk
nltk.data.path[:] = ["/nltk_data"]   # replace defaults: nothing else exists in the browser
```

## KEY FINDING: VADER must stay a .zip **(verified)**

`SentimentIntensityAnalyzer()` loads its default resource
`sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt`. With the zip *unpacked* into
`/nltk_data/sentiment/vader_lexicon/`, NLTK raises `LookupError: Resource 'vader_lexicon' not found`
(tested in CPython: `nltk.data.find` does not fall back from `x.zip/...` to an unpacked folder).
Two working options:
1. Write the zip as-is: `FS.writeFile("/nltk_data/sentiment/vader_lexicon.zip", bytes)` (**used in the recipe**).
2. Unpack, then pass `SentimentIntensityAnalyzer(lexicon_file="sentiment/vader_lexicon/vader_lexicon.txt")`.

Stopwords and punkt_tab work either way: unpacked (verified in Pyodide + CPython) or as zips next to
where the folder would be (verified in CPython; NLTK tries `<component>.zip` for un-zipped paths).

## Results seen

- `stopwords.words("english")` -> 198 words (current nltk_data) **(verified)**.
- `word_tokenize("Hi there. Don't wait!")` -> `['Hi', 'there', '.', 'Do', "n't", 'wait', '!']`
  using only the English `punkt_tab` subset **(verified)**.

## Gotchas

- MEMFS is per worker and per page load: unpack once at worker start, not per request.
- `fetch()` does not throw on 404; check `res.ok` before unpacking, otherwise `unpackArchive` gets an HTML
  error page and fails with a confusing zip error.
- Use `nltk.data.path[:] = [...]` (or insert at 0). Never call `nltk.download()` in the browser - it would
  try to reach GitHub at runtime.
- Trim `punkt_tab.zip` to English: 4.3 MB -> 103 KB. Total NLTK data then = 231,423 bytes.
- Keep `nltk_data/` zips with normal file permissions in the repo; they are served as static files.
- `docs/04-netlify-architecture.md` lists unpacking VADER as an option - that only works with an explicit
  `lexicon_file` (see KEY FINDING).
