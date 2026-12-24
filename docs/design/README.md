# Phase 4A: design directions

> **Later change.** The owner chose B, Waybill, here, then rejected it while 4B was built: the map is for
> a driver who has taken one load, not a dispatch board. The product uses a modern neutral look
> instead (Onest, one teal accent, the list leads and the map helps). These three pages stay as the
> record of what was offered. See "Phase 4B" in `docs/DECISIONS.md`.

Three static home-screen pages, built from the same real demo content, so the owner can choose a
direction before any product UI exists. Nothing here is product code: the pages are plain HTML, CSS
and a little JavaScript, and the map is a static SVG stand-in for the MapLibre map of Phase 4B.

| Page | Direction | Type | Mood |
| --- | --- | --- | --- |
| [`a-dispatch.html`](a-dispatch.html) | A, Dispatch board | Fira Sans Condensed, IBM Plex Mono | graphite, amber |
| [`b-waybill.html`](b-waybill.html) | B, Waybill (recommended) | Source Serif 4, Source Code Pro | paper, ink, vermilion |
| [`c-route-sign.html`](c-route-sign.html) | C, Route sign | Onest | white, highway green |

[`index.html`](index.html) shows all three side by side with the reasoning and the recommendation.
On every page, click the search bar (or press Ctrl K, or open `#search`) to see the interpreted
query and its three real results; Escape goes back.

## How to look at it

The pages work from plain files, but a browser pane that blocks local scripts needs a server:

```powershell
python -m http.server 8210 --bind 127.0.0.1 --directory docs/design
```

Then open <http://127.0.0.1:8210/>. Nothing is loaded from the internet (fonts are self-hosted).

## Where the content comes from

- `shared/content.js` is a snapshot of the running local API (`/loads/map`, `/stats/overview`,
  `/stats/routes`, `/loads`, plus the real result of the brief's example search). Every number on the
  pages comes from it; none is typed by hand. The snapshot time is in `generatedAt`, and relative
  times ("4 soat oldin") are computed against it, so a screenshot taken tomorrow looks the same.
- `shared/geo.js` holds Natural Earth country outlines (public domain), cut to Central Asia.
- `shared/format.js`, `shared/icons.js`, `shared/map.js` are the small helpers the three pages share.
- `fonts/` holds self-hosted woff2 subsets (Latin, Latin Extended, Cyrillic, Cyrillic Extended) of
  the five families used; licences are in `fonts/licenses/` (all SIL OFL 1.1).

## Regenerating

From `docs/design/tools` (after `npm install`; `node_modules/` is ignored by git):

```powershell
# content snapshot from the running local stack (make up in web/ first)
python export_content.py --base-url http://localhost:8100/api/v1
# country outlines
node build_map.mjs
# font files and fonts.css
python build_fonts.py
# glyph coverage of candidate families (Uzbek Latin incl. U+02BB, Uzbek Cyrillic, Russian)
$env:PYTHONIOENCODING = 'utf-8'; python check_fonts.py
```

## Known limits of these pages

- The map is a static SVG with Mercator and arcs; the product uses MapLibre and vector tiles.
- Each direction has one theme (A dark, B and C light). The second theme is built in the system step
  for the chosen direction only.
- The phone layouts are sketches. The four official widths are Phase 4B.
- No contrast measurement, keyboard walk-through or motion review yet.
