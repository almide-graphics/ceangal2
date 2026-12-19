#!/usr/bin/env python3
"""Build the bundled fonts in assets/fonts/ from upstream OFL sources.

Variable fonts are instanced to static Regular (and SemiBold for the UI
face), then subset:

  ui.ttf / ui-semibold.ttf   Inter          Latin, Latin-1, punctuation, symbols
  mono.ttf                    JetBrains Mono Latin, box drawing, arrows, symbols
  cjk.ttf                     Noto Sans JP   kana, CJK punctuation, fullwidth forms,
                                             every kanji in JIS X 0208 (cp932)
  arabic.ttf                  Noto Sans Arabic   Arabic, Persian / Urdu letters, presentation forms
                                             (almide_ui.text joins letters through them)
  hebrew.ttf                  Noto Sans Hebrew
  thai.ttf                    Noto Sans Thai
  emoji.ttf                   Noto Emoji     monochrome emoji: symbols in text presentation
  emoji-color.ttf             Twemoji Mozilla  colour emoji (COLRv0 layers, CPAL palette, its GSUB
                                             for ZWJ sequences, flags, keycaps, skin tones)
  devanagari.ttf / bengali.ttf / tamil.ttf / gurmukhi.ttf / gujarati.ttf / telugu.ttf /
  kannada.ttf / malayalam.ttf                Noto Sans for each script,
                                             with their OpenType layout (GSUB, GPOS, GDEF):
                                             almide_ui.indic shapes them

The UI faces also cover Greek and Cyrillic. Fallback fonts are loaded the
first time a character needs them (lazily on the web).

Usage (needs fonttools):  python3 tools/build_fonts.py <dir with upstream .ttf> [name…]
(names: ui mono cjk arabic hebrew thai emoji emoji-color, and the Indic scripts below; default all)
Upstream files from https://github.com/google/fonts: ofl/inter/Inter[opsz,wght].ttf,
ofl/jetbrainsmono/JetBrainsMono[wght].ttf, ofl/notosansjp/NotoSansJP[wght].ttf,
ofl/notosansarabic/NotoSansArabic[wdth,wght].ttf, ofl/notosanshebrew/NotoSansHebrew[wdth,wght].ttf,
ofl/notosansthai/NotoSansThai[wdth,wght].ttf, ofl/notoemoji/NotoEmoji[wght].ttf,
ofl/notosansdevanagari/NotoSansDevanagari[wdth,wght].ttf, ofl/notosansbengali/NotoSansBengali[wdth,wght].ttf,
ofl/notosanstamil/NotoSansTamil[wdth,wght].ttf, and likewise notosansgurmukhi, notosansgujarati,
notosanstelugu, notosanskannada, notosansmalayalam; Twemoji.Mozilla.ttf from
https://github.com/mozilla/twemoji-colr/releases/tag/v0.7.0 (CC-BY 4.0 art, Apache-2.0 build).
"""
import os
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "fonts")

LATIN = list(range(0x20, 0x7F)) + list(range(0xA0, 0x180)) + [
    0x2010, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2030,
    0x2039, 0x203A, 0x20AC, 0x2122, 0x2190, 0x2191, 0x2192, 0x2193, 0x2212, 0x2318,
    0x2325, 0x21E7, 0x23CE, 0x232B, 0x2713, 0x2715, 0x25B6, 0x25BC, 0x25B2, 0x25C0, 0x00D7,
]
GREEK_CYRILLIC = list(range(0x370, 0x400)) + list(range(0x400, 0x530))
PUNCT = [0x20, 0x2E, 0x2C, 0x3A, 0x3B, 0x21, 0x3F, 0x28, 0x29, 0xA0, 0x200C, 0x200D, 0x200E, 0x200F, 0x25CC]
ARABIC = list(range(0x600, 0x700)) + list(range(0x750, 0x780)) + list(range(0xFB50, 0xFE00)) + list(range(0xFE70, 0xFF00)) + PUNCT
HEBREW = list(range(0x590, 0x600)) + list(range(0xFB1D, 0xFB50)) + PUNCT
THAI = list(range(0xE00, 0xE80)) + PUNCT
INDIC_COMMON = PUNCT + [0x0964, 0x0965, 0x00A0, 0x2010, 0x2013, 0x2014]
INDIC_FONTS = [
    ("devanagari", "NotoSansDevanagari", list(range(0x900, 0x980)) + list(range(0xA8E0, 0xA900))),
    ("bengali", "NotoSansBengali", list(range(0x980, 0xA00))),
    ("tamil", "NotoSansTamil", list(range(0xB80, 0xC00))),
    ("gurmukhi", "NotoSansGurmukhi", list(range(0xA00, 0xA80))),
    ("gujarati", "NotoSansGujarati", list(range(0xA80, 0xB00))),
    ("telugu", "NotoSansTelugu", list(range(0xC00, 0xC80))),
    ("kannada", "NotoSansKannada", list(range(0xC80, 0xD00))),
    ("malayalam", "NotoSansMalayalam", list(range(0xD00, 0xD80))),
]
MONO_EXTRA = list(range(0x2500, 0x2580)) + list(range(0x2190, 0x2200)) + list(range(0x2200, 0x2300))


