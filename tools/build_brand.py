#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_brand.py -- the single source of the Andarz (اندرز) brand assets (D-0143; new mark D-0144).

    python3 tools/build_brand.py            # rewrite assets/brand/*.svg
    python3 tools/build_brand.py --check    # exit 1 if any committed file differs

Every asset is geometry written out here: no raster, no font file, no <text>
element in a logo or mark. The wordmarks (D-0145) are outlines of two SIL OFL-1.1
fonts -- Sora SemiBold for «Andarz», Vazirmatn Bold for «اندرز», shaped by
HarfBuzz -- frozen as path data in tools/brand_glyphs.py by the dev-only
tools/extract_brand_glyphs.py, so this file stays standard-library only and no
logo depends on an installed font. The palette is the owner's
(colorhunt 09251c-a55704-f3d2af-f8eadc).

The mark (D-0145): three feathers of the Simorgh. In the Shahnameh the Simorgh,
the bird of wisdom, gives Zal a feather to burn whenever he needs her counsel --
andarz. The feathers rise from one root and lengthen as they climb, so the mark
also reads as a rising fan: counsel that grows. Each feather is a lens between two
circular arcs (constructed geometry, no freehand curves); the gaps between them are
cut with masks, so every variant is transparent where it should be. It replaces the
D-0143 chevron-and-dot (generic, close to an existing telecom brand) and the
short-lived D-0144 book.
tests/test_d0143.py checks the committed files equal this output (no drift),
that no logo or mark contains <text>, <image> or a data: URL, and that only
palette colours appear.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "brand")

GREEN = "#09251C"     # deep green
AMBER = "#A55704"     # amber
SAND = "#F3D2AF"      # sand
CREAM = "#F8EADC"     # cream
PALETTE = (GREEN, AMBER, SAND, CREAM)

# ---------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------
import math                                                       # noqa: E402

import brand_glyphs as BG                                         # noqa: E402

#: Feathers on the 64-unit grid: (root, tip), drawn bottom to top. One root, so the
#: fan opens from a single point; the tips climb and the top feather is longest.
FEATHER_ROOT = (14.5, 54.5)
FEATHER_TIPS = ((59.0, 45.0), (55.0, 23.0), (42.5, 6.5))
#: Lens shape: outer arc radius and inner arc radius as multiples of the chord.
#: A smaller outer ratio is a fuller feather (the favicon uses a fuller one).
LENS_OUTER, LENS_INNER = 0.60, 1.05
LENS_OUTER_BOLD = 0.555
GAP = 2.6          # width of the cut between feathers, grid units


def _num(v):
    s = "%.2f" % v
    return s.rstrip("0").rstrip(".") if "." in s else s


def feather_d(tip, outer=LENS_OUTER, inner=LENS_INNER, root=FEATHER_ROOT):
    """A lens from root to tip: outer arc bulging up-left, flatter inner arc back."""
    ch = math.dist(root, tip)
    r1, r2 = outer * ch, inner * ch
    return "M%s %s A%s %s 0 0 1 %s %s A%s %s 0 0 0 %s %s Z" % (
        _num(root[0]), _num(root[1]), _num(r1), _num(r1), _num(tip[0]), _num(tip[1]),
        _num(r2), _num(r2), _num(root[0]), _num(root[1]))


