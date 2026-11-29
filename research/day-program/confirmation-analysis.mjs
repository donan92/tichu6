import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { pairedStatistics } from '../bots/paired-statistics.mjs';
import { BASELINE } from './policy.js';

const BOOTSTRAP = { resamples: 10000, seed: 20261130, confidence: 0.975 };
const COUNTS = { team: 4096, mixed: 1024, duo: 512, legacy: 512 };
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');

export function assessCandidate({ team, mixed, duo, legacyDifference }) {
  for (const result of [team, mixed, duo]) {
    assert.ok(
      Number.isFinite(result.gameWinRate) &&
        result.gameWinRate >= 0 &&
        result.gameWinRate <= 1,
    );
    assert.ok(Number.isFinite(result.meanMargin));
    for (const key of ['gameWinRateInterval', 'meanMarginInterval']) {
      assert.equal(result[key]?.length, 2);
      assert.ok(result[key].every(Number.isFinite));
      assert.ok(result[key][0] <= result[key][1]);
    }
    assert.ok(
      result.gameWinRateInterval[0] >= 0 && result.gameWinRateInterval[1] <= 1,
    );
  }
  assert.ok(Number.isFinite(legacyDifference.mean));
  assert.equal(legacyDifference.interval?.length, 2);
  assert.ok(legacyDifference.interval.every(Number.isFinite));
  assert.ok(legacyDifference.interval[0] <= legacyDifference.interval[1]);
  const gates = {
    primary:
      team.gameWinRateInterval[0] > 0.5 && team.meanMarginInterval[0] > 0,
    mixed: mixed.gameWinRate >= 0.5 && mixed.gameWinRateInterval[0] >= 0.45,
    duo: duo.gameWinRate >= 0.5 && duo.gameWinRateInterval[0] >= 0.45,
    legacy:
      legacyDifference.mean >= -0.02 && legacyDifference.interval[0] >= -0.05,
  };
  return {
    gates,
    statisticallyEligible: Object.values(gates).every(Boolean),
    releaseAuthorized: false,
  };
}

export function directWinner(statistics) {
  for (const key of ['gameWinRateInterval', 'meanMarginInterval']) {
    assert.equal(statistics[key]?.length, 2);
    assert.ok(statistics[key].every(Number.isFinite));
    assert.ok(statistics[key][0] <= statistics[key][1]);
  }
  assert.ok(
    statistics.gameWinRateInterval[0] >= 0 &&
      statistics.gameWinRateInterval[1] <= 1,
  );
  if (
    statistics.gameWinRateInterval[0] > 0.5 &&
    statistics.meanMarginInterval[0] > 0
  )
    return 0;
  if (
    statistics.gameWinRateInterval[1] < 0.5 &&
    statistics.meanMarginInterval[1] < 0
  )
    return 1;
  return null;
}

