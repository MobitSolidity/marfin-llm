# -*- coding: utf-8 -*-
"""
diagnose.py -- tell a DNS failure from a TLS failure from a 403 (D-0148).

Andarz is used on networks where a request to Hugging Face, PyPI or a data
source can fail for very different reasons: the name does not resolve, the TCP
connection times out, the TLS handshake is cut, the provider refuses the region
(403), the quota ran out (429), or the origin is down (5xx). Each needs a
different next step, and the wrong one (disabling TLS checks, retrying a 403,
blaming the network for a 401) wastes the user's time or weakens security.

Rules this module keeps (after iran-dev-skill, adapted to this project):
  * Offline by default: `local_report()` makes no network call.
  * Bounded: one probe per target, at most MAX_TARGETS targets per run unless
    the caller passes allow_broad=True (the CLI asks for --all --yes).
  * TLS verification is never turned off; a certificate error is reported as
    one, with the system clock, because a wrong clock is a common cause.
  * Nothing secret is sent or printed: probes carry no API key, and proxy
    variables are shown with their credentials redacted.
  * A probe is evidence for one network at one moment. Every result carries a
    UTC timestamp and says so.

Standard library only. All I/O goes through injectable functions so the tests
run offline.
"""
import datetime as _dt
import os
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

#: A normal run probes at most this many distinct hosts.
MAX_TARGETS = 3

#: Endpoints Andarz actually depends on. Each URL is public and needs no key;
#: a 200/3xx/4xx answer proves the route and TLS work even if the path is not
#: the one a real call uses.
TARGETS: Dict[str, Dict[str, str]] = {
    "huggingface": {"url": "https://huggingface.co/api/models/unsloth/Qwen3.5-4B-GGUF",
                    "why": "model download (GGUF)"},
    "hf-cdn": {"url": "https://cdn-lfs.huggingface.co/",
               "why": "large model files are served from this CDN"},
    "pypi": {"url": "https://pypi.org/simple/psutil/", "why": "pip install"},
    "pypi-files": {"url": "https://files.pythonhosted.org/", "why": "wheel downloads for pip"},
    "llama-wheels": {"url": "https://abetlen.github.io/llama-cpp-python/whl/cpu/",
                     "why": "prebuilt llama-cpp-python CPU wheels"},
    "github": {"url": "https://github.com/", "why": "source and releases"},
    "coingecko": {"url": "https://api.coingecko.com/api/v3/ping", "why": "crypto prices"},
    "fred": {"url": "https://api.stlouisfed.org/", "why": "US macro series (FRED)"},
    "worldbank": {"url": "https://api.worldbank.org/v2/country/IR?format=json", "why": "World Bank data"},
    "ecb": {"url": "https://data-api.ecb.europa.eu/", "why": "ECB exchange rates"},
    "bis": {"url": "https://stats.bis.org/", "why": "BIS statistics"},
    "sec": {"url": "https://data.sec.gov/", "why": "SEC company facts"},
    "alphavantage": {"url": "https://www.alphavantage.co/", "why": "stocks and forex (Alpha Vantage)"},
}

#: Profiles group the targets one task needs, so a pip failure probes pip only.
PROFILES: Dict[str, List[str]] = {
    "model": ["huggingface", "hf-cdn"],
    "install": ["pypi", "pypi-files", "llama-wheels"],
    "crypto": ["coingecko"],
    "macro": ["fred", "worldbank", "ecb"],
    "stocks": ["alphavantage", "sec"],
}

