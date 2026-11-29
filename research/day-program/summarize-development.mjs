import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { basename, resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

const root = resolve(process.argv[2]);
const kind = process.argv[3];
assert.ok(['compact', 'neural'].includes(kind));
const read = (name) => JSON.parse(readFileSync(resolve(root, name), 'utf8'));
assert.equal(read('status.json').status, 'complete');
const manifest = read('manifest.json');
const output = {
  purpose: 'DEVELOPMENT ONLY; intervals do not adjust for checkpoint selection',
  sourceManifestSHA256: createHash('sha256')
    .update(readFileSync(resolve(root, 'manifest.json')))
    .digest('hex'),
  scenarios: {},
};
for (const scenario of ['team', 'mixed']) {
  let candidates, batches;
  if (kind === 'compact') {
    const data = read(`${scenario}.json`);
    candidates = data.candidates.map(
      ({ kind, seed, generation, parameters }) => ({
        kind,
        seed,
        generation,
        parameters,
      }),
    );
    batches = data.pairs;
  } else {
    candidates = manifest.models.map((model) =>
      Array.isArray(model)
        ? { kind: 'compact', parameters: model }
        : { ...model, path: basename(model.path) },
    );
    batches = candidates.map(
      (_, index) => read(`${scenario}-${index}.json`).pairs,
    );
  }
  const reference = batches[0];
  output.scenarios[scenario] = batches.map((pairs, index) => {
    assert.deepEqual(
      pairs.map((pair) => pair.pair),
      reference.map((pair) => pair.pair),
    );
    const margins = pairs.map((pair) =>
      pair.results.map((result) => result.margin),
    );
    assert.ok(
      margins.flat().every((margin) => margin !== 0),
      'Completed matches cannot tie',
    );
    const stats = pairedStatistics(margins);
    const difference = pairedStatistics(
      margins.map((pair, i) =>
        pair.map((margin, side) => margin - reference[i].results[side].margin),
      ),
    );
    const wins = pairedStatistics(
      margins.map((pair, i) =>
        pair.map(
          (margin, side) =>
            Number(margin > 0) - Number(reference[i].results[side].margin > 0),
        ),
      ),
    );
    return {
      candidate: candidates[index],
      statistics: stats,
      relativeToFirstCandidate: {
        meanMarginChange: difference.meanMargin,
        marginChange95: difference.meanMargin95,
        winRateChange: wins.meanMargin,
        winRateChange95: wins.meanMargin95,
      },
    };
  });
}
writeFileSync(process.argv[4], JSON.stringify(output, null, 2) + '\n', {
  flag: 'wx',
});
console.log(
  JSON.stringify({
    output: process.argv[4],
    policies: output.scenarios.team.length,
  }),
);
