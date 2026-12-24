# Map glyph files

MapLibre draws place names from **glyph files**: one signed-distance-field protobuf per font stack
and per block of 256 code points. The map style (`web/frontend/src/features/map/style.ts`) asks for
three stacks, and the files are served from `web/frontend/public/map/fonts/`, so the map needs no
third-party font server and works offline.

| Stack | Used for | Source |
| --- | --- | --- |
| `Source Serif 4 Italic` | ordinary places | Source Serif 4, weight 500, italic |
| `Source Serif 4 SemiBold` | regions and country names | Source Serif 4, weight 600 |
| `Source Serif 4 Bold` | the capital, selected labels | Source Serif 4, weight 700 |

Source Serif 4 is licensed under the SIL Open Font License 1.1; the licence text is copied to
`web/frontend/public/map/fonts/OFL.txt`. The glyph files are an unmodified rendering of the glyphs
(the four fontsource subsets of one weight are merged into one font first, nothing is redrawn).

Blocks written: Latin, Latin Extended A and B, modifier letters (Uzbek `oʻ` `gʻ` need U+02BB),
Cyrillic and Cyrillic Supplement (Uzbek `ў қ ғ ҳ`, Russian), general punctuation and the numero
sign. `style.test.ts` checks that every stack the style names has these files.

## Regenerating

You need the fontsource packages (`@fontsource/source-serif-4`, installed by
`docs/design/tools/npm install`), Python with `fonttools` and `brotli`, and Node with `fontnik`.

```powershell
cd web/tools/glyphs
python merge_fonts.py --src ../../../docs/design/tools/node_modules/@fontsource --out ttf
npm install
node make_pbf.mjs
# then copy out/<stack>/*.pbf into web/frontend/public/map/fonts/<stack>/
```

`merge_fonts.py` stops with an error if a letter the map needs (Uzbek Latin, Uzbek Cyrillic,
Russian) is missing from a merged font.

`fontnik` compiles a native addon. It did not build on the Windows host, so the files that are
committed were written inside a throwaway `node:alpine` container with a C++ toolchain. If the build
fails for you, the compiler error names the missing library. The output is deterministic for a given
`fontnik` version, but the committed files were not compared byte for byte against a second run.
