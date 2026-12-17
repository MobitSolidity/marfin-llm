#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
doctor.py -- find out why a download, install or data call fails (D-0148).

    python scripts\\doctor.py                          # offline checks only, no network
    python scripts\\doctor.py --model C:\\models\\Qwen3.5-4B-Q4_K_M.gguf   # + verify the model file
    python scripts\\doctor.py --probe model            # Hugging Face + its CDN (2 hosts)
    python scripts\\doctor.py --probe install          # PyPI + wheel host + llama-cpp wheels (3 hosts)
    python scripts\\doctor.py --probe coingecko fred   # named targets, at most 3 per run
    python scripts\\doctor.py --all --yes              # every target: a deliberate broad check

Without --probe nothing touches the network. Probes send no API key, keep
certificate checks on and print a UTC timestamp, because a result is true for
one network at one moment. Output is Persian by default; --lang en for English.
"""
import argparse
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "src"))
sys.path.insert(0, _HERE)

from net import diagnose as D                                            # noqa: E402

T = {
    "fa": {"local": "بررسی محلی (بدون شبکه)", "proxy": "پروکسی", "none": "تنظیم نشده",
           "tls": "بررسی گواهی TLS پایتون", "on": "روشن", "off": "خاموش (خطرناک)",
           "insecure": "این متغیرها روی گواهی‌ها اثر می‌گذارند؛ مطمئن شوید عمدی‌اند",
           "pkg": "بسته‌ها", "model": "فایل مدل", "missing": "پیدا نشد", "unknown_file": "هش ناشناخته: این فایل منتشرشدهٔ رسمی نیست یا ناقص است",
           "probes": "آزمون شبکه", "note": "نتیجه فقط برای همین شبکه و همین لحظه معتبر است.",
           "time": "زمان"},
    "en": {"local": "Local checks (no network)", "proxy": "Proxy", "none": "not set",
           "tls": "Python TLS certificate checks", "on": "on", "off": "OFF (dangerous)",
           "insecure": "these variables change certificate handling; make sure they are intended",
           "pkg": "Packages", "model": "Model file", "missing": "not found", "unknown_file": "unknown hash: not an official release file, or incomplete",
           "probes": "Network probes", "note": "A result holds for this network at this moment only.",
           "time": "Time"},
}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Andarz network and install doctor (read-only).")
    ap.add_argument("--probe", nargs="*", default=None, metavar="TARGET",
                    help="profiles: %s; targets: %s" % (", ".join(sorted(D.PROFILES)), ", ".join(sorted(D.TARGETS))))
    ap.add_argument("--all", action="store_true", help="probe every target (needs --yes)")
    ap.add_argument("--yes", action="store_true", help="confirm a broad check")
    ap.add_argument("--model", help="path to a GGUF file to verify against the pinned sha256")
    ap.add_argument("--lang", choices=("fa", "en"), default="fa")
    a = ap.parse_args(argv)
    t = T[a.lang]

    hasher = known = None
    if a.model:
        import phase4_lib as P                                           # noqa: E402
        hasher, known = P.sha256_file, P.KNOWN_MODEL_FILES
    rep = D.local_report(model_path=a.model, hasher=hasher, known=known)
    print("== %s" % t["local"])
    print("%s: %s (UTC %s)" % (t["time"], rep["local_time"], rep["at_utc"]))
    print("%s: %s" % (t["proxy"], ", ".join("%s=%s" % kv for kv in rep["proxies"].items()) or t["none"]))
    print("%s: %s" % (t["tls"], t["on"] if rep["tls_verify_default"] else t["off"]))
    if rep["insecure_env"]:
        print("  %s: %s" % (t["insecure"], ", ".join(rep["insecure_env"])))
    print("%s: %s" % (t["pkg"], ", ".join("%s=%s" % (k, "ok" if v else t["missing"]) for k, v in rep["packages"].items())))
    if "model" in rep:
        m = rep["model"]
        if not m["exists"]:
            print("%s: %s %s" % (t["model"], m["path"], t["missing"]))
        else:
            print("%s: %s  %d bytes  sha256=%s  %s" % (t["model"], m["path"], m["size_bytes"], m.get("sha256"),
                                                       m.get("known") or t["unknown_file"]))

    if a.all:
        if not a.yes:
            print("--all probes %d hosts; add --yes to confirm." % len(D.TARGETS), file=sys.stderr)
            return 2
        names = sorted(D.TARGETS)
    elif a.probe:
        names = a.probe
    else:
        return 1 if ("model" in rep and not rep["model"].get("known")) else 0
    try:
        targets = D.select_targets(names, allow_broad=a.all)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print("\n== %s" % t["probes"])
    worst = 0
    for name in targets:
        r = D.probe(name)
        print(D.format_probe(r, a.lang))
        worst = max(worst, 0 if r["class"] in ("ok", "http_404") else 1)
    print(t["note"])
    return worst


if __name__ == "__main__":
    sys.exit(main())
