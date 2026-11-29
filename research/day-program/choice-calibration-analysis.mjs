import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

export const THRESHOLDS = [0, 5, 20, 40];
export const SCENARIOS = {
  screen: {
    team: [512, 'match', 'team', null],
    mixed: [256, 'match', 'mixed', null],
    duo: [256, 'match', 'duo', null],
    small: [128, 'round', 'team', 'small'],
    large: [128, 'round', 'team', 'large'],
  },
  replicate: {
    team: [4096, 'match', 'team', null],
    mixed: [1024, 'match', 'mixed', null],
    duo: [1024, 'match', 'duo', null],
    small: [256, 'round', 'team', 'small'],
    large: [256, 'round', 'team', 'large'],
  },
};
const read = (path) => JSON.parse(readFileSync(path));
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');

export function screenDecision(scenarios) {
  const eligible = scenarios.team
    .slice(2)
    .filter(
      (row, offset) =>
        row.meanMargin >
          Math.max(
            scenarios.team[0].meanMargin,
            scenarios.team[1].meanMargin,
          ) &&
        ['mixed', 'duo'].every(
          (name) => scenarios[name][offset + 2].winRate >= 0.5,
        ),
    );
  eligible.sort(
    (a, b) => b.meanMargin - a.meanMargin || a.threshold - b.threshold,
  );
  return {
    selectedThreshold: eligible[0]?.threshold ?? null,
    promoted: false,
    releaseAuthorized: false,
  };
}

export function replicationDecision(scenarios) {
  const candidate = scenarios.team[2];
  const passes =
    candidate.changes.every((row) => row.margin.interval[0] > 0) &&
    ['mixed', 'duo'].every(
      (name) =>
        scenarios[name][2].winRate >= 0.5 &&
        scenarios[name][2].changes[0].winRate.interval[0] >=
          (name === 'mixed' ? -0.03 : -0.05),
    );
  return {
    selectedThreshold: passes ? candidate.threshold : null,
    promoted: passes,
    releaseAuthorized: false,
  };
}

