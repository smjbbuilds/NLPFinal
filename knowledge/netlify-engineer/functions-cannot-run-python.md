# Netlify Functions / Edge Functions / Server cannot run Python

Source (fetched 2026-12-04):
- https://docs.netlify.com/build/functions/overview/
- https://docs.netlify.com/build/functions/get-started.md
- https://docs.netlify.com/build/functions/api.md
- https://docs.netlify.com/build/functions/configuration.md
- https://docs.netlify.com/build/functions/lambda-compatibility.md
- https://docs.netlify.com/build/edge-functions/overview/
- https://docs.netlify.com/build/edge-functions/limits.md
- https://docs.netlify.com/build/server/
- https://docs.netlify.com/build/configure-builds/file-based-configuration/ (`[functions]` section)

## Serverless Functions

- "A function is a file in your project that contains server-side code for responding to an event." Handler receives a web `Request` + `Context`, returns a `Response`.
- Language switcher on get-started/configuration pages offers **TypeScript, JavaScript, Go**. Get-started: "Create your first Netlify function in TypeScript or JavaScript". Go: "To write functions in Go, use the Lambda-compatible functions API."
- **Lambda compatibility mode is deprecated**: "As of **July 1, 2027**, deploys containing functions in this mode will no longer be accepted." So Go functions have an end date too.
- `[functions]` options in `netlify.toml` (`node_bundler`, `external_node_modules`, `included_files`) apply "only for functions written in TypeScript or JavaScript".
- **No Python runtime is listed anywhere.**
- Default dir: `netlify/functions` (relative to base).

Default limits (configuration doc):

| Setting | Default | Configurable |
|---|---|---|
| Region | `cmh` (US East, Ohio) | yes |
| Memory | 1024 MB | yes (`memory` or `vcpu` 0.5-2) |
| Synchronous execution | 60 s | no |
| Scheduled execution | 30 s | no |
| Background execution | 15 min | no |
| Buffered request/response payload | 6 MB (binary ~4.5 MB after base64) | no |
| Streamed response | 20 MB | no |
| Background payload | 256 KB | no |

## Edge Functions

- "Using TypeScript and JavaScript ... in a secure runtime based on **Deno**", running at the edge location closest to the user.
- Limits: code 20 MB compressed; 512 MB memory per set of deployed edge functions; **50 ms CPU per request**; 40 s response-header timeout.
- Custom headers (`[[headers]]`) do not apply to edge-function responses.
- An example "Calculate responses with WebAssembly" exists, but loading CPython-in-wasm (Pyodide, tens of MB) is far beyond 20 MB code / 50 ms CPU budgets.

## Netlify Server (Early Access)

- "Run your application's backend as a long-lived **Node.js** server". Entry file `netlify/server/index.ts|.mts|.js|.mjs`. Early Access, max 3 instances (1 on Free/Personal). Not Python either.

## Conclusion for this project

1. There is **no supported way** to run NLTK/spaCy (CPython) on Netlify at request time. Functions = TS/JS (+ deprecated Go), Edge = Deno TS/JS, Server = Node.js.
2. Therefore the architecture is correct and required:
   - **Build time**: Netlify build image runs Python (`requirements.txt` auto-installed) -> writes static JSON + displaCy HTML into `publish`.
   - **Run time**: pure static files from the CDN; live analysis happens **in the browser** via Pyodide + NLTK wheels/zip served from our own publish dir.
3. Do not create a `netlify/functions/` directory; do not add `[functions]` to `netlify.toml`.
4. Anything "dynamic" (re-triaging new tickets) = rebuild & redeploy, or client-side Pyodide.

## Gotchas

- Don't confuse "Python works on Netlify" (build image: yes) with "Python Functions" (no).
- Custom headers are ignored on function/edge/proxy responses - irrelevant here because everything is static, which also means our `[[headers]]` (CSP, wasm caching) do apply.
- If someone suggests an external Python API, that violates the "NO servers" requirement.