#: Failure classes, each with the next step that fits it (Persian, English).
CLASSES: Dict[str, Dict[str, str]] = {
    "ok": {"fa": "مسیر و TLS سالم است.", "en": "Route and TLS work."},
    "dns": {"fa": "نام دامنه پیدا نشد. DNS سیستم یا تایپ آدرس را بررسی کنید؛ این به‌تنهایی نشانهٔ فیلتر نیست.",
            "en": "The name did not resolve. Check the system resolver or the address; on its own this is not proof of a block."},
    "tcp_timeout": {"fa": "اتصال TCP در زمان مقرر برقرار نشد (مسیر، پورت یا اختلال شبکه). یک بار از شبکهٔ دیگری امتحان کنید.",
                    "en": "TCP connect timed out (route, port or network trouble). Try once from another network."},
    "conn_reset": {"fa": "اتصال پیش از تکمیل قطع شد. یک بار تکرار کنید و زمان را یادداشت کنید.",
                   "en": "The connection was reset before it completed. Repeat once and note the time."},
    "tls": {"fa": "دست‌دادن TLS یا گواهی شکست خورد. ساعت سیستم را بررسی کنید. هرگز بررسی گواهی را خاموش نکنید.",
            "en": "TLS handshake or certificate failed. Check the system clock. Never turn certificate checks off."},
    "http_401": {"fa": "سرور پاسخ داد ولی احراز هویت لازم است یا کلید نادرست است. این مشکل شبکه نیست.",
                 "en": "The server answered but wants authentication or the key is wrong. Not a network problem."},
    "http_403": {"fa": "سرور دسترسی را رد کرد (سیاست منطقه، حساب یا قاعدهٔ امنیتی). شرایط ارائه‌دهنده را بخوانید؛ تکرار درخواست کمکی نمی‌کند.",
                 "en": "The server refused access (region, account or security rule). Read the provider's terms; retrying will not help."},
    "http_404": {"fa": "مسیر وجود ندارد ولی میزبان در دسترس است.", "en": "The path does not exist, but the host is reachable."},
    "http_429": {"fa": "سقف درخواست پر شده است. صبر کنید (Retry-After) و تعداد درخواست‌ها را کم کنید.",
                 "en": "Rate limit reached. Wait (Retry-After) and send fewer requests."},
    "http_5xx": {"fa": "خطای سمت سرور. صفحهٔ وضعیت ارائه‌دهنده را ببینید؛ معمولاً مشکل شبکهٔ شما نیست.",
                 "en": "Server-side error. Check the provider's status page; usually not your network."},
    "http_other": {"fa": "پاسخ HTTP غیرمنتظره.", "en": "Unexpected HTTP answer."},
    "unknown": {"fa": "علت مشخص نشد. متن خطا را نگه دارید.", "en": "Cause unclear. Keep the error text."},
}

_PROXY_VARS = ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy",
               "NO_PROXY", "no_proxy")
_USERINFO = re.compile(r"(://)[^/@\s]+@")


def redact_proxy(value: str) -> str:
    """Hide user:password in a proxy URL; keep scheme, host and port."""
    return _USERINFO.sub(r"\1[REDACTED]@", value or "")


def classify_http(status: int) -> str:
    if 200 <= status < 400:
        return "ok"
    if status in (401, 403, 404, 429):
        return "http_%d" % status
    if 500 <= status < 600:
        return "http_5xx"
    if status == 405:                 # method not allowed: the host answered, route and TLS work
        return "ok"
    return "http_other"


def classify_exception(exc: BaseException) -> str:
    """Map a urllib/socket/ssl exception to one failure class."""
    if isinstance(exc, urllib.error.HTTPError):
        return classify_http(exc.code)
    inner = getattr(exc, "reason", exc)
    if isinstance(inner, (ssl.SSLError, ssl.CertificateError)):
        return "tls"
    if isinstance(inner, socket.gaierror):
        return "dns"
    if isinstance(inner, (socket.timeout, TimeoutError)):
        return "tcp_timeout"
    if isinstance(inner, (ConnectionResetError, ConnectionAbortedError)):
        return "conn_reset"
    text = str(inner).lower()
    for cls, keys in (("tls", ("ssl", "certificate", "handshake")),
                      ("dns", ("name or service not known", "getaddrinfo", "name resolution", "nodename")),
                      ("tcp_timeout", ("timed out", "timeout")),
                      ("conn_reset", ("reset", "aborted", "remote end closed"))):
        if any(k in text for k in keys):
            return cls
    return "unknown"


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def probe(name: str, url: Optional[str] = None, timeout: float = 8.0,
          resolve: Callable[..., Any] = socket.getaddrinfo,
          opener: Callable[..., Any] = urllib.request.urlopen,
          clock: Callable[[], float] = time.monotonic,
          now: Callable[[], str] = _utc_now) -> Dict[str, Any]:
    """One DNS lookup and one HTTPS GET with certificate checks on. No key is sent."""
    url = url or TARGETS[name]["url"]
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        raise ValueError("only https:// targets are probed (got %r)" % url)
    host = parts.hostname or ""
    out: Dict[str, Any] = {"target": name, "host": host, "url": url, "at_utc": now(),
                           "dns_s": None, "total_s": None, "status": None, "class": "unknown"}
    t0 = clock()
    try:
        resolve(host, 443, type=socket.SOCK_STREAM)
        out["dns_s"] = round(clock() - t0, 3)
    except socket.gaierror as exc:
        out.update({"class": "dns", "error": str(exc)})
        return out
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Andarz-doctor/1 (read-only probe)"})
    t1 = clock()
    try:
        ctx = ssl.create_default_context()           # verification on, always
        with opener(req, timeout=timeout, context=ctx) as resp:
            out["status"] = getattr(resp, "status", None) or resp.getcode()
            resp.read(512)
        out["class"] = classify_http(int(out["status"]))
    except urllib.error.HTTPError as exc:
        out["status"] = exc.code
        out["class"] = classify_http(exc.code)
        ra = exc.headers.get("Retry-After") if getattr(exc, "headers", None) else None
        if ra and exc.code in (429, 503):          # only meaningful for rate limits and outages
            out["retry_after"] = ra
    except Exception as exc:                          # noqa: BLE001 -- classified, never swallowed
        out["class"] = classify_exception(exc)
        out["error"] = str(getattr(exc, "reason", exc))[:200]
    out["total_s"] = round(clock() - t1, 3)
    return out


