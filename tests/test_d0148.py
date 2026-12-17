# -*- coding: utf-8 -*-
"""
D-0148: network hardening (from iran-dev-skill) and anti-slop hygiene (from
anti-slop). Offline: every network call goes through a fake opener.
(V) verified invariant, (A) adversarial -- must refuse, (B) behaviour.
"""
import glob
import hashlib
import io
import os
import re
import socket
import ssl
import sys
import tempfile
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from _harness import check_raises, check_true, section, summary  # noqa: E402
from net import diagnose as D                                            # noqa: E402
from net import download as DL                                           # noqa: E402


def eq(name, got, want, method=""):
    """check_true for non-numeric results; the mismatch is printed in the name."""
    check_true(name if got == want else "%s (got %r, want %r)" % (name, got, want), got == want, method)


def read(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8").read()


section("1. failure classes: each maps to its own next step")
eq("403 is its own class", D.classify_http(403), "http_403", method="(V)")
eq("429 is its own class", D.classify_http(429), "http_429", method="(V)")
eq("503 is a server error", D.classify_http(503), "http_5xx", method="(V)")
eq("405 means the host answered", D.classify_http(405), "ok", method="(V)")
eq("DNS failure", D.classify_exception(urllib.error.URLError(socket.gaierror(-2, "x"))), "dns", method="(V)")
eq("timeout", D.classify_exception(socket.timeout("t")), "tcp_timeout", method="(V)")
eq("reset", D.classify_exception(ConnectionResetError()), "conn_reset", method="(V)")
eq("certificate error", D.classify_exception(urllib.error.URLError(ssl.SSLCertVerificationError("bad"))),
      "tls", method="(V)")
check_true("every class has Persian and English advice",
           all(set(v) >= {"fa", "en"} for v in D.CLASSES.values()), "(V)")
check_true("TLS advice never says to disable verification",
           not re.search(r"verify\s*=\s*False|trusted-host|CERT_NONE", D.CLASSES["tls"]["en"]), "(V)")

section("2. probe budget and scope")
eq("a profile expands to its hosts", D.select_targets(["model"]), ["huggingface", "hf-cdn"], method="(V)")
check_raises("four targets without --all are refused", lambda: D.select_targets(["pypi", "github", "fred", "ecb"]),
             ValueError)
check_raises("unknown target is refused", lambda: D.select_targets(["example"]), ValueError)
eq("--all with confirmation is allowed", len(D.select_targets(sorted(D.TARGETS), allow_broad=True)),
      len(D.TARGETS), method="(V)")
check_true("every target is https", all(t["url"].startswith("https://") for t in D.TARGETS.values()), "(V)")


class _Resp(object):
    def __init__(self, status=200, body=b"", headers=None):
        self.status, self._b, self.headers = status, io.BytesIO(body), headers or {}

    def read(self, n=-1):
        return self._b.read(n)

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _http_error(code, headers=None):
    import email.message
    m = email.message.Message()
    for k, v in (headers or {}).items():
        m[k] = v
    return urllib.error.HTTPError("https://x/", code, "e", m, io.BytesIO(b""))


seen = {}


def _op_429(req, timeout=None, context=None):
    seen["ctx"] = context
    raise _http_error(429, {"Retry-After": "30"})


r = D.probe("coingecko", resolve=lambda *a, **k: None, opener=_op_429)
eq("probe reports 429", r["class"], "http_429", method="(B)")
eq("probe keeps Retry-After", r.get("retry_after"), "30", method="(B)")
check_true("probe carries a UTC timestamp", r.get("at_utc", "").endswith("Z"), "(V)")
check_true("probe verifies certificates", seen["ctx"] is None or seen["ctx"].verify_mode == ssl.CERT_REQUIRED, "(V)")

section("3. local report: secrets are redacted")
eq("proxy password is masked", D.redact_proxy("http://bob:s3cret@10.0.0.1:8080"), "http://[REDACTED]@10.0.0.1:8080",
      method="(A)")
rep = D.local_report(environ={"HTTPS_PROXY": "http://u:p@h:1", "PYTHONHTTPSVERIFY": "0"})
check_true("report never contains the proxy password", ":p@" not in repr(rep), "(A)")
check_true("PYTHONHTTPSVERIFY=0 is flagged", "PYTHONHTTPSVERIFY" in rep["insecure_env"], "(A)")

section("4. resumable download, verified by sha256")
DATA = os.urandom(5000)
SHA = hashlib.sha256(DATA).hexdigest()
tmp = tempfile.mkdtemp()


def _range_server(fail_first=True):
    state = {"n": 0}

    def op(req, timeout=None, context=None):
        state["n"] += 1
        rng = req.headers.get("Range")
        start = int(rng.split("=")[1].rstrip("-")) if rng else 0
        if fail_first and state["n"] == 1:
            return _Resp(200, DATA[:2000])                  # connection drops after 2000 bytes
        return _Resp(206 if start else 200, DATA[start:])
    return op, state


op, st = _range_server()
dest = os.path.join(tmp, "m.gguf")
res = DL.fetch("https://h/m.gguf", dest, SHA, len(DATA), opener=op, sleep=lambda s: None)
eq("an interrupted download resumes and verifies", res["status"], "downloaded", method="(B)")
check_true("the second request asked for the missing bytes only", st["n"] == 2, "(B)")
check_true("installed file is byte-identical", open(dest, "rb").read() == DATA, "(V)")
eq("a verified file is not downloaded again",
      DL.fetch("https://h/m.gguf", dest, SHA, len(DATA), opener=op)["status"], "already-verified", method="(B)")

bad = os.path.join(tmp, "bad.gguf")
check_raises("a mirror serving other bytes is rejected",
             lambda: DL.fetch("https://h/m", bad, SHA, len(DATA),
                              opener=lambda r, timeout=None, context=None: _Resp(200, os.urandom(5000)),
                              sleep=lambda s: None), DL.DownloadError)
check_true("the rejected file is kept aside, not installed",
           os.path.exists(bad + ".rejected") and not os.path.exists(bad), "(A)")
check_raises("plain http is refused", lambda: DL.fetch("http://h/m", bad, SHA, 1), DL.DownloadError)
check_raises("plain http mirror is refused", lambda: DL.model_url("r", "f", "rev", "http://mirror"), DL.DownloadError)

calls = {"n": 0}


def _op_403(req, timeout=None, context=None):
    calls["n"] += 1
    raise _http_error(403)


check_raises("403 stops at once", lambda: DL.fetch("https://h/x", os.path.join(tmp, "x"), SHA, 10,
                                                   opener=_op_403, sleep=lambda s: None), DL.DownloadError)
eq("403 is never retried", calls["n"], 1, method="(A)")
waits = []


def _op_429b(req, timeout=None, context=None):
    raise _http_error(429, {"Retry-After": "7"})


check_raises("429 gives up after bounded retries",
             lambda: DL.fetch("https://h/y", os.path.join(tmp, "y"), SHA, 10, opener=_op_429b, sleep=waits.append),
             DL.DownloadError)
eq("retries are bounded", len(waits), DL.RETRIES, method="(V)")
check_true("Retry-After is honoured", all(w == 7.0 for w in waits), "(V)")

section("5. TLS is never disabled anywhere in the shipped code")
code = [p for d in ("src", "scripts", "tools") for p in glob.glob(os.path.join(ROOT, d, "**", "*.py"), recursive=True)]
bad_tls = [p for p in code if re.search(r"CERT_NONE|_create_unverified_context|verify\s*=\s*False|check_hostname\s*=\s*False",
                                        io.open(p, encoding="utf-8").read())]
eq("no file disables certificate checks", [os.path.relpath(p, ROOT) for p in bad_tls], [], method="(A)")
check_true("doctor is offline unless --probe is given",
           "if a.all:" in read("scripts/doctor.py") and "elif a.probe:" in read("scripts/doctor.py"), "(V)")

section("6. anti-slop: copy and comments")
EM = u"\u2014"
check_true("README has no em dash", EM not in read("README.md"), "(V)")
check_true("new guide has no em dash", EM not in read("docs/guides/network-offline-fa.md"), "(V)")
check_true("AGENTS.md and DESIGN.md exist and have no em dash",
           EM not in read("AGENTS.md") and EM not in read("DESIGN.md"), "(V)")
check_true("brand titles use 'Andarz | اندرز'", all(u"Andarz | اندرز" in read("assets/brand/%s" % f)
                                                    for f in ("logo.svg", "banner.svg")), "(V)")
check_true("brand files have no em dash",
           all(EM not in read(os.path.relpath(p, ROOT)) for p in glob.glob(os.path.join(ROOT, "assets/brand/*.svg"))),
           "(V)")
ui = read("scripts/ui.py")
check_true("UI prose has no em dash beside text (lone dash = empty cell only)",
           not re.search(EM + r" %s|%s " + EM, ui), "(V)")
sep = re.compile(r"^\s*#\s*[-=#]{8,}\s*$", re.M)
eq("no decorative separator comments in src/scripts/tools",
      [os.path.relpath(p, ROOT) for p in code if sep.search(io.open(p, encoding="utf-8").read())], [], method="(V)")
banner = read("assets/brand/banner.svg")
check_true("banner has no dot grid or ruled lines", "bg-dot" not in banner and 'stroke-opacity=".04"' not in banner,
           "(V)")
check_true("README and setup guide link the network guide",
           "network-offline-fa.md" in read("README.md")
           and "network-offline-fa.md" in read("docs/guides/phase-4-windows-setup-fa.md"), "(V)")
check_true("src/net is stdlib only", not re.search(r"^\s*(import|from)\s+(requests|httpx|urllib3)\b",
                                                     read("src/net/diagnose.py") + read("src/net/download.py"), re.M),
           "(V)")

section("7. rollback finds the commit that last wrote a re-released manifest")
from maintenance import release as REL                                   # noqa: E402
_m = {m["version"]: m for m in REL.list_releases()}.get("0.15.1")
_c = REL.release_commit("0.15.1")
if _m and _c:
    _logos = {k: v for k, v in _m["files"].items() if k.startswith("assets/brand/")}
    eq("0.15.1 (written by D-0144, rewritten by D-0145) resolves to a commit holding its logos",
       REL.commit_has_files(_c, _logos), [], method="(V)")
else:
    check_true("0.15.1 manifest and its commit are present (needs git history)", False, "(V)")

summary()
