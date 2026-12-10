/* Replay recorded backend answers through the site's browser-side rules.
 *
 * The static site cannot call the API, so it carries the same rule in
 * site/quick-fit.js. This check fails if the two ever disagree: every case in
 * scripts/fixtures/quick_fit_parity.json was answered by the Python service.
 *
 *   node scripts/check_site_quick_fit.mjs
 */

import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..");
const require = createRequire(import.meta.url);

const QuickFit = require(path.join(root, "site", "quick-fit.js"));
const data = JSON.parse(readFileSync(path.join(root, "site", "data", "charts.json"), "utf8"));
const { cases } = JSON.parse(
  readFileSync(path.join(root, "scripts", "fixtures", "quick_fit_parity.json"), "utf8"),
);

let failures = 0;

for (const testCase of cases) {
  const actual = QuickFit.answer(data, {
    brand: testCase.brand,
    category: testCase.category,
    chest: testCase.chest,
    waist: testCase.waist,
    unit: testCase.unit,
  });
  const expected = testCase.expected;

  const problems = [];
  if (actual.matched !== expected.matched) {
    problems.push(`matched ${actual.matched} != ${expected.matched}`);
  } else if (expected.matched) {
    const best = actual.best || {};
    if (best.size !== expected.size) problems.push(`size ${best.size} != ${expected.size}`);
    if (best.fit !== expected.fit) problems.push(`fit ${best.fit} != ${expected.fit}`);
    if (best.garment_chest !== expected.garment_chest) {
      problems.push(`garment ${best.garment_chest} != ${expected.garment_chest}`);
    }
    if (best.room !== expected.room) problems.push(`room ${best.room} != ${expected.room}`);
    if (best.within_band !== expected.within_band) {
      problems.push(`within_band ${best.within_band} != ${expected.within_band}`);
    }
    const close = actual.close_call
      ? [actual.close_call.chest_size, actual.close_call.waist_size]
      : null;
    const expectedClose = expected.close_call;
    if (JSON.stringify(close) !== JSON.stringify(expectedClose)) {
      problems.push(`close_call ${JSON.stringify(close)} != ${JSON.stringify(expectedClose)}`);
    }
    const others = (actual.other_fits || []).map((entry) => [
      entry.fit,
      entry.size,
      entry.matched,
    ]);
    if (JSON.stringify(others) !== JSON.stringify(expected.other)) {
      problems.push(`other_fits ${JSON.stringify(others)} != ${JSON.stringify(expected.other)}`);
    }
  }

  if (problems.length) {
    failures += 1;
    if (failures <= 8) {
      console.error(
        `MISMATCH ${testCase.brand}/${testCase.category} chest=${testCase.chest} waist=${testCase.waist}`,
      );
      for (const problem of problems) console.error(`  ${problem}`);
    }
  }
}

if (failures) {
  console.error(`\n${failures} of ${cases.length} parity cases differ from the API answer.`);
  process.exit(1);
}

console.log(`Parity OK: ${cases.length} cases match the backend rule exactly.`);
