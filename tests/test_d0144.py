# -*- coding: utf-8 -*-
"""
D-0144: the new Andarz mark (open book of counsel with a calligraphic alef spine)
replaces the D-0143 peak-and-dot, and the README banner wordmarks are positioned
on a group the fade animation does not touch. Offline. (V) verified invariant,
(A) adversarial -- must refuse, (B) behaviour.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from _harness import check_true, section, summary                      # noqa: E402
import build_brand as BB                                                 # noqa: E402


def read(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8").read()


BRAND = os.path.join(ROOT, "assets", "brand")
MARKS = ("mark.svg", "mark-light.svg", "mark-mono.svg", "favicon.svg")
WITH_MARK = MARKS + ("logo.svg", "logo-dark.svg", "logo-mono.svg", "banner.svg")

section("1. the D-0143 peak-and-dot mark is gone everywhere")
OLD_PEAK = "M15 47 L32 15 L49 47"
for n in sorted(os.listdir(BRAND)):
    check_true("%s: no trace of the old chevron path" % n, OLD_PEAK not in read("assets/brand/" + n), "(V)")
check_true("the generator no longer draws the chevron", OLD_PEAK not in read("tools/build_brand.py"), "(V)")

section("2. the new mark: two pages, a calligraphic alef, a diamond nuqta")
for n in WITH_MARK:
    s = read("assets/brand/" + n)
    check_true("%s: carries both pages" % n, BB._MARK_LEFT in s and BB._MARK_RIGHT in s, "(V)")
    check_true("%s: carries the alef spine (regular or bold)" % n,
               BB._MARK_ALEF in s or BB._MARK_ALEF_BOLD in s, "(V)")
    check_true("%s: the dot is a diamond (four-point path), never a circle in the mark" % n,
               re.search(r"M33\.6 [0-9.]+ L[0-9.]+ 7\.2 L33\.6 [0-9.]+ L[0-9.]+ 7\.2 Z", s) is not None, "(V)")
check_true("favicon uses the heavier spine for 16 px", BB._MARK_ALEF_BOLD in read("assets/brand/favicon.svg")
           and BB._MARK_ALEF not in read("assets/brand/favicon.svg"), "(V)")
check_true("mark.svg uses the regular spine", BB._MARK_ALEF in read("assets/brand/mark.svg"), "(V)")
check_true("the mark is filled shapes only (no stroke attribute in any mark file)",
           all("stroke" not in read("assets/brand/" + n) for n in MARKS), "(V)")
check_true("the bare mono mark has no tile and one colour",
           "<rect" not in read("assets/brand/mark-mono.svg")
           and {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", read("assets/brand/mark-mono.svg"))} == {BB.GREEN},
           "(V)")
# Pages and spine never overlap: the left page ends before the spine starts and the
# right page starts after it ends, so the mono mark stays three separate shapes.
_nums = lambda d: [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", d)]
_lx = max(_nums(BB._MARK_LEFT)[0::2])
_rx = min(_nums(BB._MARK_RIGHT)[0::2])
for nm, a in (("regular", BB._MARK_ALEF), ("bold", BB._MARK_ALEF_BOLD)):
    ax = _nums(a)[0::2]
    check_true("%s spine sits in the gutter with a gap on both sides" % nm,
               _lx < min(ax) and max(ax) < _rx, "(V) left %g, spine %g..%g, right %g" % (_lx, min(ax), max(ax), _rx))
check_true("every mark coordinate stays inside the 64-unit grid",
           all(0 <= v <= 64 for d in (BB._MARK_LEFT, BB._MARK_RIGHT, BB._MARK_ALEF, BB._MARK_ALEF_BOLD)
               for v in _nums(d)), "(V)")

section("3. banner: position and animation on different elements")
b = read("assets/brand/banner.svg")
check_true("no element both animates (class fade) and carries a transform attribute",
           re.search(r'<g class="fade[^"]*" transform=', b) is None
           and re.search(r'<g transform="[^"]*" class="fade', b) is None, "(A)")
check_true("both wordmarks are wrapped: outer group positions, inner group fades",
           b.count('<g transform="translate(252 122) scale(1.55)"><g class="fade d1">') == 1
           and re.search(r'<g transform="translate\([0-9.]+ 126\) scale\(1\.2\)"><g class="fade d2">', b) is not None,
           "(V)")

section("4. single source")
check_true("brand files equal tools/build_brand.py output", BB.main(["--check"]) == 0, "(V)")

summary()
