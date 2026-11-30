import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

export function summarize(manifest, results) {
  const bootstrap = { resamples: 10000, seed: manifest.seed, confidence: 0.99 };
  const statistics = {};
  for (const name of ['team', 'mixed', 'duo']) {
    const count =
      name === 'team' ? manifest.pairs : Math.max(4, manifest.pairs / 4);
    const { candidate, reference } = results[name];
    for (const rows of [candidate, reference]) {
      assert.equal(rows.length, count);
      rows.forEach((pair, i) => {
        assert.equal(pair.pair, i);
        assert.equal(pair.results.length, 2);
        for (const result of pair.results) {
          assert.ok(Number.isFinite(result.margin) && result.margin !== 0);
          assert.equal(result.win, Number(result.margin > 0));
        }
      });
    }
    const margins = (rows) => rows.map((p) => p.results.map((r) => r.margin));
    const difference = candidate.map((p, i) =>
      p.results.map((r, j) => r.win - reference[i].results[j].win),
    );
    const delta = pairedStatistics(difference, bootstrap);
    statistics[name] = {
      candidate: pairedStatistics(margins(candidate), bootstrap),
      reference: pairedStatistics(margins(reference), bootstrap),
      winRateChange: delta.meanMargin,
      winRateChangeInterval: delta.meanMarginInterval,
    };
  }
  const eligible =
    manifest.profile === 'full' &&
    manifest.pairs >= 2048 &&
    statistics.team.candidate.gameWinRateInterval[0] > 0.5 &&
    statistics.team.candidate.meanMarginInterval[0] > 0 &&
    ['mixed', 'duo'].every(
      (k) =>
        statistics[k].winRateChange >= -0.02 &&
        statistics[k].winRateChangeInterval[0] >= -0.05,
    );
  return {
    statistics,
    eligibleForReview: eligible,
    deploymentAuthorized: false,
    comparison:
      'Candidate and frozen parent each face the parent team; mixed teammates remain the engine incumbent. Mixed gates use paired change, not an inappropriate 50% threshold.',
    scope:
      'One run, synthetic matchups. Repeated runs require a new confirmation before release.',
  };
}
if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  const root = resolve(process.argv[2]);
  const read = (name) => JSON.parse(readFileSync(resolve(root, name)));
  writeFileSync(
    resolve(root, 'report.json'),
    JSON.stringify(
      summarize(read('manifest.json'), read('evaluation.json')),
      null,
      2,
    ) + '\n',
    { flag: 'wx' },
  );
}
