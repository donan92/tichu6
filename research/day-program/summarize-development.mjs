import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { basename, resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

const root = resolve(process.argv[2]);
const kind = process.argv[3];
assert.ok(['compact', 'neural'].includes(kind));
const requestedReferences =
  process.argv[5]?.split(',').map((value) => {
    assert.match(value, /^\d+$/);
    return Number(value);
  }) ?? [];
const referenceIndices = [...new Set([0, ...requestedReferences])];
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
  assert.ok(
    referenceIndices.every(
      (i) => Number.isSafeInteger(i) && i < batches.length,
    ),
  );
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
    const relativeToCandidates = referenceIndices.map((candidateIndex) => {
      const comparison = batches[candidateIndex];
      assert.deepEqual(
        comparison.map((pair) => pair.pair),
        pairs.map((pair) => pair.pair),
      );
      const delta = (value) =>
        pairedStatistics(
          margins.map((pair, i) =>
            pair.map(
              (margin, side) =>
                value(margin) - value(comparison[i].results[side].margin),
            ),
          ),
        );
      const difference = delta((margin) => margin);
      const wins = delta((margin) => Number(margin > 0));
      return {
        candidateIndex,
        meanMarginChange: difference.meanMargin,
        marginChange95: difference.meanMargin95,
        winRateChange: wins.meanMargin,
        winRateChange95: wins.meanMargin95,
      };
    });
    const { candidateIndex: _referenceIndex, ...relativeToFirstCandidate } =
      relativeToCandidates[0];
    return {
      candidate: candidates[index],
      statistics: stats,
      relativeToFirstCandidate,
      ...(requestedReferences.length ? { relativeToCandidates } : {}),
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