def mark_group(tile, lower, top, size=64, x=0, y=0, bold=False, uid="m"):
    """
    The mark on a 64-unit grid. tile=None for the bare (monochrome) mark.
    lower: colour of the two lower feathers; top: the long top feather.
    uid keeps mask ids unique when one file holds the mark more than once.
    """
    s = size / 64.0
    outer = LENS_OUTER_BOLD if bold else LENS_OUTER
    ds = [feather_d(t, outer) for t in FEATHER_TIPS]
    cols = (lower, lower, top)
    g = ['<g transform="translate(%g %g) scale(%g)">' % (x, y, s)]
    if tile:
        g.append('<rect width="64" height="64" rx="15" fill="%s"/>' % tile)
    # Feather i is masked by every feather above it, widened by GAP: a real gap,
    # transparent on any background.
    defs = []
    for i in range(len(ds) - 1):
        cut = "".join('<path d="%s" fill="black" stroke="black" stroke-width="%g" '
                      'stroke-linejoin="round"/>' % (d, GAP) for d in ds[i + 1:])
        defs.append('<mask id="%s-f%d" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64">'
                    '<rect width="64" height="64" fill="white"/>%s</mask>' % (uid, i, cut))
    g.append("<defs>%s</defs>" % "".join(defs))
    for i, (d, c) in enumerate(zip(ds, cols)):
        m = ' mask="url(#%s-f%d)"' % (uid, i) if i < len(ds) - 1 else ""
        g.append('<path d="%s" fill="%s"%s/>' % (d, c, m))
    g.append("</g>")
    return "".join(g)


def wordmark(d, colour, x, baseline, scale):
    """A frozen wordmark outline (tools/brand_glyphs.py) placed at x, baseline."""
    return '<g transform="translate(%g %g) scale(%g)"><path d="%s" fill="%s"/></g>' % (
        x, baseline, scale, d, colour)


def _svg(w, h, body, title, desc=""):
    d = '<desc id="d">%s</desc>' % desc if desc else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" width="%g" height="%g" '
            'role="img" aria-labelledby="t%s"><title id="t">%s</title>%s%s</svg>\n'
            % (w, h, w, h, " d" if desc else "", title, d, body))


MARK_SCHEMES = {
    # name: (tile, lower feathers, top feather)   -- used on:
    "mark": (GREEN, SAND, AMBER),          # default app icon (dark tile)
    "mark-light": (CREAM, GREEN, AMBER),   # on dark backgrounds, where a dark tile would vanish
    "mark-mono": (None, GREEN, GREEN),     # one colour, no tile (print, stamps)
}

LOGO_SCHEMES = {
    # name: (mark scheme, latin colour, persian colour, rule colour)
    "logo": ("mark", GREEN, GREEN, AMBER),          # light backgrounds (default)
    "logo-dark": ("mark-light", CREAM, SAND, AMBER),  # dark backgrounds
    "logo-mono": ("mark-mono", GREEN, GREEN, GREEN),
}

#: Horizontal lockup: mark | «Andarz» | rule | «اندرز». One baseline, the Latin cap
#: height equal to the Persian alef height, so neither script is the subtitle.
LOCKUP = {"h": 96, "mark": 72, "mark_x": 4, "text_x": 98, "baseline": 64, "scale": 0.36,
          "gap": 20, "rule_w": 2}


def mark_svg(name):
    tile, lower, top = MARK_SCHEMES[name]
    return _svg(64, 64, mark_group(tile, lower, top), "Andarz")


def favicon_svg():
    # 16 px is 4 grid units per device pixel: fuller feathers.
    return _svg(64, 64, mark_group(GREEN, SAND, AMBER, bold=True), "Andarz")


def logo_svg(name):
    mk, lat, per, rule = LOGO_SCHEMES[name]
    tile, lower, top = MARK_SCHEMES[mk]
    L = LOCKUP
    k, base = L["scale"], L["baseline"]
    lx = L["text_x"]
    rx = lx + BG.LATIN_BOX[2] * k + L["gap"]
    px = rx + L["rule_w"] + L["gap"] - BG.PERSIAN_BOX[0] * k
    W = px + BG.PERSIAN_BOX[2] * k + 6
    body = [mark_group(tile, lower, top, size=L["mark"], x=L["mark_x"], y=(L["h"] - L["mark"]) / 2.0),
            wordmark(BG.LATIN_D, lat, lx, base, k),
            '<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (
                round(rx, 2), base - 100 * k, L["rule_w"], 100 * k, rule),
            wordmark(BG.PERSIAN_D, per, round(px, 2), base, k)]
    return _svg(round(W), L["h"], "".join(body), "Andarz — اندرز",
                "Andarz (Persian: اندرز, counsel): local, bilingual financial assistant")


