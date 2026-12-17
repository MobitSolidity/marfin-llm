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


def _smooth(pts):
    """Catmull-Rom through pts as cubic Beziers (rounded to 0.1)."""
    d = ["M%s %s" % (_num(pts[0][0]), _num(pts[0][1]))]
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
        d.append("C%s %s %s %s %s %s" % tuple(_num(v) for v in c1 + c2 + p2))
    return " ".join(d)


def _line(key, colour, x, baseline, cap, extra=""):
    """A frozen banner text line (tools/brand_glyphs.BANNER), cap height `cap` px."""
    d = BG.BANNER[key][0]
    return ('<path transform="translate(%s %s) scale(%s)" fill="%s"%s d="%s"/>'
            % (_num(x), _num(baseline), _num(cap / 100.0), colour, extra, d))


#: D-0146 banner geometry (1200 x 380 user units).
BANNER_W, BANNER_H = 1200, 380
#: D-0147: a silk ribbon of five wave lines (wind through a feather's barbs) along
#: the bottom edge replaces the D-0146 rising price line. It stays level, below every
#: line of text, and its dashes flow slowly to the right.
#: (y centre, amplitude, phase rad, wavelength, stroke colour index, opacity, width)
_RIBBON = tuple((361, 11.0 - 0.8 * i, 0.42 * i, 700, i % 2, ("%.2f" % (0.42 - 0.05 * i)).lstrip("0"), 1.3)
                for i in range(6))


def _wave(yc, amp, ph, lam, x0=-20, x1=1220, step=40):
    pts = [(x, yc + amp * math.sin(ph + 2 * math.pi * x / lam)) for x in range(x0, x1 + 1, step)]
    return _smooth(pts)


#: Embers rising from the feather (Shahnameh: Zal burns the feather to call the Simorgh).
#: (x, y start, drift x, rise, radius, duration s, delay s, colour index)
_EMBERS = ((150, 238, -14, 150, 2.2, 6.5, 0.0, 0), (176, 214, 10, 170, 1.6, 7.5, 1.1, 1),
           (204, 196, -6, 160, 2.6, 6.0, 2.3, 0), (226, 176, 16, 140, 1.4, 8.0, 0.6, 1),
           (190, 228, 22, 180, 1.8, 7.0, 3.4, 0), (240, 160, -10, 130, 2.0, 6.8, 4.2, 1),
           (162, 250, 6, 190, 1.3, 8.4, 5.0, 0), (214, 206, -20, 150, 1.7, 7.2, 1.8, 1),
           (250, 186, 8, 120, 1.2, 6.2, 2.9, 0), (182, 240, -4, 200, 2.4, 9.0, 3.9, 0),
           (232, 222, 14, 160, 1.5, 7.8, 5.6, 1), (142, 262, -8, 170, 1.9, 8.8, 0.3, 1))


