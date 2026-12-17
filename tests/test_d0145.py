# -*- coding: utf-8 -*-
"""
D-0145: the Andarz mark is three Simorgh feathers rising from one root (in the
Shahnameh the Simorgh gives Zal a feather to burn when he needs counsel -- andarz).
It replaces the D-0143 peak-and-dot and the short-lived D-0144 book. The wordmarks
are font outlines (Sora SemiBold, Vazirmatn Bold; OFL-1.1) baked into
tools/brand_glyphs.py, so no file depends on an installed font. Offline.
(V) verified invariant, (A) adversarial -- must refuse, (B) behaviour.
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
import brand_glyphs as BG                                                # noqa: E402


def read(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8").read()


BRAND = os.path.join(ROOT, "assets", "brand")
MARKS = ("mark.svg", "mark-light.svg", "mark-mono.svg", "favicon.svg")
WITH_MARK = MARKS + ("logo.svg", "logo-dark.svg", "logo-mono.svg", "banner.svg")
PALETTE = {BB.GREEN, BB.AMBER, BB.SAND, BB.CREAM}

section("1. the earlier marks are gone everywhere")
OLD_PEAK = "M15 47 L32 15 L49 47"
for n in sorted(os.listdir(BRAND)):
    check_true("%s: no trace of the D-0143 chevron" % n, OLD_PEAK not in read("assets/brand/" + n), "(V)")
gen = read("tools/build_brand.py")
check_true("the generator no longer draws the chevron or the D-0144 book",
           OLD_PEAK not in gen and "_MARK_LEFT" not in gen and "_MARK_ALEF" not in gen, "(V)")

section("2. the mark: three feathers from one root, separated by real gaps")
feathers = [BB.feather_d(t) for t in BB.FEATHER_TIPS]
bold = [BB.feather_d(t, outer=BB.LENS_OUTER_BOLD) for t in BB.FEATHER_TIPS]
check_true("exactly three feathers, all from the same root",
           len(BB.FEATHER_TIPS) == 3 and all(d.startswith("M%s %s " % tuple(BB._num(v) for v in BB.FEATHER_ROOT))
                                             for d in feathers), "(V)")
check_true("feather tips rise in order (lowest first, the amber one on top)",
           BB.FEATHER_TIPS[0][1] > BB.FEATHER_TIPS[1][1] > BB.FEATHER_TIPS[2][1], "(V)")
for n in WITH_MARK:
    s = read("assets/brand/" + n)
    fs = bold if n == "favicon.svg" else feathers
    check_true("%s: draws all three feathers" % n, all(('d="%s"' % d) in s for d in fs), "(V)")
    check_true("%s: the two lower feathers are cut by masks (gaps, not overlaps)" % n,
               len(re.findall(r'mask="url\(#[a-z0-9]+-f[01]\)"', s)) == 2, "(V)")
    ids = re.findall(r'<mask id="([a-z0-9]+-f[0-9])"', s)
    check_true("%s: mask ids are unique in the file" % n, len(ids) == len(set(ids)) == 2, "(V)")
    hexes = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", s)}
    check_true("%s: only the owner's palette" % n, hexes <= PALETTE, "(V) %s" % sorted(hexes - PALETTE))
check_true("favicon uses the fuller 16 px feathers", all(('d="%s"' % d) in read("assets/brand/favicon.svg") for d in bold)
           and not any(('d="%s"' % d) in read("assets/brand/favicon.svg") for d in feathers), "(V)")
mono = read("assets/brand/mark-mono.svg")
check_true("the mono mark has no tile and one colour",
           'rx="15"' not in mono and {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", mono)} == {BB.GREEN}, "(V)")
_nums = lambda d: [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", d)]
check_true("root and tips stay inside the 64-unit grid with a margin",
           all(4 <= v <= 60 for p in (BB.FEATHER_ROOT,) + tuple(BB.FEATHER_TIPS) for v in p), "(V)")

section("3. wordmarks are outlines, never live text")
for n in ("logo.svg", "logo-dark.svg", "logo-mono.svg"):
    s = read("assets/brand/" + n)
    check_true("%s: no <text>, font-family, data: URI or base64" % n,
               "<text" not in s and "font-family" not in s and "data:" not in s and "base64" not in s, "(A)")
    check_true("%s: both scripts present as outlines" % n,
               ('d="%s"' % BG.LATIN_D) in s and ('d="%s"' % BG.PERSIAN_D) in s, "(V)")
check_true("brand_glyphs.py is generated (header names the extractor)",
           "extract_brand_glyphs.py" in read("tools/brand_glyphs.py").split("\n", 6)[0:6].__str__(), "(V)")
check_true("build_brand.py stays stdlib-only (fonttools/harfbuzz only in the dev extractor)",
           re.search(r"^\s*(import|from)\s+(fontTools|uharfbuzz)", gen, re.M) is None
           and re.search(r"^\s*(import|from)\s+(fontTools|uharfbuzz)", read("tools/brand_glyphs.py"), re.M) is None,
           "(V)")
check_true("the extractor pins font sources by commit and sha256",
           read("tools/extract_brand_glyphs.py").count("sha256") >= 1
           and "84ff7096ae3ec6c8be47d906d1a0ba4de7f2ce78c615275c77301964a316e16c" in read("tools/extract_brand_glyphs.py")
           and "696249a2c74b39ffdef55de4df2809c5b639d3ff80d618d8160a095d2fd49dca" in read("tools/extract_brand_glyphs.py"),
           "(V)")

section("4. banner: position and animation on different elements")
b = read("assets/brand/banner.svg")
check_true("no element both animates (class fade) and carries a transform attribute",
           re.search(r'<g class="fade[^"]*" transform=', b) is None
           and re.search(r'<g transform="[^"]*" class="fade', b) is None, "(A)")
check_true("both wordmarks are wrapped: outer group positions, inner group fades",
           re.search(r'<g transform="translate\([0-9.]+ 0\)"><g class="fade d1">', b) is not None
           and re.search(r'<g transform="translate\([0-9.]+ 0\)"><g class="fade d2">', b) is not None, "(V)")

section("5. single source")
check_true("brand files equal tools/build_brand.py output", BB.main(["--check"]) == 0, "(V)")

section("6. D-0146 banner: outlines only, alive, and calm under reduced motion")
check_true("banner has no <text>, font-family, <image>, data: or base64 (looks the same everywhere)",
           not any(x in b for x in ("<text", "font-family", "<image", "data:", "base64")), "(A)")
check_true("every banner line is a frozen outline from brand_glyphs.BANNER",
           all(('d="%s"' % v[0]) in b for v in BG.BANNER.values()), "(V)")
check_true("both taglines present (English and Persian)", "tag_en" in BG.BANNER and "tag_fa" in BG.BANNER, "(V)")
check_true("embers rise from the feather (Simorgh story): one circle per entry",
           b.count('class="ember"') == len(BB._EMBERS) >= 8, "(V)")
_anim = set(re.findall(r"\.([a-z0-9]+)\{[^}]*animation:", b.split("@media")[0]))
_calm = re.search(r"@media \(prefers-reduced-motion:reduce\)\{([^{]+)\{animation:none\}", b)
check_true("every animated class stops under prefers-reduced-motion",
           _calm is not None and _anim <= {c.strip()[1:] for c in _calm.group(1).split(",")}, "(V) %s" % sorted(_anim))
for _v, _k in re.findall(r'<animate [^>]*values="([^"]+)" keyTimes="([^"]+)"', b):
    check_true("SMIL typing: values and keyTimes have the same length",
               len(_v.split(";")) == len(_k.split(";")), "(V)")
check_true("the feathers in the banner have no tile (they float on the canvas)",
           '<rect width="64" height="64" rx="15"' not in b, "(V)")
check_true("the extractor pins JetBrains Mono by sha256",
           "48715a42ec242c21e9f02692891e147d022299a52e48d5e413e1a942193ffeda" in read("tools/extract_brand_glyphs.py"),
           "(V)")

section("7. D-0147 banner ribbon replaces the rising price line")
check_true("the D-0146 price series, candles and area fill are gone",
           not hasattr(BB, "_SERIES") and 'id="bg-series"' not in b and 'id="bg-area"' not in b, "(V)")
_ys = [y for yc, amp, _p, _l, _c, _o, _w in BB._RIBBON for y in (yc - amp, yc + amp)]
check_true("the ribbon stays level and below every line of text (command baseline 340)",
           len(BB._RIBBON) >= 4 and min(_ys) > 344 and max(_ys) < BB.BANNER_H - 4, "(V) %g..%g" % (min(_ys), max(_ys)))
check_true("the ribbon fades out at both ends and its glints stop under reduced motion",
           'mask="url(#bg-ends)"' in b and ".flow," in b.split("@media")[1], "(V)")

summary()