def select_targets(names: List[str], allow_broad: bool = False) -> List[str]:
    """Expand profiles, drop duplicates, enforce the budget."""
    picked: List[str] = []
    for n in names:
        for t in PROFILES.get(n, [n]):
            if t not in TARGETS:
                raise ValueError("unknown target %r (known: %s)" % (t, ", ".join(sorted(TARGETS))))
            if t not in picked:
                picked.append(t)
    if len(picked) > MAX_TARGETS and not allow_broad:
        raise ValueError("%d targets requested; the limit is %d per run. Pick the failing one, "
                         "or pass --all --yes for a deliberate broad check." % (len(picked), MAX_TARGETS))
    return picked


def local_report(environ: Optional[Dict[str, str]] = None,
                 model_path: Optional[str] = None,
                 hasher: Optional[Callable[[str], str]] = None,
                 known: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Everything that can be checked without the network."""
    env = os.environ if environ is None else environ
    rep: Dict[str, Any] = {"at_utc": _utc_now(),
                           "local_time": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                           "proxies": {k: redact_proxy(env[k]) for k in _PROXY_VARS if env.get(k)},
                           "tls_verify_default": ssl.create_default_context().verify_mode == ssl.CERT_REQUIRED,
                           "insecure_env": sorted(k for k in ("PYTHONHTTPSVERIFY", "CURL_CA_BUNDLE",
                                                              "REQUESTS_CA_BUNDLE", "SSL_CERT_FILE")
                                                  if env.get(k) not in (None, "")),
                           "packages": {}}
    for mod in ("llama_cpp", "psutil"):
        try:
            __import__(mod)
            rep["packages"][mod] = True
        except Exception:                              # noqa: BLE001
            rep["packages"][mod] = False
    if model_path:
        m: Dict[str, Any] = {"path": model_path, "exists": os.path.isfile(model_path)}
        if m["exists"]:
            m["size_bytes"] = os.path.getsize(model_path)
            if hasher is not None:
                digest = hasher(model_path)
                m["sha256"] = digest
                m["known"] = (known or {}).get(digest, {}).get("file")
        rep["model"] = m
    return rep


def format_probe(r: Dict[str, Any], lang: str = "fa") -> str:
    cls = CLASSES.get(r.get("class", "unknown"), CLASSES["unknown"])
    bits = ["%s (%s)" % (r["target"], r["host"]),
            "class=%s" % r.get("class"),
            "http=%s" % (r.get("status") if r.get("status") is not None else "-"),
            "dns=%ss" % (r["dns_s"] if r.get("dns_s") is not None else "-"),
            "total=%ss" % (r["total_s"] if r.get("total_s") is not None else "-"),
            "at=%s" % r.get("at_utc")]
    if r.get("retry_after"):
        bits.append("retry-after=%s" % r["retry_after"])
    return "  ".join(bits) + "\n    " + cls[lang if lang in ("fa", "en") else "en"]
