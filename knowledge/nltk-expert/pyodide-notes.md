# Running NLTK in the browser with Pyodide

Source (fetched 2026-12-04):
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- https://pyodide.org/en/stable/usage/loading-packages.html
- https://pyodide.org/en/stable/usage/accessing-files.html
- `pyodide.d.ts` and `pyodide-lock.json` from the npm package `pyodide@314.0.8` (installed locally to read the `unpackArchive` signature and the lock entries)

**Not tested in a browser.** The Pyodide CDN (cdn.jsdelivr.net) is blocked from this sandbox, so the browser snippets below are written from the docs. The Python logic was tested on CPython with NLTK 3.9.4, the version Pyodide bundles, and gave output identical to 3.10.4. See recipes-for-triage.md.

## Is nltk in Pyodide?
Yes. The current Pyodide stable docs (**314.0.8**) list `nltk | 3.9.4` under "Packages built in Pyodide".

The `pyodide-lock.json` entry: `nltk-3.9.4-py3-none-any.whl`, `depends: ['regex']`. `regex` is shipped as a wasm wheel, `regex-2026.3.32-cp314-cp314-pyemscripten_2026_0_wasm32.whl`. The runtime is Python 3.14.2 on emscripten 5.0.3 (lock `info`).

Packages in that list "can be loaded with `pyodide.loadPackage()` or `micropip.install()`". `loadPackage` pulls in dependencies for official packages.

## Loading
```html
<script src="https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js"></script>
<script type="module">
  const pyodide = await loadPyodide();
  await pyodide.loadPackage("nltk");            // also loads regex
  // or: await pyodide.loadPackage("micropip"); await pyodide.pyimport("micropip").install("nltk");
</script>
```
The Pyodide docs recommend micropip in general. They suggest `loadPackage` when "optimizing for size" and you don't need PyPI resolution. For a built-in package like nltk, `loadPackage("nltk")` is the simplest choice. `micropip.install("nltk")` would resolve to the bundled Pyodide build, not PyPI's 3.10.4.

## Putting NLTK data into the virtual filesystem
Pyodide's file system is in memory. NLTK cannot download data at runtime: the downloader needs network access and `pathsec`/`urllib`. Fetch a zip you host yourself and unpack it:
```js
// Build step: zip the *unzipped* folders so the archive root is nltk_data/...
//   nltk_data/tokenizers/punkt_tab/english/*, nltk_data/corpora/stopwords/english,
//   nltk_data/sentiment/vader_lexicon.zip   (VADER reads from this zip)
const buf = await (await fetch("/nlp/nltk_data.zip")).arrayBuffer();
pyodide.unpackArchive(buf, "zip", { extractDir: "/" });   // creates /nltk_data/...
await pyodide.runPythonAsync(`
import nltk
nltk.data.path.insert(0, "/nltk_data")
from nltk.sentiment.vader import SentimentIntensityAnalyzer
SIA = SentimentIntensityAnalyzer()
`);
```
- `unpackArchive(buffer, format, options?)`: `format` is any format `shutil.unpack_archive` accepts (`'zip'`, `'tar'`, `'gztar'`, `'bztar'`, `'wheel'`). `options.extractDir` "Defaults to the working directory" (pyodide.d.ts).
- Python-side alternative, from accessing-files.html: `from pyodide.http import pyfetch; r = await pyfetch(url); await r.unpack_archive()`.
- You can also write single files with `pyodide.FS.writeFile(path, data)`, but one archive means fewer requests.
- Set `nltk.data.path` **in Python** after import. There is no process environment, so `NLTK_DATA` is not a practical option.

## Suggested data bundle for the app (English only)
| item | on-disk size (tested) |
|---|---|
| `tokenizers/punkt_tab/english/` (4 text files) | ~248 KB |
| `corpora/stopwords/english` (plus README) | small; the whole folder is ~172 KB |
| `sentiment/vader_lexicon.zip` (**keep the zip**, see Gotchas) | 90 KB |

Tested on CPython with 3.9.4 and 3.10.4: an archive containing exactly `nltk_data/tokenizers/punkt_tab/english/*`, `nltk_data/corpora/stopwords/english` and `nltk_data/sentiment/vader_lexicon.zip` is **193 KB zipped** and gives output identical to the full data dir.

If you can live without `sent_tokenize`, skip `punkt_tab` in the browser and split sentences with a regex. `RegexpTokenizer` and `TweetTokenizer` need no data at all.

## Gotchas
- **Version skew.** The build uses 3.10.4 from PyPI and the browser uses 3.9.4. Logic in recipes-for-triage.md gave identical output on both (tested on CPython). Avoid 3.10-only features in shared code, such as `stopwords.words('english-extended')` and the `nltk.pathsec` and `nltk.redos` modules. Pin `nltk==3.9.4` at build time if you need bit-for-bit parity.
- The Pyodide runtime is Python **3.14**. Shared code must run on 3.14, so test the build script on 3.13 and 3.14.
- `import nltk` and the VADER constructor take noticeable time in wasm. Create `SentimentIntensityAnalyzer()` once and run Pyodide in a Web Worker so the UI stays responsive.
- Loading the NLTK wheel plus regex plus Pyodide core is several MB. Consider precomputing scores at build time and using Pyodide only for user-pasted text.
- **Ship `vader_lexicon.zip`, not just the unzipped folder.** `SentimentIntensityAnalyzer()` defaults to `sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt`. With only `sentiment/vader_lexicon/vader_lexicon.txt` present it raised `LookupError: Resource 'vader_lexicon' not found` on both 3.9.4 and 3.10.4 (tested). Either keep the zip, or pass `SentimentIntensityAnalyzer(lexicon_file='sentiment/vader_lexicon/vader_lexicon.txt')`, which was also tested and works.
- Don't call `nltk.download()` in the browser. It would try to reach raw.githubusercontent.com and has no writable persistent store.
- Serve the data zip from the same origin (Netlify `publish` dir) to avoid CORS. The Pyodide docs warn that remote files need CORS headers.
- To pin the Pyodide version, use the versioned CDN path (`/pyodide/v314.0.8/full/`), not `latest`.