export function analyzeCalibration(root, runtime) {
  const manifestPath = resolve(root, 'manifest.json');
  const manifest = read(manifestPath),
    status = read(resolve(root, 'status.json'));
  const stage = manifest.stage;
  assert.ok(Object.hasOwn(SCENARIOS, stage));
  assert.equal(status.status, 'complete');
  assert.deepEqual(manifest.scenarios, SCENARIOS[stage]);
  assert.equal(
    manifest.namespace,
    `day-choice-calibration-${stage}-20261130-v1`,
  );
  const count = stage === 'screen' ? 6 : 3;
  assert.equal(manifest.models.length, count);
  assert.equal(status.completed.length, count * 5);
  assert.equal(
    new Set(status.completed.map((row) => `${row.scenario}:${row.model}`)).size,
    count * 5,
  );
  for (const [name, expected] of Object.entries(manifest.sources))
    assert.equal(hash(resolve(runtime, name)), expected, 'Runtime changed');
  for (const [path, expected] of Object.entries(manifest.artifacts))
    assert.equal(hash(path), expected, 'Artifact changed');
  const expandedPath = Object.keys(manifest.artifacts).find((path) =>
    path.endsWith('/expanded-learning/manifest.json'),
  );
  assert.ok(expandedPath);
  const original = read(expandedPath);
  const [parent, student] = manifest.models;
  assert.deepEqual(parent, original.models[16]);
  assert.deepEqual(student, original.models[9]);
  for (const model of manifest.models)
    assert.equal(manifest.artifacts[model.path], hash(model.path));
  let thresholds = THRESHOLDS;
  if (stage === 'replicate') {
    assert.ok(manifest.selectionReport);
    assert.equal(
      manifest.artifacts[manifest.selectionReport],
      hash(manifest.selectionReport),
    );
    const screen = read(manifest.selectionReport);
    assert.equal(screen.stage, 'screen');
    assert.deepEqual(screen.decision, screenDecision(screen.scenarios));
    assert.ok(THRESHOLDS.includes(screen.decision.selectedThreshold));
    thresholds = [screen.decision.selectedThreshold];
  } else assert.equal(manifest.selectionReport, null);
  assert.deepEqual(
    manifest.models.slice(2),
    thresholds.map((threshold) => ({ ...student, threshold })),
  );
  const bootstrap = {
    resamples: 10000,
    seed: stage === 'screen' ? 20261201 : 20261202,
    confidence: stage === 'screen' ? 0.95 : 0.99,
  };
  const statistics = (pairs) => pairedStatistics(pairs, bootstrap);
  const scenarios = {};
  for (const [name, [pairs, mode]] of Object.entries(SCENARIOS[stage])) {
    const batches = manifest.models.map((model, index) => {
      const cell = read(resolve(root, `${name}-${index}.json`));
      assert.deepEqual(cell.model, model);
      assert.equal(cell.mode, mode);
      assert.deepEqual(
        cell.pairs.map((pair) => pair.pair),
        Array.from({ length: pairs }, (_, i) => i),
      );
      const chunks = [];
      for (let start = 0; start < pairs; start += 128)
        chunks.push(
          ...read(
            resolve(
              root,
              `${name}-${index}-${String(start).padStart(4, '0')}.json`,
            ),
          ).pairs,
        );
      assert.deepEqual(cell.pairs, chunks);
      const values = cell.pairs.map((pair) => {
        assert.equal(pair.results.length, 2);
        return pair.results.map((result, side) => {
          assert.ok(Number.isFinite(result.margin));
          assert.equal(
            result.win,
            result.margin > 0 ? 1 : result.margin < 0 ? 0 : 0.5,
          );
          assert.ok(Number.isSafeInteger(result.moves) && result.moves > 0);
          assert.ok(Number.isSafeInteger(result.rounds) && result.rounds > 0);
          assert.match(result.traceSHA256, /^[a-f0-9]{64}$/);
          if (mode === 'match') assert.notEqual(result.margin, 0);
          else {
            assert.equal(result.rounds, 1);
            assert.equal(result.declaration.kind, name);
            assert.equal(result.declaration.seat, pair.pair % 6);
            assert.equal(
              result.declaration.callerOnCandidateTeam,
              pair.pair % 2 === side,
            );
            assert.equal(typeof result.declaration.successful, 'boolean');
          }
          return result.margin;
        });
      });
      const flat = cell.pairs.flatMap((pair) => pair.results);
      const sum = (key) => flat.reduce((total, row) => total + row[key], 0);
      const report = {
        meanMargin: sum('margin') / flat.length,
        winRate: sum('win') / flat.length,
        pairs,
        rounds: sum('rounds'),
        moves: sum('moves'),
      };
      assert.deepEqual(cell.report, report);
      assert.deepEqual(
        status.completed.find(
          (row) => row.scenario === name && row.model === index,
        ),
        { scenario: name, model: index, mode, ...report },
      );
      return values;
    });
    scenarios[name] = batches.map((values, index) => {
      const own = statistics(values);
      const changes = [0, 1].map((reference) => {
        const delta = (transform) =>
          statistics(
            values.map((pair, i) =>
              pair.map(
                (value, side) =>
                  transform(value) - transform(batches[reference][i][side]),
              ),
            ),
          );
        const margin = delta((v) => v),
          win = delta((v) => Number(v > 0));
        return {
          reference,
          margin: {
            mean: margin.meanMargin,
            interval: margin.meanMarginInterval,
          },
          [mode === 'match' ? 'winRate' : 'positiveMarginRate']: {
            mean: win.meanMargin,
            interval: win.meanMarginInterval,
          },
        };
      });
      return {
        index,
        threshold: manifest.models[index].threshold,
        pairs,
        unit: mode === 'match' ? 'full-match' : 'forced-call-round',
        meanMargin: own.meanMargin,
        marginInterval: own.meanMarginInterval,
        [mode === 'match' ? 'winRate' : 'positiveMarginRate']: own.gameWinRate,
        [mode === 'match' ? 'winRateInterval' : 'positiveMarginRateInterval']:
          own.gameWinRateInterval,
        changes,
      };
    });
  }
  return {
    purpose:
      'Separate DEVELOPMENT calibration; no final or deployment authorization',
    stage,
    sourceManifestSHA256: hash(manifestPath),
    analysisSourceSHA256: hash(new URL(import.meta.url)),
    bootstrap,
    scenarios,
    decision:
      stage === 'screen'
        ? screenDecision(scenarios)
        : replicationDecision(scenarios),
    limits: [
      'Whole mirrored pairs, selected policies and synthetic deals only',
      'Forced-call rates are round diagnostics; no human-performance claim',
    ],
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  assert.equal(process.argv.length, 5);
  const [root, runtime, output] = process.argv.slice(2);
  writeFileSync(
    output,
    JSON.stringify(
      analyzeCalibration(resolve(root), resolve(runtime)),
      null,
      2,
    ) + '\n',
    { flag: 'wx' },
  );
}
