import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { pairedStatistics } from '../bots/paired-statistics.mjs';
import { analyzeDevelopment } from './curriculum-analysis.mjs';

export const REPLICATION_SCENARIOS = {
  team: [1024, 'match', 'team', null],
  mixed: [512, 'match', 'mixed', null],
  duo: [512, 'match', 'duo', null],
  small: [256, 'round', 'team', 'small'],
  large: [256, 'round', 'team', 'large'],
};
export const REPLICATION_BOOTSTRAP = {
  resamples: 10000,
  seed: 20261131,
  confidence: 0.9875,
};
const read = (path) => JSON.parse(readFileSync(path));
const hash = (path) =>
  createHash('sha256').update(readFileSync(path)).digest('hex');

export function replicationIndices(report) {
  for (const name of Object.keys(REPLICATION_SCENARIOS)) {
    const candidates = report.scenarios[name].candidates;
    assert.equal(candidates.length, 20);
    candidates.forEach((row, index) => {
      assert.equal(row.index, index);
      assert.ok(Number.isFinite(row.statistics.meanMargin));
      assert.ok(
        Number.isFinite(row.statistics.positiveMarginRate) &&
          row.statistics.positiveMarginRate >= 0 &&
          row.statistics.positiveMarginRate <= 1,
      );
    });
  }
  const team = report.scenarios.team.candidates;
  const eligible = team
    .slice(0, 16)
    .filter(
      (row, index) =>
        row.statistics.meanMargin > team[16].statistics.meanMargin &&
        ['mixed', 'duo'].every(
          (name) =>
            report.scenarios[name].candidates[index].statistics
              .positiveMarginRate >= 0.5,
        ),
    );
  eligible.sort(
    (a, b) =>
      b.statistics.meanMargin - a.statistics.meanMargin || a.index - b.index,
  );
  return [16, 17, 18, 19, ...eligible.slice(0, 1).map((row) => row.index)];
}

export function replicationDecision(scenarios, indices) {
  const eligible = indices.flatMap((sourceIndex, index) => {
    if (index === 0) return [];
    const team = scenarios.team[index];
    const passes =
      team.change.margin.interval[0] > 0 &&
      ['mixed', 'duo'].every((name) => {
        const row = scenarios[name][index];
        return (
          row.winRate >= 0.5 &&
          row.change.winRate.interval[0] >= (name === 'mixed' ? -0.03 : -0.05)
        );
      });
    return passes ? [{ index, sourceIndex, margin: team.meanMargin }] : [];
  });
  eligible.sort((a, b) => b.margin - a.margin || a.sourceIndex - b.sourceIndex);
  return {
    selectedIndex: eligible[0]?.index ?? 0,
    selectedExpandedIndex: eligible[0]?.sourceIndex ?? 16,
    eligibleChallengers: eligible.map((row) => row.sourceIndex),
    releaseAuthorized: false,
  };
}

