// Writes MapLibre glyph ranges (SDF, protobuf) for every TTF in ./ttf into
// ./out/<stack>/<start>-<end>.pbf. Copy the result to web/frontend/public/map/fonts/.
// Run from this folder after `npm install` (fontnik builds a native module; see README.md).
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const fontnik = require("fontnik");

// Latin, Latin Extended, modifier letters (U+02BB), Cyrillic and its supplement, general punctuation,
// letterlike symbols (№).
const starts = [0, 256, 512, 768, 1024, 1280, 1536, 8192, 8448];

fs.mkdirSync("out", { recursive: true });
for (const file of fs.readdirSync("ttf")) {
  if (!file.endsWith(".ttf")) continue;
  const stack = path.basename(file, ".ttf");
  const font = fs.readFileSync(path.join("ttf", file));
  const dir = path.join("out", stack);
  fs.mkdirSync(dir, { recursive: true });
  for (const start of starts) {
    const end = start + 255;
    const data = await new Promise((resolve, reject) =>
      fontnik.range({ font, start, end }, (err, buf) => (err ? reject(err) : resolve(buf))),
    );
    fs.writeFileSync(path.join(dir, `${start}-${end}.pbf`), data);
    console.log(stack, `${start}-${end}`, data.length);
  }
}
