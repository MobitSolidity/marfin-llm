#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extract_brand_glyphs.py -- DEV-ONLY: rebuild tools/brand_glyphs.py (D-0145).

    pip install fonttools uharfbuzz        # dev machine only, never shipped
    python3 tools/extract_brand_glyphs.py  # downloads two OFL fonts, checks sha256

The Andarz wordmarks are outlines taken from two SIL Open Font License 1.1
fonts and frozen as path data in tools/brand_glyphs.py, so tools/build_brand.py
stays standard-library only and no logo depends on a font being installed.

  Latin  «Andarz»  Sora SemiBold (wght 600), tracking -12/1000 em
                   Copyright 2019 The Sora Project Authors, OFL-1.1
  Persian «اندرز»  Vazirmatn Bold (wght 700), shaped by HarfBuzz (RTL joining)
                   Copyright 2015 The Vazirmatn Project Authors, OFL-1.1
  Banner lines     the same two families plus JetBrains Mono Medium for the
                   command line, Copyright 2020 The JetBrains Mono Project
                   Authors, OFL-1.1 (D-0146)

Both are scaled so the Latin cap height and the Persian alef height are 100
units, baseline at y=0, x from 0, rounded to 0.1 unit. OFL-1.1 allows artwork
made from the fonts; the fonts themselves are not redistributed (LICENSES.md).
"""
import hashlib
import io
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "brand_glyphs.py")

# google/fonts at the commits that last touched each family (VERIFIED 2026-12-17).
FONTS = {
    "sora": ("https://raw.githubusercontent.com/google/fonts/a926665019d3f7f25c8b1212cecbfa871e70de82/"
             "ofl/sora/Sora%5Bwght%5D.ttf",
             "84ff7096ae3ec6c8be47d906d1a0ba4de7f2ce78c615275c77301964a316e16c"),
    "vazirmatn": ("https://raw.githubusercontent.com/google/fonts/55cec97403f95d01f84fa905f31ffac533af17a5/"
                  "ofl/vazirmatn/Vazirmatn%5Bwght%5D.ttf",
                  "696249a2c74b39ffdef55de4df2809c5b639d3ff80d618d8160a095d2fd49dca"),
    "jetbrainsmono": ("https://raw.githubusercontent.com/google/fonts/5b2a790a0441798066e4271b1052c4aa2237eeee/"
                      "ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
                      "48715a42ec242c21e9f02692891e147d022299a52e48d5e413e1a942193ffeda"),
}

#: Banner lines (README header, D-0146): key -> (font, wght, tracking, text). Latin and mono
#: lines are scaled to cap height 100 ("H"), Persian lines to alef height 100.
BANNER_TEXTS = (
    ("tag_en", "sora", 400, 0, "Local \u00b7 bilingual \u00b7 evidence-first financial assistant"),
    ("tag_fa", "vazirmatn", 500, 0, "\u062f\u0633\u062a\u06cc\u0627\u0631 \u0645\u0627\u0644\u06cc "
                                    "\u0645\u062d\u0644\u06cc\u060c \u062f\u0648\u0632\u0628\u0627\u0646\u0647 "
                                    "\u0648 \u0645\u0628\u062a\u0646\u06cc \u0628\u0631 "
                                    "\u0634\u0648\u0627\u0647\u062f"),
    ("chip_crypto", "sora", 600, 0, "Crypto"),
    ("chip_forex", "sora", 600, 0, "Forex"),
    ("chip_stocks", "sora", 600, 0, "US stocks"),
    ("chip_macro", "sora", 600, 0, "Macro"),
    ("chip_tools", "sora", 600, 0, "85 tools"),
    ("chip_local", "sora", 600, 0, "Runs offline"),
    ("cmd", "jetbrainsmono", 500, 0, "$ python scripts/ui.py"),
)


def fetch(name):
    url, sha = FONTS[name]
    data = urllib.request.urlopen(url, timeout=60).read()
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        raise SystemExit("sha256 mismatch for %s: %s" % (name, got))
    return data


def shaped_outline(data, text, wght, tracking=0):
    """(svg path in font units with y up flipped to y down, advance, upm, font)."""
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.boundsPen import BoundsPen
    font = instancer.instantiateVariableFont(TTFont(io.BytesIO(data)), {"wght": wght})
    buf = io.BytesIO()
    font.save(buf)
    hbfont = hb.Font(hb.Face(buf.getvalue()))
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(hbfont, b, {"kern": True, "liga": True})
    gs, order = font.getGlyphSet(), font.getGlyphOrder()
    return b, gs, order, font["head"].unitsPerEm, tracking, SVGPathPen, TransformPen, BoundsPen


def build_mark(data, text, wght, tracking, ref_glyph):
    b, gs, order, upm, tr, SVGPathPen, TransformPen, BoundsPen = shaped_outline(data, text, wght, tracking)
    bp = BoundsPen(gs)
    gs[ref_glyph].draw(bp)
    ref_h = bp.bounds[3]                         # height above the baseline
    k = 100.0 / ref_h

    def num(v):
        s = "%.1f" % v
        return s[:-2] if s.endswith(".0") else s
    pen = SVGPathPen(gs, ntos=num)
    x = 0.0
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        tp = TransformPen(pen, (k, 0, 0, -k, (x + pos.x_offset) * k, -pos.y_offset * k))
        gs[order[info.codepoint]].draw(tp)
        x += pos.x_advance + tr
    width = (x - tr) * k
    bounds = BoundsPen(gs)
    x = 0.0
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        tp = TransformPen(bounds, (k, 0, 0, -k, (x + pos.x_offset) * k, -pos.y_offset * k))
        gs[order[info.codepoint]].draw(tp)
        x += pos.x_advance + tr
    x0, y0, x1, y1 = bounds.bounds
    return pen.getCommands(), round(width, 1), [round(v, 1) for v in (x0, y0, x1, y1)]


def main():
    fonts = {n: fetch(n) for n in FONTS}
    sora, vaz = fonts["sora"], fonts["vazirmatn"]
    ld, lw, lb = build_mark(sora, "Andarz", 600, -12, "H")
    pd, pw, pb = build_mark(vaz, "اندرز", 700, 0, _alef_name(vaz))
    src = ('# -*- coding: utf-8 -*-\n'
           '"""GENERATED by tools/extract_brand_glyphs.py (D-0145) -- do not edit by hand.\n\n'
           'Wordmark outlines, cap height / alef height = 100 units, baseline y=0, y down.\n'
           'Latin: Sora SemiBold, (c) 2019 The Sora Project Authors, OFL-1.1.\n'
           'Persian: Vazirmatn Bold, (c) 2015 The Vazirmatn Project Authors, OFL-1.1.\n"""\n\n'
           'LATIN_D = %r\nLATIN_W = %r\nLATIN_BOX = %r\n\n'
           'PERSIAN_D = %r\nPERSIAN_W = %r\nPERSIAN_BOX = %r\n' % (ld, lw, lb, pd, pw, pb))
    src += ('\n# Banner lines (D-0146): key -> (path, advance width, [x0, y0, x1, y1]).\n'
            '# Latin: Sora; Persian: Vazirmatn; command: JetBrains Mono Medium,\n'
            '# (c) 2020 The JetBrains Mono Project Authors, OFL-1.1.\nBANNER = {\n')
    for key, fname, wght, tr, text in BANNER_TEXTS:
        ref = _alef_name(fonts[fname]) if fname == "vazirmatn" else "H"
        d, w, bx = build_mark(fonts[fname], text, wght, tr, ref)
        src += '    %r: (%r, %r, %r),\n' % (key, d, w, bx)
    src += '}\n'
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(src)
    print("wrote tools/brand_glyphs.py (latin %d chars, persian %d chars)" % (len(ld), len(pd)))


def _alef_name(data):
    from fontTools.ttLib import TTFont
    return TTFont(io.BytesIO(data)).getBestCmap()[0x0627]


if __name__ == "__main__":
    sys.exit(main())