export function analyzeConfirmation(root) {
  const read = (name) => JSON.parse(readFileSync(resolve(root, name), 'utf8'));
  const manifest = read('manifest.json');
  const status = read('status.json');
  assert.equal(
    status.status,
    'complete',
    'Do not analyze partial final results',
  );
  assert.deepEqual(manifest.bootstrap, BOOTSTRAP);
  const finalists = manifest.config.finalists;
  assert.ok(finalists.length >= 1 && finalists.length <= 2);
  for (const [path, expected] of Object.entries(manifest.artifacts))
    assert.equal(hash(path), expected, 'Frozen final artifact changed');
  for (const [path, expected] of Object.entries(manifest.sources))
    assert.equal(
      hash(resolve(manifest.runtime, path)),
      expected,
      'Frozen runtime changed',
    );
  const manifestHash = hash(resolve(root, 'manifest.json'));
  const journal = read('chunks.json');
  assert.equal(journal.manifestSHA256, manifestHash);
  const expectedNames = finalists.flatMap((_, index) =>
    Object.keys(COUNTS).map((name) => `${name}-${index}`),
  );
  expectedNames.push('legacy-reference');
  if (finalists.length === 2) expectedNames.push('direct');
  assert.deepEqual(status.completed, expectedNames);
  assert.deepEqual(
    manifest.tasks.map((task) => task.name),
    expectedNames,
  );
  const rowsByName = new Map();
  for (const task of manifest.tasks) {
    const type = task.name.split('-')[0];
    assert.equal(task.pairs, type === 'direct' ? 1024 : COUNTS[type]);
    assert.equal(
      task.request.namespace,
      `day-final-confirmation-20261130:${type}`,
    );
    const model =
      task.name === 'legacy-reference'
        ? BASELINE
        : task.name === 'direct'
          ? finalists[0].model
          : finalists[Number(task.name.split('-')[1])].model;
    assert.deepEqual(task.request, {
      namespace: `day-final-confirmation-20261130:${type}`,
      scenario: type === 'legacy' || type === 'direct' ? 'team' : type,
      models: [model],
      ...(type === 'legacy'
        ? { opponent: { kind: 'legacy' } }
        : type === 'direct'
          ? { opponent: finalists[1].model }
          : {}),
    });
    const data = read(`${task.name}.json`);
    assert.equal(data.manifestSHA256, manifestHash);
    const reconstructed = [];
    const expectedChunks = [];
    for (let start = 0; start < task.pairs; start += 128) {
      const file = `${task.name}-${String(start).padStart(4, '0')}.json`;
      expectedChunks.push(file);
      assert.equal(hash(resolve(root, file)), data.chunks[file]);
      assert.equal(data.chunks[file], journal.hashes[file]);
      const chunk = read(file);
      assert.equal(chunk.manifestSHA256, manifestHash);
      assert.deepEqual(chunk.request, {
        ...task.request,
        pairs: Math.min(128, task.pairs - start),
        pairStart: start,
        mode: 'match',
        fastHistory: true,
      });
      reconstructed.push(...chunk.pairs);
    }
    assert.deepEqual(Object.keys(data.chunks), expectedChunks);
    assert.deepEqual(data.pairs, reconstructed);
    assert.equal(data.pairs.length, task.pairs);
    const margins = data.pairs.map((pair, i) => {
      assert.equal(pair.pair, i);
      assert.equal(pair.results.length, 2);
      return pair.results.map((result) => {
        assert.ok(Number.isFinite(result.margin) && result.margin !== 0);
        assert.equal(result.win, Number(result.margin > 0));
        assert.ok(result.rounds >= 1 && result.rounds <= 80);
        return result.margin;
      });
    });
    rowsByName.set(task.name, margins);
  }
  const statistics = (name) =>
    pairedStatistics(rowsByName.get(name), BOOTSTRAP);
  const reference = rowsByName.get('legacy-reference');
  const reports = finalists.map((finalist, index) => {
    const legacy = rowsByName.get(`legacy-${index}`);
    const difference = (value) =>
      pairedStatistics(
        legacy.map((pair, i) =>
          pair.map((margin, side) => value(margin) - value(reference[i][side])),
        ),
        BOOTSTRAP,
      );
    const wins = difference((margin) => Number(margin > 0));
    const margins = difference((margin) => margin);
    const comparisons = {
      team: statistics(`team-${index}`),
      mixed: statistics(`mixed-${index}`),
      duo: statistics(`duo-${index}`),
      legacy: statistics(`legacy-${index}`),
      legacyDifference: {
        mean: wins.meanMargin,
        interval: wins.meanMarginInterval,
        meanMargin: margins.meanMargin,
        marginInterval: margins.meanMarginInterval,
      },
    };
    return { id: finalist.id, ...comparisons, ...assessCandidate(comparisons) };
  });
  const eligible = reports.flatMap((report, index) =>
    report.statisticallyEligible ? [index] : [],
  );
  const direct = finalists.length === 2 ? statistics('direct') : null;
  return {
    purpose:
      'Statistical confirmation only; Worker and release evidence still required',
    sourceManifestSHA256: manifestHash,
    bootstrap: BOOTSTRAP,
    reports,
    legacyReference: statistics('legacy-reference'),
    direct,
    statisticallyPreferred:
      eligible.length === 0
        ? 'incumbent'
        : eligible.length === 1
          ? finalists[eligible[0]].id
          : directWinner(direct) === null
            ? 'resource-tiebreak-required'
            : finalists[directWinner(direct)].id,
    releaseAuthorized: false,
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  const report = analyzeConfirmation(resolve(process.argv[2]));
  writeFileSync(process.argv[3], JSON.stringify(report, null, 2) + '\n', {
    flag: 'wx',
  });
}
