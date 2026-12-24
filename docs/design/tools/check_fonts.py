"""Check that candidate fonts cover the strings the product will show.

Run from this folder after `npm install`:  python check_fonts.py
Reads the fontsource woff2 files, joins the subsets of one weight and reports missing
characters per family, and whether the font has tabular figures (tnum).
"""
import glob
import sys
from fontTools.ttLib import TTFont

STRINGS = {
    "uz-latin": "Oʻzbekiston Gʻuzor Qoʻqon Margʻilon G‘uzor Farg'ona Toshkent Nukus Xorazm Buxoro Navoiy Qarshi Jizzax Sirdaryo Termiz ʼ ’ ‘ ʻ OʻZBEKISTON",
    "uz-cyrillic": "Ўзбекистон Қўқон Ғузор Тошкент Ҳазорасп Қорақалпоғистон ўқғҳ ЎҚҒҲ",
    "russian": "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    "symbols": "→←↗⇄·•–—×³№°≈≤≥%/:+-,.;!?()[]#",
    "digits": "0123456789",
}

FAMILIES = {
    "sofia-sans-condensed": "@fontsource/sofia-sans-condensed",
    "sofia-sans": "@fontsource/sofia-sans",
    "fira-sans-condensed": "@fontsource/fira-sans-condensed",
    "fira-code": "@fontsource/fira-code",
    "roboto-mono": "@fontsource/roboto-mono",
    "source-code-pro": "@fontsource/source-code-pro",
    "bitter": "@fontsource/bitter",
    "roboto-slab": "@fontsource/roboto-slab",
    "golos-text": "@fontsource/golos-text",
    "geologica": "@fontsource/geologica",
    "literata": "@fontsource/literata",
    "martian-mono": "@fontsource/martian-mono",
    "commissioner": "@fontsource/commissioner",
    "ubuntu-condensed": "@fontsource/ubuntu-condensed",
    "oswald": "@fontsource/oswald",
    "anonymous-pro": "@fontsource/anonymous-pro",
    "ibm-plex-sans-condensed": "@fontsource/ibm-plex-sans-condensed",
    "ibm-plex-mono": "@fontsource/ibm-plex-mono",
    "jetbrains-mono": "@fontsource/jetbrains-mono",
    "pt-mono": "@fontsource/pt-mono",
    "roboto-condensed": "@fontsource/roboto-condensed",
    "source-serif-4": "@fontsource/source-serif-4",
    "onest": "@fontsource/onest",
    "manrope": "@fontsource/manrope",
    "inter": "@fontsource/inter",
}

def covered(slug, pkg, weight="400"):
    cps, tnum = set(), False
    for path in glob.glob(f"node_modules/{pkg}/files/{slug}-*-{weight}-normal.woff2"):
        font = TTFont(path)
        cps |= set(font.getBestCmap())
        if "GSUB" in font:
            tnum |= any(f.FeatureTag == "tnum" for f in font["GSUB"].table.FeatureList.FeatureRecord)
    return cps, tnum

for slug, pkg in FAMILIES.items():
    cps, tnum = covered(slug, pkg)
    if not cps:
        # fall back to 500 when 400 is not shipped
        cps, tnum = covered(slug, pkg, "500")
    row = []
    for name, text in STRINGS.items():
        missing = sorted({c for c in text if not c.isspace() and ord(c) not in cps})
        row.append(f"{name}: " + ("ok" if not missing else "MISSING " + "".join(missing)))
    print(f"{slug:26s} tnum={'yes' if tnum else 'no ':3s} | " + " | ".join(row))