def banner_svg():
    W, H = BANNER_W, BANNER_H
    pal = (AMBER, SAND)
    style = (
        "<style>"
        ".fade{animation:in 1s cubic-bezier(.2,.7,.2,1) both}"
        ".d1{animation-delay:.25s}.d2{animation-delay:.55s}.d3{animation-delay:.85s}"
        ".d4{animation-delay:1.15s}.d5{animation-delay:1.45s}"
        ".rise{animation:rise 1.4s cubic-bezier(.2,.7,.2,1) both}"
        ".sway{transform-box:view-box;transform-origin:%spx %spx;animation:sway 7s ease-in-out 1.4s infinite}"
        ".glow{transform-box:view-box;transform-origin:196px 196px;animation:breathe 5s ease-in-out infinite}"
        ".orbit{transform-box:view-box;transform-origin:196px 196px;animation:spin 48s linear infinite}"
        ".orbit2{transform-box:view-box;transform-origin:196px 196px;animation:spin 72s linear infinite reverse}"
        ".flow{stroke-dasharray:140 1300;animation:flow 9s linear infinite}"
        ".flow2{stroke-dasharray:70 1370;animation:flow 13s linear 2s infinite}"
        ".ribbon{animation:show 2s ease-out .6s both}"
        ".dots{animation:show 2.4s ease-out .2s both}"
        ".ember{opacity:0;animation:ember var(--t) ease-out var(--d) infinite}"
        ".cur{animation:blink 1.05s steps(1) infinite}"
        "@keyframes in{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
        "@keyframes rise{from{opacity:0;transform:translateY(26px) scale(.96)}to{opacity:1;transform:none}}"
        "@keyframes sway{0%%,100%%{transform:rotate(0deg)}50%%{transform:rotate(-2.2deg)}}"
        "@keyframes breathe{0%%,100%%{opacity:.55;transform:scale(1)}50%%{opacity:1;transform:scale(1.08)}}"
        "@keyframes spin{to{transform:rotate(360deg)}}"
        "@keyframes flow{from{stroke-dashoffset:1440}to{stroke-dashoffset:0}}"
        "@keyframes show{from{opacity:0}to{opacity:1}}"
        "@keyframes ember{0%%{opacity:0;transform:translate(0,0)}15%%{opacity:.95}"
        "100%%{opacity:0;transform:translate(var(--x),var(--y))}}"
        "@keyframes blink{50%%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.fade,.rise,.sway,.glow,.orbit,.orbit2,.flow,.flow2,.ribbon,.dots,.ember,.cur"
        "{animation:none}.ember{opacity:.6}}"
        "</style>" % (_num(96 + 188 * FEATHER_ROOT[0] / 64.0), _num(100 + 188 * FEATHER_ROOT[1] / 64.0)))
    defs = (
        "<defs>"
        '<radialGradient id="bg-glow" cx="196" cy="196" r="230" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="%s" stop-opacity=".55"/><stop offset=".45" stop-color="%s" stop-opacity=".16"/>'
        '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="bg-sky" cx="1060" cy="40" r="620" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="%s" stop-opacity=".10"/><stop offset="1" stop-color="%s" stop-opacity="0"/>'
        '</radialGradient>'
        '<linearGradient id="bg-fade" x1="0" y1="0" x2="%d" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="white" stop-opacity="0"/><stop offset=".18" stop-color="white"/>'
        '<stop offset=".82" stop-color="white"/><stop offset="1" stop-color="white" stop-opacity="0"/>'
        '</linearGradient><mask id="bg-ends"><rect width="%d" height="%d" fill="url(#bg-fade)"/></mask>'
        '<pattern id="bg-dot" width="22" height="22" patternUnits="userSpaceOnUse">'
        '<circle cx="11" cy="11" r="1.1" fill="%s"/></pattern>'
        '<radialGradient id="bg-dotfade" cx="1110" cy="70" r="330" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="white" stop-opacity=".5"/><stop offset="1" stop-color="white" stop-opacity="0"/>'
        '</radialGradient><mask id="bg-dotmask"><rect width="%d" height="%d" fill="url(#bg-dotfade)"/></mask>'
        '<filter id="bg-blur" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="3"/></filter>'
        '<clipPath id="bg-clip"><rect width="%d" height="%d" rx="28"/></clipPath>'
        "</defs>" % (AMBER, AMBER, AMBER, SAND, SAND, W, W, H, SAND, W, H, W, H))
    grid = "".join('<path d="M0 %d H%d" stroke="%s" stroke-opacity=".04"/>' % (y, W, SAND)
                   for y in (100, 160, 220, 280))
    ribbon = ['<path d="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="%s"/>'
              % (_wave(yc, amp, ph, lam), (AMBER, SAND)[c], op, _num(sw))
              for yc, amp, ph, lam, c, op, sw in _RIBBON]
    # Glints: a short bright dash travelling along two of the threads.
    ribbon += ['<path class="%s" d="%s" fill="none" stroke="%s" stroke-width="2" stroke-linecap="round"/>'
               % (cls, _wave(*_RIBBON[i][:4]), col) for cls, i, col in (("flow", 0, AMBER), ("flow2", 3, SAND))]
    lead = _wave(*_RIBBON[0][:4])
    embers = "".join(
        '<circle class="ember" cx="%s" cy="%s" r="%s" fill="%s" style="--x:%dpx;--y:-%dpx;--t:%ss;--d:%ss"/>'
        % (_num(x), _num(y), _num(r), pal[c], dx, rise, _num(t), _num(dl))
        for x, y, dx, rise, r, t, dl, c in _EMBERS)
    orbit = ('<g class="orbit"><circle cx="196" cy="196" r="128" fill="none" stroke="%s" stroke-opacity=".16" '
             'stroke-dasharray="2 9"/><circle cx="324" cy="196" r="3.4" fill="%s"/></g>'
             '<g class="orbit2"><circle cx="196" cy="196" r="156" fill="none" stroke="%s" stroke-opacity=".07"/>'
             '<circle cx="196" cy="40" r="2.4" fill="%s" fill-opacity=".8"/></g>' % (SAND, AMBER, SAND, SAND))
    feathers = mark_group(None, SAND, AMBER, size=188, x=96, y=100, uid="b")
    # Text column. The Latin cap height equals the Persian alef height (one baseline).
    tx, cap, base = 360, 64, 150
    k = cap / 100.0
    rx = tx + BG.LATIN_BOX[2] * k + 24
    px = rx + 3 + 24 - BG.PERSIAN_BOX[0] * k
    chips, cx = [], tx
    for key in ("chip_local", "chip_crypto", "chip_forex", "chip_stocks", "chip_macro", "chip_tools"):
        w = BG.BANNER[key][1] * 0.12 + 34
        first = key == "chip_local"
        chips.append('<rect x="%s" y="262" width="%s" height="34" rx="17" fill="%s" fill-opacity="%s" stroke="%s" '
                     'stroke-opacity="%s"/>' % (_num(cx), _num(w), AMBER if first else GREEN,
                                                ".9" if first else ".6", AMBER if first else SAND,
                                                "1" if first else ".35"))
        chips.append(_line(key, CREAM if first else SAND, cx + 17, 285, 12))
        cx += w + 10
    cmd_w = BG.BANNER["cmd"][1] * 0.145
    n = 22
    vals = ";".join(_num(cmd_w * min(i, n) / n) for i in range(n + 1))
    typing = ('<clipPath id="bg-type"><rect x="%s" y="316" height="34" width="%s">'
              '<animate attributeName="width" values="0;%s" keyTimes="%s" dur="3.6s" calcMode="discrete" '
              'fill="freeze"/></rect></clipPath>'
              % (_num(tx - 2), _num(cmd_w + 4), vals,
                 ";".join(["0", "0.5"] + [_num(0.5 + 0.5 * i / n) for i in range(1, n + 1)])))
    # keyTimes and values must have the same length: 0, hold, then n steps.
    body = [
        style, defs,
        '<g clip-path="url(#bg-clip)">',
        '<rect width="%d" height="%d" fill="%s"/>' % (W, H, GREEN),
        '<rect width="%d" height="%d" fill="url(#bg-sky)"/>' % (W, H),
        grid,
        '<rect class="dots" width="%d" height="%d" fill="url(#bg-dot)" fill-opacity=".5" mask="url(#bg-dotmask)"/>'
        % (W, H),
        '<g class="ribbon" mask="url(#bg-ends)">%s</g>' % "".join(ribbon),
        '<path id="bg-lead" d="%s" fill="none"/>' % lead,
        '<circle r="7" fill="%s" fill-opacity=".6" filter="url(#bg-blur)"><animateMotion dur="12s" begin="1s" '
        'repeatCount="indefinite"><mpath href="#bg-lead"/></animateMotion></circle>' % AMBER,
        '<circle class="glow" cx="196" cy="196" r="230" fill="url(#bg-glow)"/>',
        orbit,
        '<g class="rise"><g class="sway">%s</g></g>' % feathers,
        embers,
        '<g transform="translate(%s 0)"><g class="fade d1">%s</g></g>' % (_num(tx), wordmark(BG.LATIN_D, CREAM, 0, base, k)),
        '<g class="fade d1"><rect x="%s" y="%s" width="3" height="%s" rx="1.5" fill="%s"/></g>'
        % (_num(rx), _num(base - cap), _num(cap), AMBER),
        '<g transform="translate(%s 0)"><g class="fade d2">%s</g></g>' % (_num(px), wordmark(BG.PERSIAN_D, SAND, 0, base, k)),
        '<g class="fade d3">%s</g>' % _line("tag_en", CREAM, tx, 196, 15.5, ' fill-opacity=".92"'),
        '<g class="fade d3">%s</g>' % _line("tag_fa", SAND, tx, 236, 19, ' fill-opacity=".85"'),
        '<g class="fade d4">%s</g>' % "".join(chips),
        typing,
        '<g class="fade d5"><g clip-path="url(#bg-type)">%s</g>'
        '<rect class="cur" x="%s" y="322" width="9" height="20" rx="1.5" fill="%s"/></g>'
        % (_line("cmd", SAND, tx, 340, 14.5, ' fill-opacity=".9"'), _num(tx + cmd_w + 6), AMBER),
        '</g>',
        '<rect x=".5" y=".5" width="%d" height="%d" rx="27.5" fill="none" stroke="%s" stroke-opacity=".14"/>'
        % (W - 1, H - 1, SAND),
    ]
    return _svg(W, H, "".join(body), "Andarz — اندرز",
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