def cjk_codepoints():
    cps = set(range(0x3000, 0x3100))          # CJK punctuation, hiragana, katakana
    cps |= set(range(0x31F0, 0x3200))         # katakana phonetic extensions
    cps |= set(range(0xFF00, 0xFFF0))         # fullwidth / halfwidth forms
    for cp in range(0x4E00, 0xA000):          # kanji present in JIS X 0208 / cp932
        try:
            chr(cp).encode("cp932")
            cps.add(cp)
        except UnicodeEncodeError:
            pass
    cps |= {0x2015, 0x2016, 0x2018, 0x2019, 0x201C, 0x201D, 0x2025, 0x2026, 0x203B, 0x2116, 0x2121, 0x25A0, 0x25A1, 0x25B2, 0x25B3, 0x25CB, 0x25CF, 0x25CE, 0x2605, 0x2606}
    return sorted(cps)


def build(src, dst, axes, unicodes, keep_layout=True, all_features=False):
    font = TTFont(src)
    if "fvar" in font:
        font = instancer.instantiateVariableFont(font, axes, updateFontNames=False)
    opts = subset.Options()
    opts.layout_features = ["*"] if all_features else ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk"] if keep_layout else []
    opts.layout_scripts = ["*"]
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    opts.notdef_outline = True
    opts.glyph_names = False
    opts.hinting = False
    s = subset.Subsetter(opts)
    s.populate(unicodes=unicodes)
    s.subset(font)
    font.save(dst)
    print(f"{os.path.relpath(dst, ROOT)}: {os.path.getsize(dst) // 1024} KiB, {font['maxp'].numGlyphs} glyphs")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "."
    want = set(sys.argv[2:]) or {"ui", "mono", "cjk", "arabic", "hebrew", "thai", "emoji", "emoji-color"} | {n for n, _, _ in INDIC_FONTS}
    os.makedirs(OUT, exist_ok=True)
    f = lambda n: os.path.join(src, n)
    o = lambda n: os.path.join(OUT, n)
    if "ui" in want:
        build(f("Inter[opsz,wght].ttf"), o("ui.ttf"), {"wght": 400, "opsz": 14}, LATIN + GREEK_CYRILLIC)
        build(f("Inter[opsz,wght].ttf"), o("ui-semibold.ttf"), {"wght": 600, "opsz": 14}, LATIN + GREEK_CYRILLIC)
    if "mono" in want:
        build(f("JetBrainsMono[wght].ttf"), o("mono.ttf"), {"wght": 400}, LATIN + MONO_EXTRA, keep_layout=False)
    if "cjk" in want:
        build(f("NotoSansJP[wght].ttf"), o("cjk.ttf"), {"wght": 400}, cjk_codepoints(), keep_layout=False)
    # Arabic: its layout tables join the letters, form lam-alef and place marks (almide_ui.arabic)
    if "arabic" in want:
        build(f("NotoSansArabic[wdth,wght].ttf"), o("arabic.ttf"), {"wght": 400, "wdth": 100}, ARABIC, all_features=True)
    if "hebrew" in want:
        build(f("NotoSansHebrew[wdth,wght].ttf"), o("hebrew.ttf"), {"wght": 400, "wdth": 100}, HEBREW, keep_layout=False)
    if "thai" in want:
        build(f("NotoSansThai[wdth,wght].ttf"), o("thai.ttf"), {"wght": 400, "wdth": 100}, THAI, keep_layout=False)
    if "emoji" in want:
        emoji = TTFont(f("NotoEmoji[wght].ttf")).getBestCmap().keys()
        build(f("NotoEmoji[wght].ttf"), o("emoji.ttf"), {"wght": 400}, sorted(emoji), keep_layout=False)
    if "emoji-color" in want:
        emoji = TTFont(f("Twemoji.Mozilla.ttf")).getBestCmap().keys()
        build(f("Twemoji.Mozilla.ttf"), o("emoji-color.ttf"), {}, sorted(emoji), all_features=True)
    # Indic: the fonts' own layout tables do the conjuncts, half forms, reph and marks
    for name, family, cps in INDIC_FONTS:
        if name in want:
            build(f(family + "[wdth,wght].ttf"), o(name + ".ttf"), {"wght": 400, "wdth": 100}, cps + INDIC_COMMON, all_features=True)


if __name__ == "__main__":
    main()
