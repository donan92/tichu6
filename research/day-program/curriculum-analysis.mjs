import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { basename, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { pairedStatistics } from '../bots/paired-statistics.mjs';

const hash = (raw) => createHash('sha256').update(raw).digest('hex');
const read = (path) => JSON.parse(readFileSync(path));
const standardScenarios = {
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
  assert.ok(
    [
      'curriculum',
      'residual',
      'parent',
      'calibration',
      'teacher',
      'expanded',
    ].includes(kind),
  );
  const residual = kind === 'residual',
    parent = kind === 'parent',
    calibration = kind === 'calibration',
    teacher = kind === 'teacher',
    expanded = kind === 'expanded',
    singleReference = residual || parent || calibration || teacher || expanded,
    count = expanded
      ? 20
      : residual
        ? 17
        : parent
          ? 13
          : calibration
            ? 9
            : teacher
              ? 19
              : 27,
    scenarios = calibration
      ? {
          team: [512, 'match', 'team', null],
          mixed: [256, 'match', 'mixed', null],
          duo: [256, 'match', 'duo', null],
        }
      : standardScenarios,
    cells = count * Object.keys(scenarios).length;
  const manifestBytes = readFileSync(resolve(root, 'manifest.json'));
  const manifest = JSON.parse(manifestBytes);
  const status = read(resolve(root, 'status.json'));
  assert.equal(status.status, 'complete', 'Incomplete comparison');
  assert.deepEqual(manifest.scenarios, scenarios);
  if (calibration) assert.equal(manifest.trackCalls, true);
  assert.equal(manifest.models.length, count);
  assert.equal(manifest.provenance.length, count);
  assert.equal(status.completed.length, cells);
  assert.equal(
    new Set(status.completed.map((x) => `${x.scenario}:${x.model}`)).size,
    cells,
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
  if (expanded) {
    const reference = manifest.models[16];
    assert.equal(reference.kind, 'neural');
    assert.equal(reference.threshold, 10);
    assert.equal(reference.declarations, undefined);
    for (const [rateIndex, rate] of [0.000003, 0.00003].entries())
      for (const anchor of [0, 1])
        for (const seed of [202611305, 202611306])
          for (const epoch of [1, 2]) {
            const p = manifest.provenance[index],
              model = manifest.models[index];
            assert.deepEqual(
              [
                p.rateIndex,
                p.rate,
                p.anchor,
                p.seed,
                p.epoch,
                p.threshold,
                p.engineering,
              ],
              [rateIndex, rate, anchor, seed, epoch, 10, false],
            );
            assert.equal(model.kind, 'neural');
            assert.equal(model.threshold, 10);
            assert.equal(model.declarations, undefined);
            assert.deepEqual(model.parameters, reference.parameters);
            index++;
          }
    assert.deepEqual(manifest.provenance.slice(16), [
      { kind: 'retained-natural', scaleIndex: 16 },
      { kind: 'retained-warm', teacherIndex: 4 },
      { kind: 'retained-warm', teacherIndex: 10 },
      { kind: 'retained-calibration', calibrationIndex: 1 },
    ]);
    for (const index of [17, 18]) {
      const model = manifest.models[index];
      assert.equal(model.kind, 'neural');
      assert.equal(model.threshold, 10);
      assert.equal(model.declarations, undefined);
      assert.deepEqual(model.parameters, reference.parameters);
      assert.notEqual(model.path, reference.path);
    }
    assert.deepEqual(manifest.models[19], {
      ...reference,
      declarations: { large: 3.5, small: 7 },
    });
  } else if (teacher) {
    const reference = manifest.models[18];
    assert.equal(reference.kind, 'neural');
    assert.equal(reference.threshold, 10);
    assert.deepEqual(manifest.provenance[18], {
      kind: 'retained-natural',
      scaleIndex: 16,
    });
    for (const anchor of [0, 1, 4])
      for (const seed of [202611303, 202611304])
        for (const epoch of [1, 2, 4]) {
          const p = manifest.provenance[index],
            model = manifest.models[index];
          assert.deepEqual(
            [p.anchor, p.seed, p.epoch, p.threshold],
            [anchor, seed, epoch, 10],
          );
          assert.equal(model.kind, 'neural');
          assert.equal(model.threshold, 10);
          assert.equal(model.declarations, undefined);
          assert.deepEqual(model.parameters, reference.parameters);
          index++;
        }
  } else if (calibration) {
    const reference = manifest.models[4];
    assert.equal(reference.kind, 'neural');
    assert.equal(reference.threshold, 10);
    for (const large of [3.5, 5.5, 7.5])
      for (const small of [5, 7, 9]) {
        const declarations = { large, small };
        assert.deepEqual(manifest.models[index], {
          ...reference,
          declarations,
        });
        assert.deepEqual(manifest.provenance[index], {
          declarations,
          scaleIndex: 16,
        });
        index++;
      }
  } else if (singleReference) {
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
      teacher || expanded
        ? 'Warm-start arms share initial weights and matched minibatch seeds; compare with zero-anchor controls'
        : calibration
          ? 'Natural call totals are descriptive; success rate alone is not team strength'
          : 'Small/Large diagnostics are forced-call rounds; positive margin is not a match win',
      expanded
        ? 'Tenfold independent outcome data; paired learning-rate and anchor controls, with fixed prior references'
        : calibration
          ? 'Natural declaration thresholds differ; weights and all other strategy stay fixed'
          : residual
            ? 'Residual policies retain the same parent and are compared on paired decks'
            : parent
              ? 'Stronger-parent students are compared with the retained parent on paired decks'
              : 'Matched replay/control comparisons hold initial seed and natural minibatch order fixed',
      'No final confirmation population is used and no deployment decision is automatic',
    ],
  };
  for (const [name, [pairs, mode]] of Object.entries(scenarios)) {
    const calls = [];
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
      if (calibration) calls.push(aggregateCalls(flat, name));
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
        const references = expanded
          ? [
              16,
              ...(modelIndex < 16
                ? [Math.floor(modelIndex / 8) * 8 + (modelIndex % 4)]
                : []),
            ]
          : teacher
            ? [18, ...(modelIndex < 18 ? [modelIndex % 6] : [])]
            : singleReference
              ? [calibration ? 4 : count - 1]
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
            ...(teacher || expanded
              ? {
                  matchedZeroAnchor: expanded
                    ? modelIndex < 16 &&
                      referenceIndex ===
                        Math.floor(modelIndex / 8) * 8 + (modelIndex % 4)
                    : modelIndex < 18 && referenceIndex === modelIndex % 6,
                }
              : {}),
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
          ...(calibration ? { calls: calls[modelIndex] } : {}),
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
export const analyzeCalibration = (root, runtime, bootstrap = {}) =>
  analyzeDevelopment(root, runtime, bootstrap, 'calibration');
export const analyzeTeacher = (root, runtime, bootstrap = {}) =>
  analyzeDevelopment(root, runtime, bootstrap, 'teacher');

function aggregateCalls(results, scenario) {
  const roles = ['candidate', 'teammate', 'opponent'];
  const kinds = ['small', 'large'];
  const total = Object.fromEntries(
    roles.map((role) => [
      role,
      Object.fromEntries(
        kinds.map((kind) => [kind, { count: 0, successful: 0, points: 0 }]),
      ),
    ]),
  );
  const candidates = scenario === 'team' ? 3 : scenario === 'mixed' ? 1 : 2;
  for (const result of results) {
    assert.deepEqual(Object.keys(result.calls).toSorted(), roles.toSorted());
    let successes = 0;
    for (const role of roles) {
      assert.deepEqual(
        Object.keys(result.calls[role]).toSorted(),
        kinds.toSorted(),
      );
      let count = 0;
      for (const kind of kinds) {
        const entry = result.calls[role][kind];
        assert.deepEqual(Object.keys(entry).toSorted(), [
          'count',
          'points',
          'successful',
        ]);
        assert.ok(Number.isSafeInteger(entry.count) && entry.count >= 0);
        assert.ok(
          Number.isSafeInteger(entry.successful) &&
            entry.successful >= 0 &&
            entry.successful <= entry.count,
        );
        assert.equal(
          entry.points,
          (2 * entry.successful - entry.count) * (kind === 'small' ? 100 : 200),
        );
        count += entry.count;
        successes += entry.successful;
        for (const key of Object.keys(entry))
          total[role][kind][key] += entry[key];
      }
      const seats =
        role === 'opponent'
          ? 3
          : role === 'candidate'
            ? candidates
            : 3 - candidates;
      assert.ok(count <= result.rounds * seats, 'Too many declarations');
    }
    assert.ok(successes <= result.rounds, 'Multiple first-outs in one round');
  }
  return total;
}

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
      scenarios: Object.keys(output.scenarios).length,
    }),
  );
}
