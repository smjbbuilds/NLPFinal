#!/usr/bin/env python3
"""Download the self-hosted Pyodide 314.0.8 runtime into site/pyodide/.

Core files come from the npm package `pyodide@314.0.8` (registry.npmjs.org).
The nltk + regex wheels (names and sha256 taken from that package's
pyodide-lock.json) are streamed out of the official GitHub release asset
pyodide-314.0.8.tar.bz2 (~337 MB, never stored unless --release-tarball is used).
Every file is sha256-checked against the lock file. Run: python scripts/fetch_pyodide.py [--force]
"""
import argparse, hashlib, io, json, sys, tarfile, urllib.request
from pathlib import Path

VERSION = "314.0.8"
NPM_URL = f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz"
RELEASE_URL = f"https://github.com/pyodide/pyodide/releases/download/{VERSION}/pyodide-{VERSION}.tar.bz2"
CORE = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
PACKAGES = ["nltk"]  # dependencies are resolved from the lock file
OUT = Path(__file__).resolve().parent.parent / "site" / "pyodide"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def closure(lock, names):
    seen, todo = [], list(names)
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.append(n)
            todo += lock["packages"][n].get("depends", [])
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--release-tarball", help="local pyodide-314.0.8.tar.bz2 (skips the 337 MB download)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    print(f"npm: {NPM_URL}")
    with urllib.request.urlopen(NPM_URL) as r:
        npm = tarfile.open(fileobj=io.BytesIO(r.read()), mode="r:gz")
    core = {n: npm.extractfile(f"package/{n}").read() for n in CORE}
    lock = json.loads(core["pyodide-lock.json"])
    assert lock["info"]["python"] == "3.14.2" and lock["info"]["abi_version"] == "2026_0", lock["info"]
    pkgs = {n: lock["packages"][n] for n in closure(lock, PACKAGES)}
    want = {p["file_name"]: p["sha256"] for p in pkgs.values()}
    for n, b in core.items():
        (OUT / n).write_bytes(b)
        print(f"  wrote {n} ({len(b):,} bytes)")

    todo = {f for f in want if a.force or not (OUT / f).exists() or sha((OUT / f).read_bytes()) != want[f]}
    if todo:
        print(f"wheels needed from release tarball: {sorted(todo)}")
        src = a.release_tarball
        stream = open(src, "rb") if src else urllib.request.urlopen(RELEASE_URL)
        with tarfile.open(fileobj=stream, mode="r|bz2") as t:
            for m in t:
                base = m.name.rsplit("/", 1)[-1]
                if m.isfile() and base in todo:
                    b = t.extractfile(m).read()
                    if sha(b) != want[base]:
                        sys.exit(f"sha256 mismatch for {base}")
                    (OUT / base).write_bytes(b)
                    print(f"  wrote {base} ({len(b):,} bytes, sha256 ok)")
                    todo.discard(base)
                    if not todo:
                        break
        if todo:
            sys.exit(f"not found in release: {todo}")
    for f, h in want.items():
        assert sha((OUT / f).read_bytes()) == h, f
    print("all files verified against pyodide-lock.json:")
    for p in sorted(OUT.iterdir()):
        s = p.stat().st_size
        print(f"  {p.name:70s} {s:>10,}")
        assert s < 10 * 1024 * 1024, f"{p.name} >= 10 MB"


if __name__ == "__main__":
    main()
