# Map glyph files

MapLibre draws place names from **glyph files**: one signed-distance-field protobuf per font stack
and per block of 256 code points. The map style (`web/frontend/src/features/map/style.ts`) asks for
three stacks, and the files are served from `web/frontend/public/map/fonts/`, so the map needs no
third-party font server and works offline.

| Stack | Used for | Source |
| --- | --- | --- |
| `Onest Medium` | ordinary places | Onest, weight 500 |
| `Onest SemiBold` | regions and country names | Onest, weight 600 |
| `Onest Bold` | the capital, selected labels | Onest, weight 700 |

Onest is licensed under the SIL Open Font License 1.1; the licence text is copied to
`web/frontend/public/map/fonts/OFL.txt`. The glyph files are an unmodified rendering of the glyphs
(Onest is a variable font: each of the four fontsource subsets is pinned to one weight and they are merged into one font first, nothing is redrawn).

Blocks written: Latin, Latin Extended A and B, modifier letters (Uzbek `oʻ` `gʻ` need U+02BB),
Cyrillic and Cyrillic Supplement (Uzbek `ў қ ғ ҳ`, Russian), general punctuation and the numero
sign. `style.test.ts` checks that every stack the style names has these files.

## Regenerating

You need the fontsource package (`@fontsource-variable/onest`, installed by `npm install` in
`web/frontend`), Python with `fonttools` and `brotli`, and Node with `fontnik`.

```powershell
cd web/tools/glyphs
python merge_fonts.py --src ../../frontend/node_modules/@fontsource-variable --out ttf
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
