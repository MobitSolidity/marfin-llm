#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_model.py -- download the deployment model so a dropped connection costs nothing (D-0148).

    python scripts\\fetch_model.py --dest C:\\models
    python scripts\\fetch_model.py --dest C:\\models --base-url https://YOUR-MIRROR   # same file, other host
    python scripts\\fetch_model.py --verify C:\\models\\Qwen3.5-4B-Q4_K_M.gguf          # offline check only

Run it again after any interruption: it resumes the .part file. The result is
installed only if its size and sha256 match the pin in scripts/phase4_lib.py,
so a mirror or a relay cannot hand you a different file. Certificate checks
stay on and plain http is refused. To use a proxy, set HTTPS_PROXY in this
console window only; nothing here changes system settings.
"""
import argparse
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _HERE)

import phase4_lib as P                                                   # noqa: E402
from net import download as DL                                           # noqa: E402

#: The deployment model (D-0126/D-0121) and the revision its sha256 was measured at.
DEFAULT_FILE = "Qwen3.5-4B-Q4_K_M.gguf"
REVISIONS = {"Qwen3.5-4B-Q4_K_M.gguf": "e87f176479d0855a907a41277aca2f8ee7a09523"}


def pin_for(filename):
    for sha, row in P.KNOWN_MODEL_FILES.items():
        if row["file"] == filename:
            return sha, row
    raise SystemExit("no pinned sha256 for %r; pinned files: %s"
                     % (filename, ", ".join(r["file"] for r in P.KNOWN_MODEL_FILES.values())))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Resumable, sha256-verified model download.")
    ap.add_argument("--dest", help="folder to save into")
    ap.add_argument("--file", default=DEFAULT_FILE)
    ap.add_argument("--revision", help="repository commit (default: the one the pin was measured at)")
    ap.add_argument("--base-url", default="https://huggingface.co",
                    help="https mirror with the same /<repo>/resolve/<rev>/<file> layout")
    ap.add_argument("--verify", metavar="PATH", help="only check an existing file; no network")
    a = ap.parse_args(argv)

    if a.verify:
        digest = P.sha256_file(a.verify)
        row = P.KNOWN_MODEL_FILES.get(digest)
        print("sha256=%s  %s" % (digest, ("OK: %s (%s)" % (row["file"], row["repo"])) if row else
                                  "NOT a pinned file. Do not use it; download again."))
        return 0 if row else 1
    if not a.dest:
        ap.error("--dest is required (or use --verify PATH)")
    sha, row = pin_for(a.file)
    rev = a.revision or REVISIONS.get(a.file)
    if not rev:
        ap.error("no known revision for %s; pass --revision <commit>" % a.file)
    url = DL.model_url(row["repo"], row["file"], rev, a.base_url)
    os.makedirs(a.dest, exist_ok=True)
    dest = os.path.join(a.dest, row["file"])
    print("%s\n-> %s (%.2f GiB, sha256 %s...)" % (url, dest, row["size_bytes"] / 2 ** 30, sha[:12]))

    last = [-1]

    def progress(done, total):
        pct = int(done * 100 / total)
        if pct != last[0]:
            last[0] = pct
            sys.stdout.write("\r%3d%%  %.2f / %.2f GiB" % (pct, done / 2 ** 30, total / 2 ** 30))
            sys.stdout.flush()

    try:
        rep = DL.fetch(url, dest, sha, row["size_bytes"], progress=progress, hasher=P.sha256_file)
    except DL.DownloadError as exc:
        print("\n%s" % exc, file=sys.stderr)
        print("Next: python scripts\\doctor.py --probe model", file=sys.stderr)
        return 1
    print("\n%s: %s (attempts %d, resumed from byte %d)" % (rep["status"], rep["path"], rep["attempts"],
                                                            rep["resumed_from"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
