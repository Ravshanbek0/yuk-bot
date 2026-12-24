"""Merge the fontsource subsets (latin, latin-ext, cyrillic, cyrillic-ext) of one weight into one TTF.

fontnik reads one font file per glyph stack, and the subsets split the Uzbek letters across files
(oʻ in latin, қ ғ ҳ in cyrillic-ext), so they are merged first. The merged file is checked for the
letters the map needs; the script exits with an error if one is missing.

Usage (needs `pip install fonttools brotli`):

    python merge_fonts.py --src ../../../docs/design/tools/node_modules/@fontsource --out ttf
"""

import argparse
import sys
from pathlib import Path

from fontTools.merge import Merger
from fontTools.ttLib import TTFont

SUBSETS = ["latin", "latin-ext", "cyrillic", "cyrillic-ext"]

# glyph stack name (the name the map style asks for) -> (fontsource family, variant)
STACKS = {
    "Source Serif 4 Italic": ("source-serif-4", "500-italic"),
    "Source Serif 4 SemiBold": ("source-serif-4", "600-normal"),
    "Source Serif 4 Bold": ("source-serif-4", "700-normal"),
}

# Uzbek Latin (oʻ gʻ and the modifier letters), Uzbek Cyrillic, Russian, numero sign, dash.
REQUIRED = "oʻgʻʼ" + "ўқғҳ" + "ЎҚҒҲ" + "№" + "Щыю" + "—"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", type=Path, required=True, help="the @fontsource folder")
    parser.add_argument("--out", type=Path, default=Path("ttf"), help="where the merged TTFs go")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    failed = False
    for name, (family, variant) in STACKS.items():
        parts = []
        for subset in SUBSETS:
            source = args.src / family / "files" / f"{family}-{subset}-{variant}.woff2"
            font = TTFont(source)
            font.flavor = None
            part = args.out / f"_{family}-{subset}-{variant}.ttf"
            font.save(part)
            parts.append(part)
        merged = Merger().merge([str(p) for p in parts])
        target = args.out / f"{name}.ttf"
        merged.save(target)
        cmap = TTFont(target).getBestCmap()
        missing = [c for c in REQUIRED if ord(c) not in cmap]
        print(name, len(cmap), "codepoints; missing:", missing or "none")
        failed = failed or bool(missing)
        for part in parts:
            part.unlink()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
