import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { basename, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

const hash = (raw) => createHash('sha256').update(raw).digest('hex');
const read = (path) => JSON.parse(readFileSync(path));
const scenarios = {
  team: [256, 'match', 'team', null],
  mixed: [128, 'match', 'mixed', null],
  duo: [128, 'match', 'duo', null],
  small: [128, 'round', 'team', 'small'],
  large: [128, 'round', 'team', 'large'],
};

export function analyzeDevelopment(
  root,
  runtime,
  bootstrap = {},
  kind = 'curriculum',
) {
  assert.ok(['curriculum', 'residual', 'parent'].includes(kind));
  const residual = kind === 'residual',
    parent = kind === 'parent',
    singleReference = residual || parent,
    count = residual ? 17 : parent ? 13 : 27;
  const manifestBytes = readFileSync(resolve(root, 'manifest.json'));
  const manifest = JSON.parse(manifestBytes);
  const status = read(resolve(root, 'status.json'));
  assert.equal(status.status, 'complete', 'Incomplete comparison');
  assert.deepEqual(manifest.scenarios, scenarios);
  assert.equal(manifest.models.length, count);
  assert.equal(manifest.provenance.length, count);
  assert.equal(status.completed.length, count * 5);
  assert.equal(
    new Set(status.completed.map((x) => `${x.scenario}:${x.model}`)).size,
    count * 5,
  );
  for (const [name, expected] of Object.entries(manifest.sources))
    assert.equal(
      hash(readFileSync(resolve(runtime, name))),
      expected,
      'Runtime changed',
    );
  for (const [path, expected] of Object.entries(manifest.artifacts))
    assert.equal(hash(readFileSync(path)), expected, 'Input artifact changed');
  let index = 0;
  if (singleReference) {
    for (const seed of residual
      ? [202611299, 202611300]
      : [202611301, 202611302])
      for (const epoch of residual ? [1, 2, 4, 8] : [1, 2, 4])
        for (const threshold of residual ? [20, 40] : [10, 20]) {
          const p = manifest.provenance[index],
            model = manifest.models[index];
          assert.deepEqual(
            [p.seed, p.epoch, p.threshold],
            [seed, epoch, threshold],
          );
          assert.equal(model.kind, residual ? 'residual' : 'neural');
          assert.equal(model.threshold, threshold);
          if (residual)
            assert.equal(model.parentPath, manifest.models[count - 1].path);
          else assert.equal(model.parentPath, undefined);
          assert.deepEqual(
            model.parameters,
            manifest.models[count - 1].parameters,
          );
          index++;
        }
    assert.equal(manifest.models[count - 1].kind, 'neural');
    assert.equal(manifest.models[count - 1].threshold, 10);
    assert.deepEqual(manifest.provenance[count - 1], {
      kind: 'retained-natural',
      scaleIndex: 16,
    });
  } else {
    for (const arm of ['control', 'replay'])
      for (const seed of [202611297, 202611298])
        for (const epoch of [1, 2, 4])
          for (const threshold of [10, 20]) {
            const p = manifest.provenance[index];
            assert.deepEqual(
              [p.arm, p.seed, p.epoch, p.threshold],
              [arm, seed, epoch, threshold],
            );
            assert.equal(manifest.models[index].threshold, threshold);
            index++;
          }
    assert.deepEqual(
      manifest.provenance.slice(24).map((p) => p.scaleIndex),
      [16, 22, 1],
    );
  }
  const statistics = (values) => pairedStatistics(values, bootstrap);
  const output = {
    purpose:
      'DEVELOPMENT ONLY; descriptive paired intervals do not adjust for checkpoint selection',
    sourceManifestSHA256: hash(manifestBytes),
    analysisSourceSHA256: hash(readFileSync(new URL(import.meta.url))),
    scenarios: {},
    limits: [
      'Normal scenarios are full matches against incumbent bots, not humans',
      'Small/Large diagnostics are forced-call rounds; positive margin is not a match win',
      residual
        ? 'Residual policies retain the same parent and are compared on paired decks'
        : parent
          ? 'Stronger-parent students are compared with the retained parent on paired decks'
          : 'Matched replay/control comparisons hold initial seed and natural minibatch order fixed',
      'No final confirmation population is used and no deployment decision is automatic',
    ],
  };
  for (const [name, [pairs, mode]] of Object.entries(scenarios)) {
    const batches = manifest.models.map((model, modelIndex) => {
      const data = read(resolve(root, `${name}-${modelIndex}.json`));
      assert.deepEqual(data.model, model);
      assert.equal(data.mode, mode);
      assert.deepEqual(
        data.pairs.map((p) => p.pair),
        Array.from({ length: pairs }, (_, i) => i),
      );
      const chunks = [];
      for (let start = 0; start < pairs; start += 128)
        chunks.push(
          ...read(
            resolve(
              root,
              `${name}-${modelIndex}-${String(start).padStart(4, '0')}.json`,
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
      const flat = data.pairs.flatMap((p) => p.results);
      const mean = (key) =>
        flat.reduce((sum, x) => sum + x[key], 0) / flat.length;
      const report = {
        meanMargin: mean('margin'),
        winRate: mean('win'),
        pairs,
        rounds: flat.reduce((sum, x) => sum + x.rounds, 0),
        moves: flat.reduce((sum, x) => sum + x.moves, 0),
      };
      assert.deepEqual(data.report, report);
      assert.deepEqual(
        status.completed.find(
          (x) => x.scenario === name && x.model === modelIndex,
        ),
        { scenario: name, model: modelIndex, mode, ...report },
      );
      return values;
    });
    output.scenarios[name] = {
      unit:
        mode === 'match' ? 'full-1000-point-match' : 'forced-declaration-round',
      candidates: batches.map((values, modelIndex) => {
        const stats = statistics(values);
        const references = singleReference
          ? [count - 1]
          : [
              24,
              25,
              26,
              ...(modelIndex < 24
                ? [modelIndex < 12 ? modelIndex + 12 : modelIndex - 12]
                : []),
            ];
        const comparisons = [...new Set(references)].map((referenceIndex) => {
          const delta = (transform) =>
            statistics(
              values.map((pair, i) =>
                pair.map(
                  (v, side) =>
                    transform(v) - transform(batches[referenceIndex][i][side]),
                ),
              ),
            );
          const margin = delta((v) => v),
            positive = delta((v) => Number(v > 0));
          return {
            referenceIndex,
            matchedOtherArm:
              !singleReference &&
              modelIndex < 24 &&
              referenceIndex < 24 &&
              Math.abs(modelIndex - referenceIndex) === 12,
            meanMarginChange: margin.meanMargin,
            marginChange95: margin.meanMargin95,
            positiveMarginRateChange: positive.meanMargin,
            positiveMarginRateChange95: positive.meanMargin95,
          };
        });
        const model = manifest.models[modelIndex];
        return {
          index: modelIndex,
          provenance: manifest.provenance[modelIndex],
          candidate: Array.isArray(model)
            ? { kind: 'compact', parameters: model }
            : {
                ...model,
                path: basename(model.path),
                ...(model.parentPath
                  ? { parentPath: basename(model.parentPath) }
                  : {}),
              },
          statistics: {
            pairs: stats.pairs,
            outcomes: stats.games,
            meanMargin: stats.meanMargin,
            meanMargin95: stats.meanMargin95,
            positiveMarginRate: stats.gameWinRate,
            positiveMarginRate95: stats.gameWinRate95,
            positive: stats.gameWins,
            tied: stats.gameTies,
            negative: stats.gameLosses,
            bootstrap: stats.bootstrap,
          },
          comparisons,
        };
      }),
    };
  }
  return output;
}

export const analyzeCurriculum = (root, runtime, bootstrap = {}) =>
  analyzeDevelopment(root, runtime, bootstrap, 'curriculum');
export const analyzeResidual = (root, runtime, bootstrap = {}) =>
  analyzeDevelopment(root, runtime, bootstrap, 'residual');
export const analyzeParent = (root, runtime, bootstrap = {}) =>
  analyzeDevelopment(root, runtime, bootstrap, 'parent');

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(resolve(process.argv[1])).href
) {
  const kind = process.argv[5] ?? 'curriculum';
  const output = analyzeDevelopment(
    resolve(process.argv[2]),
    resolve(process.argv[3]),
    {},
    kind,
  );
  writeFileSync(process.argv[4], JSON.stringify(output, null, 2) + '\n', {
    flag: 'wx',
  });
  console.log(
    JSON.stringify({
      output: process.argv[4],
      policies: output.scenarios.team.candidates.length,
      scenarios: 5,
    }),
  );
}