export function analyzeReplication(root, runtime) {
  const manifestPath = resolve(root, 'manifest.json');
  const manifest = read(manifestPath);
  const status = read(resolve(root, 'status.json'));
  assert.equal(status.status, 'complete', 'Incomplete replication');
  assert.deepEqual(manifest.scenarios, REPLICATION_SCENARIOS);
  assert.deepEqual(manifest.bootstrap, REPLICATION_BOOTSTRAP);
  assert.equal(manifest.namespace, 'day-development-replication-20261129-v1');
  for (const [name, expected] of Object.entries(manifest.sources))
    assert.equal(hash(resolve(runtime, name)), expected, 'Runtime changed');
  for (const [path, expected] of Object.entries(manifest.artifacts))
    assert.equal(hash(path), expected, 'Input artifact changed');
  for (const path of [
    manifest.selectionReport,
    manifest.expandedManifest,
    ...manifest.models.map((model) => model.path),
  ])
    assert.equal(
      manifest.artifacts[path],
      hash(path),
      'Required input is not pinned',
    );
  const sourceReport = read(manifest.selectionReport);
  const prior = read(manifest.expandedManifest);
  assert.equal(
    sourceReport.sourceManifestSHA256,
    hash(manifest.expandedManifest),
  );
  const indices = replicationIndices(sourceReport);
  assert.deepEqual(manifest.sourceIndices, indices);
  assert.deepEqual(
    manifest.models,
    indices.map((index) => prior.models[index]),
  );
  assert.equal(status.completed.length, indices.length * 5);
  assert.equal(
    new Set(status.completed.map((row) => `${row.scenario}:${row.model}`)).size,
    status.completed.length,
  );
  const statistics = (values) =>
    pairedStatistics(values, REPLICATION_BOOTSTRAP);
  const scenarios = {};
  for (const [name, [count, mode]] of Object.entries(REPLICATION_SCENARIOS)) {
    const batches = manifest.models.map((model, index) => {
      const data = read(resolve(root, `${name}-${index}.json`));
      assert.deepEqual(data.model, model);
      assert.equal(data.mode, mode);
      assert.deepEqual(
        data.pairs.map((p) => p.pair),
        Array.from({ length: count }, (_, i) => i),
      );
      const chunks = [];
      for (let start = 0; start < count; start += 128)
        chunks.push(
          ...read(
            resolve(
              root,
              `${name}-${index}-${String(start).padStart(4, '0')}.json`,
            ),
          ).pairs,
        );
      assert.deepEqual(data.pairs, chunks, 'Chunk/aggregate mismatch');
      const values = data.pairs.map((pair) => {
        assert.equal(pair.results.length, 2);
        return pair.results.map((result, side) => {
          assert.ok(Number.isFinite(result.margin));
          assert.equal(
            result.win,
            result.margin > 0 ? 1 : result.margin < 0 ? 0 : 0.5,
          );
          assert.ok(Number.isSafeInteger(result.rounds) && result.rounds > 0);
          assert.ok(Number.isSafeInteger(result.moves) && result.moves > 0);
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
      const flat = data.pairs.flatMap((pair) => pair.results);
      const mean = (key) =>
        flat.reduce((sum, row) => sum + row[key], 0) / flat.length;
      const report = {
        meanMargin: mean('margin'),
        winRate: mean('win'),
        pairs: count,
        rounds: flat.reduce((sum, row) => sum + row.rounds, 0),
        moves: flat.reduce((sum, row) => sum + row.moves, 0),
      };
      assert.deepEqual(data.report, report);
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
      const delta = (transform) =>
        statistics(
          values.map((pair, i) =>
            pair.map(
              (v, side) => transform(v) - transform(batches[0][i][side]),
            ),
          ),
        );
      const margin = delta((v) => v),
        win = delta((v) => Number(v > 0));
      return {
        sourceIndex: indices[index],
        pairs: count,
        unit: mode === 'match' ? 'full-match' : 'forced-call-round',
        meanMargin: own.meanMargin,
        marginInterval: own.meanMarginInterval,
        ...(mode === 'match'
          ? {
              winRate: own.gameWinRate,
              winRateInterval: own.gameWinRateInterval,
            }
          : {
              positiveMarginRate: own.gameWinRate,
              positiveMarginRateInterval: own.gameWinRateInterval,
            }),
        change: {
          margin: {
            mean: margin.meanMargin,
            interval: margin.meanMarginInterval,
          },
          [mode === 'match' ? 'winRate' : 'positiveMarginRate']: {
            mean: win.meanMargin,
            interval: win.meanMarginInterval,
          },
        },
      };
    });
  }
  return {
    purpose:
      'Independent DEVELOPMENT replication; final confirmation still required',
    sourceManifestSHA256: hash(manifestPath),
    analysisSourceSHA256: hash(new URL(import.meta.url)),
    bootstrap: REPLICATION_BOOTSTRAP,
    scenarios,
    decision: replicationDecision(scenarios, indices),
    limits: [
      'Exact selected policies and evaluation deals only; not training-seed or human performance uncertainty',
      'Forced call diagnostics are rounds, not match wins; no tuning or deployment authorization',
    ],
  };
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  const select = process.argv[2] === '--select';
  const [root, runtime, out] = process.argv.slice(select ? 3 : 2);
  assert.ok(root && runtime && out);
  const report = select
    ? analyzeDevelopment(root, runtime, {}, 'expanded')
    : analyzeReplication(root, runtime);
  if (select) report.replicationIndices = replicationIndices(report);
  writeFileSync(out, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
}
