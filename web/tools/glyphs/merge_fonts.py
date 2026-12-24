"""Merge the fontsource subsets (latin, latin-ext, cyrillic, cyrillic-ext) of one weight into one TTF.

Onest is a variable font, so each subset is first pinned to the weight of the stack. fontnik reads
one font file per glyph stack, and the subsets split the Uzbek letters across files (oʻ in latin,
қ ғ ҳ in cyrillic-ext), so they are merged next. The merged file is checked for the letters the map
needs; the script exits with an error if one is missing.

Usage (needs `pip install fonttools brotli`):

    python merge_fonts.py --src ../../frontend/node_modules/@fontsource-variable --out ttf
"""

import argparse
import sys
from pathlib import Path

from fontTools.merge import Merger
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SUBSETS = ["latin", "latin-ext", "cyrillic", "cyrillic-ext"]

# glyph stack name (the name the map style asks for) -> (fontsource family, weight)
STACKS = {
    "Onest Medium": ("onest", 500),
    "Onest SemiBold": ("onest", 600),
    "Onest Bold": ("onest", 700),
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
    for name, (family, weight) in STACKS.items():
        parts = []
        for subset in SUBSETS:
            source = args.src / family / "files" / f"{family}-{subset}-wght-normal.woff2"
            font = TTFont(source)
            font.flavor = None
            font = instancer.instantiateVariableFont(font, {"wght": weight})
            part = args.out / f"_{family}-{subset}-{weight}.ttf"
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