def banner_svg():
    chips = []
    x = 252
    for label_d, w in ((("Crypto",), 104), (("Forex",), 96), (("US stocks",), 128), (("Macro",), 96),
                       (("85 tools",), 116)):
        chips.append('<g transform="translate(%d 238)"><rect width="%d" height="30" rx="15" fill="%s" '
                     'fill-opacity="0.9" stroke="%s" stroke-opacity="0.55"/>'
                     '<text x="%d" y="20" text-anchor="middle" class="t chip">%s</text></g>'
                     % (x, w, GREEN, SAND, w // 2, label_d[0]))
        x += w + 10
    style = (
        "<style>"
        ".t{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}"
        ".chip{font-size:15px;font-weight:600;fill:%s}"
        ".sub{font-size:21px;fill:%s}"
        ".mono{font-family:Consolas,'DejaVu Sans Mono',monospace;font-size:17px;fill:%s}"
        ".line{stroke-dasharray:1500;animation:draw 3s ease-out .3s both}"
        ".fade{animation:in .9s ease-out both}"
        ".d1{animation-delay:.2s}.d2{animation-delay:.7s}.d3{animation-delay:1.2s}.d4{animation-delay:1.7s}"
        ".cur{animation:blink 1s steps(1) infinite}"
        ".pulse{animation:pulse 2.4s ease-in-out infinite;transform-origin:1068px 104px}"
        "@keyframes draw{from{stroke-dashoffset:1500}to{stroke-dashoffset:0}}"
        "@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
        "@keyframes blink{50%%{opacity:0}}"
        "@keyframes pulse{0%%,100%%{opacity:.9}50%%{opacity:.3}}"
        "@media (prefers-reduced-motion:reduce){.line,.fade,.cur,.pulse{animation:none}}"
        "</style>" % (CREAM, SAND, SAND))
    trend = "M0 322 L130 314 L240 318 L340 306 L440 310 L540 300 L640 302 L740 284 L850 262 L940 200 L1010 148 L1068 104 L1200 74"
    body = [
        style,
        '<rect width="1200" height="340" rx="26" fill="%s"/>' % GREEN,
        '<path d="%s L1200 340 L0 340 Z" fill="%s" fill-opacity="0.10" class="fade d3"/>' % (trend, AMBER),
        '<path class="line" d="%s" fill="none" stroke="%s" stroke-width="4" stroke-linejoin="round" '
        'stroke-linecap="round"/>' % (trend, AMBER),
        '<circle class="pulse" cx="1068" cy="104" r="9" fill="%s"/>' % SAND,
        mark_group(GREEN, SAND, AMBER, size=150, x=60, y=56, uid="b").replace(
            '<rect width="64" height="64" rx="15" fill="%s"/>' % GREEN,
            '<rect width="64" height="64" rx="15" fill="%s" stroke="%s" stroke-opacity="0.45" stroke-width="1"/>'
            % (GREEN, SAND)),
        # D-0144: the fade animation sets a CSS transform, which replaces an SVG transform
        # attribute on the same element (MEASURED in Chromium: both wordmarks ended at the
        # top-left corner). Position on an outer group, animate an inner one.
        '<g transform="translate(252 0)"><g class="fade d1">%s</g></g>' % wordmark(BG.LATIN_D, CREAM, 0, 128, 0.6),
        '<g transform="translate(%g 0)"><g class="fade d2">%s</g></g>' % (
            round(252 + BG.LATIN_BOX[2] * 0.6 + 34 - BG.PERSIAN_BOX[0] * 0.6, 2),
            wordmark(BG.PERSIAN_D, SAND, 0, 128, 0.6)),
        '<text x="252" y="190" class="t sub fade d2">Local · bilingual · evidence-first financial assistant</text>',
        "".join(chips).replace("<g ", '<g class="fade d3" ', 1) if False else
        '<g class="fade d3">%s</g>' % "".join(chips),
        '<text x="252" y="306" class="mono fade d4">$ python scripts/ui.py<tspan class="cur" fill="%s"> ▌</tspan>'
        '</text>' % AMBER,
    ]
    return _svg(1200, 340, "".join(body), "Andarz — اندرز",
                "Andarz: local, bilingual (Persian-English) financial assistant: crypto, forex, US stocks and "
                "macro data, 85 deterministic tools, local model by default.")


def terminal_svg():
    lines = [
        (70, '<tspan fill="%s">C:\\&gt;</tspan> git clone https://github.com/MobitSolidity/marfin-llm.git' % SAND, CREAM),
        (96, '<tspan fill="%s">C:\\&gt;</tspan> cd marfin-llm' % SAND, CREAM),
        (122, '<tspan fill="%s">C:\\marfin-llm&gt;</tspan> bash tests/run_all.sh' % SAND, CREAM),
        (148, "  ... no model and no network needed", SAND),
        (174, "  ALL GREEN", "#7FC8A0"),
        (200, '<tspan fill="%s">C:\\marfin-llm&gt;</tspan> python scripts\\ui.py --model C:\\models\\Qwen3.5-4B-Q4_K_M.gguf'
         % SAND, CREAM),
        (226, "  Andarz UI: http://127.0.0.1:8765/   (Ctrl+C to stop)", "#E7A35C"),
        (252, '<tspan fill="%s">C:\\marfin-llm&gt;</tspan><tspan class="cur" fill="%s"> ▌</tspan>' % (SAND, SAND), CREAM),
    ]
    style = ("<style>.m{font-family:Consolas,'DejaVu Sans Mono',monospace;font-size:15px}"
             ".l{animation:show .01s linear both}"
             + "".join(".l%d{animation-delay:%.1fs}" % (i + 1, 0.4 + 0.8 * i) for i in range(len(lines)))
             + ".cur{animation:blink 1s steps(1) infinite}"
             "@keyframes show{from{opacity:0}to{opacity:1}}@keyframes blink{50%{opacity:0}}"
             "@media (prefers-reduced-motion:reduce){.l,.cur{animation:none}}</style>")
    body = [style, '<rect width="860" height="300" rx="14" fill="%s"/>' % GREEN,
            '<rect width="860" height="36" rx="14" fill="#123A2C"/><rect y="22" width="860" height="14" fill="#123A2C"/>',
            '<circle cx="22" cy="18" r="6" fill="%s"/><circle cx="42" cy="18" r="6" fill="%s"/>'
            '<circle cx="62" cy="18" r="6" fill="%s"/>' % (AMBER, SAND, CREAM),
            '<text x="430" y="23" text-anchor="middle" class="m" font-size="13" fill="%s">cmd — Andarz</text>' % SAND,
            '<g class="m">']
    for i, (y, t, c) in enumerate(lines, 1):
        body.append('<text x="22" y="%d" class="l l%d" fill="%s">%s</text>' % (y, i, c, t))
    body.append("</g>")
    return _svg(860, 300, "".join(body), "Andarz quick start",
                "A terminal session: clone, run the tests, start the local web UI on 127.0.0.1:8765.")


def build():
    files = {"%s.svg" % n: mark_svg(n) for n in MARK_SCHEMES}
    files.update({"%s.svg" % n: logo_svg(n) for n in LOGO_SCHEMES})
    files["favicon.svg"] = favicon_svg()
    files["banner.svg"] = banner_svg()
    files["terminal.svg"] = terminal_svg()
    return files


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    files = build()
    if "--check" in argv:
        bad = [n for n, s in files.items()
               if not os.path.exists(os.path.join(OUT, n))
               or open(os.path.join(OUT, n), encoding="utf-8").read() != s]
        for n in bad:
            print("DRIFT: assets/brand/%s differs from tools/build_brand.py" % n)
        return 1 if bad else 0
    os.makedirs(OUT, exist_ok=True)
    for n, s in sorted(files.items()):
        with open(os.path.join(OUT, n), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(s)
        print("wrote assets/brand/%s" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
