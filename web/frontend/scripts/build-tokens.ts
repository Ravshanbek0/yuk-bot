// `npm run tokens`: writes src/design/tokens.css from src/design/tokens.ts.
// Run by Node directly (type stripping), so no build step and no extra dependency.

import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { renderTokensCss } from "../src/design/tokensCss.ts";

const target = fileURLToPath(new URL("../src/design/tokens.css", import.meta.url));
writeFileSync(target, renderTokensCss());
console.log(`wrote ${target}`);
