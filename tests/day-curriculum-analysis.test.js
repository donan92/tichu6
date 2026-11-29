import test from 'node:test';
import assert from 'node:assert/strict';
import {
  mkdtempSync,
  mkdirSync,
  readFileSync,
  writeFileSync,
  rmSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import {
  analyzeCurriculum,
  analyzeResidual,
  analyzeParent,
  analyzeCalibration,
  analyzeTeacher,
  analyzeDevelopment,
} from '../research/day-program/curriculum-analysis.mjs';

const sha = (raw) => createHash('sha256').update(raw).digest('hex');
function fixture(kind = 'curriculum') {
  const root = mkdtempSync(resolve(tmpdir(), 'tichu-curriculum-analysis-'));
  const runtime = resolve(root, 'runtime');
  mkdirSync(runtime);
  writeFileSync(resolve(runtime, 'source.js'), 'source');
  const artifact = resolve(root, 'input.json');
  writeFileSync(artifact, '{}');
  const write = (name, value) =>
    writeFileSync(resolve(root, name), JSON.stringify(value));
  const models = [],
    provenance = [];
  if (kind === 'expanded') {
    const parent = {
      kind: 'neural',
      path: '/private/natural.json',
      parameters: [1, 2],
      threshold: 10,
    };
    for (const [rateIndex, rate] of [0.000003, 0.00003].entries())
      for (const anchor of [0, 1])
        for (const seed of [202611305, 202611306])
          for (const epoch of [1, 2]) {
            models.push({
              ...parent,
              path: `/private/r${rateIndex}-a${anchor}-${seed}-${epoch}.json`,
            });
            provenance.push({
              rateIndex,
              rate,
              anchor,
              seed,
              epoch,
              threshold: 10,
              engineering: false,
            });
          }
    models.push(
      parent,
      { ...parent, path: '/private/warm4.json' },
      { ...parent, path: '/private/warm10.json' },
      { ...parent, declarations: { large: 3.5, small: 7 } },
    );
    provenance.push(
      { kind: 'retained-natural', scaleIndex: 16 },
      { kind: 'retained-warm', teacherIndex: 4 },
      { kind: 'retained-warm', teacherIndex: 10 },
      { kind: 'retained-calibration', calibrationIndex: 1 },
    );
  } else if (kind === 'teacher') {
    for (const anchor of [0, 1, 4])
      for (const seed of [202611303, 202611304])
        for (const epoch of [1, 2, 4]) {
          models.push({
            kind: 'neural',
            path: `/private/a${anchor}-${seed}-${epoch}.json`,
            parameters: [1, 2],
            threshold: 10,
          });
          provenance.push({ anchor, seed, epoch, threshold: 10 });
        }
    models.push({
      kind: 'neural',
      path: '/private/natural.json',
      parameters: [1, 2],
      threshold: 10,
    });
    provenance.push({ kind: 'retained-natural', scaleIndex: 16 });
  } else if (kind === 'calibration') {
    for (const large of [3.5, 5.5, 7.5])
      for (const small of [5, 7, 9]) {
        const declarations = { large, small };
        models.push({
          kind: 'neural',
          path: '/private/natural.json',
          parameters: [1, 2],
          threshold: 10,
          declarations,
        });
        provenance.push({ declarations, scaleIndex: 16 });
      }
  } else if (kind !== 'curriculum') {
    const residual = kind === 'residual';
    for (const seed of residual
      ? [202611299, 202611300]
      : [202611301, 202611302])
      for (const epoch of residual ? [1, 2, 4, 8] : [1, 2, 4])
        for (const threshold of residual ? [20, 40] : [10, 20]) {
          models.push({
            kind: residual ? 'residual' : 'neural',
            path: `/private/${seed}-${epoch}.json`,
            ...(residual ? { parentPath: '/private/natural.json' } : {}),
            parameters: [1, 2],
            threshold,
          });
          provenance.push({ seed, epoch, threshold });
        }
    models.push({
      kind: 'neural',
      path: '/private/natural.json',
      parameters: [1, 2],
      threshold: 10,
    });
    provenance.push({ kind: 'retained-natural', scaleIndex: 16 });
  } else {
    for (const arm of ['control', 'replay'])
      for (const seed of [202611297, 202611298])
        for (const epoch of [1, 2, 4])
          for (const threshold of [10, 20]) {
            models.push({
              kind: 'neural',
              path: `/private/${arm}-${seed}-${epoch}.json`,
              threshold,
            });
            provenance.push({ arm, seed, epoch, threshold });
          }
    models.push(
      { kind: 'neural', path: '/private/natural.json' },
      { kind: 'neural', path: '/private/early.json' },
      [1, 2, 3],
    );
    provenance.push({ scaleIndex: 16 }, { scaleIndex: 22 }, { scaleIndex: 1 });
  }
  const scenarios =
    kind === 'calibration'
      ? {
          team: [512, 'match', 'team', null],
          mixed: [256, 'match', 'mixed', null],
          duo: [256, 'match', 'duo', null],
        }
      : {
          team: [256, 'match', 'team', null],
          mixed: [128, 'match', 'mixed', null],
          duo: [128, 'match', 'duo', null],
          small: [128, 'round', 'team', 'small'],
          large: [128, 'round', 'team', 'large'],
        };
  const status = { status: 'complete', completed: [] };
  for (const [name, [count, mode]] of Object.entries(scenarios))
    for (let index = 0; index < models.length; index++) {
      const replay =
        kind !== 'curriculum'
          ? index < models.length - 1
          : index >= 12 && index < 24;
      const margins =
        mode === 'match'
          ? replay
            ? [20, -5]
            : [10, -10]
          : replay
            ? [10, 0]
            : [0, -10];
      const pairs = Array.from({ length: count }, (_, pair) => ({
        pair,
        results: margins.map((margin, side) => ({
          margin,
          win: margin > 0 ? 1 : margin < 0 ? 0 : 0.5,
          rounds: mode === 'match' ? 4 : 1,
          moves: 10,
          ...(kind === 'calibration'
            ? {
                calls: Object.fromEntries(
                  ['candidate', 'teammate', 'opponent'].map((role) => [
                    role,
                    {
                      small: {
                        count: role === 'candidate' ? 1 : 0,
                        successful: role === 'candidate' ? 1 : 0,
                        points: role === 'candidate' ? 100 : 0,
                      },
                      large: { count: 0, successful: 0, points: 0 },
                    },
                  ]),
                ),
              }
            : {}),
          ...(mode === 'round'
            ? {
                declaration: {
                  kind: name,
                  seat: pair % 6,
                  callerOnCandidateTeam: pair % 2 === side,
                  successful: false,
                },
              }
            : {}),
        })),
      }));
      const report = {
        meanMargin: (margins[0] + margins[1]) / 2,
        winRate: pairs[0].results.reduce((s, r) => s + r.win, 0) / 2,
        pairs: count,
        rounds: count * 2 * (mode === 'match' ? 4 : 1),
        moves: count * 20,
      };
      write(`${name}-${index}.json`, {
        mode,
        model: models[index],
        report,
        pairs,
      });
      for (let start = 0; start < count; start += 128)
        write(`${name}-${index}-${String(start).padStart(4, '0')}.json`, {
          pairs: pairs.slice(start, start + 128),
        });
      status.completed.push({ scenario: name, model: index, mode, ...report });
    }
  write('manifest.json', {
    ...(kind === 'calibration' ? { trackCalls: true } : {}),
    models,
    provenance,
    scenarios,
    sources: { 'source.js': sha('source') },
    artifacts: { [artifact]: sha('{}') },
  });
  write('status.json', status);
  return { root, runtime, write };
}

test('natural-call analysis validates all nine fixed policies and declaration accounting', () => {
  const f = fixture('calibration');
  try {
    const analyze = () =>
      analyzeCalibration(f.root, f.runtime, { resamples: 100 });
    const report = analyze();
    assert.equal(Object.keys(report.scenarios).length, 3);
    for (const [name, scenario] of Object.entries(report.scenarios)) {
      assert.equal(scenario.candidates.length, 9);
      assert.equal(scenario.candidates[0].comparisons[0].referenceIndex, 4);
      assert.equal(
        scenario.candidates[0].calls.candidate.small.count,
        name === 'team' ? 1024 : 512,
      );
    }
    assert.ok(!JSON.stringify(report).includes('/private/'));
    const path = resolve(f.root, 'manifest.json'),
      raw = readFileSync(path),
      data = JSON.parse(raw);
    data.models[0].declarations.large = 5.5;
    writeFileSync(path, JSON.stringify(data));
    assert.throws(analyze);
    writeFileSync(path, raw);
    for (const name of ['team-0.json', 'team-0-0000.json']) {
      const p = resolve(f.root, name),
        value = JSON.parse(readFileSync(p));
      value.pairs[0].results[0].calls.candidate.small.points = -100;
      writeFileSync(p, JSON.stringify(value));
    }
    assert.throws(analyze);
  } finally {
    rmSync(f.root, { recursive: true, force: true });
  }
});

test('teacher analysis retains matched zero-anchor controls and the original parent', () => {
  const f = fixture('teacher');
  try {
    const report = analyzeTeacher(f.root, f.runtime, { resamples: 100 });
    for (const scenario of Object.values(report.scenarios)) {
      assert.equal(scenario.candidates.length, 19);
      for (let index = 0; index < 18; index++) {
        const comparisons = scenario.candidates[index].comparisons;
        assert.deepEqual(
          comparisons.map((x) => x.referenceIndex),
          [18, index % 6],
        );
        assert.equal(comparisons[1].matchedZeroAnchor, true);
      }
      assert.equal(scenario.candidates[18].comparisons.length, 1);
    }
    const path = resolve(f.root, 'manifest.json'),
      data = JSON.parse(readFileSync(path));
    data.provenance[6].anchor = 4;
    writeFileSync(path, JSON.stringify(data));
    assert.throws(() => analyzeTeacher(f.root, f.runtime, { resamples: 100 }));
  } finally {
    rmSync(f.root, { recursive: true, force: true });
  }
});

test('curriculum analysis preserves matched controls, round ties and all five units', () => {
  const f = fixture();
  try {
    const report = analyzeCurriculum(f.root, f.runtime, { resamples: 100 });
    assert.equal(Object.keys(report.scenarios).length, 5);
    const team = report.scenarios.team.candidates[12];
    const matched = team.comparisons.find((x) => x.matchedOtherArm);
    assert.equal(matched.referenceIndex, 0);
    assert.equal(matched.meanMarginChange, 7.5);
    assert.deepEqual(matched.marginChange95, [7.5, 7.5]);
    assert.equal(matched.positiveMarginRateChange, 0);
    const stress = report.scenarios.large;
    assert.equal(stress.unit, 'forced-declaration-round');
    assert.equal(stress.candidates[0].statistics.tied, 128);
    assert.equal(stress.candidates[0].statistics.positiveMarginRate, 0);
    assert.equal(stress.candidates[12].statistics.positiveMarginRate, 0.5);
    assert.equal(
      stress.candidates[12].comparisons.find((x) => x.matchedOtherArm)
        .meanMarginChange,
      10,
    );
    assert.ok(!JSON.stringify(report).includes('/private/'));
  } finally {
    rmSync(f.root, { recursive: true, force: true });
  }
});

test('stronger-parent analysis preserves all thirteen candidates and rejects wrong identity', () => {
  const f = fixture('parent');
  try {
    const report = analyzeParent(f.root, f.runtime, { resamples: 100 });
    for (const scenario of Object.values(report.scenarios)) {
      assert.equal(scenario.candidates.length, 13);
      for (const candidate of scenario.candidates) {
        assert.equal(candidate.comparisons.length, 1);
        assert.equal(candidate.comparisons[0].referenceIndex, 12);
        assert.equal(candidate.comparisons[0].matchedOtherArm, false);
      }
    }
    assert.equal(
      report.scenarios.team.candidates[0].comparisons[0].meanMarginChange,
      7.5,
    );
    assert.ok(!JSON.stringify(report).includes('/private/'));
    const file = resolve(f.root, 'manifest.json'),
      data = JSON.parse(readFileSync(file));
    data.provenance[0].seed = 202611299;
    writeFileSync(file, JSON.stringify(data));
    assert.throws(() => analyzeParent(f.root, f.runtime, { resamples: 100 }));
  } finally {
    rmSync(f.root, { recursive: true, force: true });
  }
});

test('incomplete, reordered, inconsistent and modified curriculum evidence is rejected', () => {
  const f = fixture();
  const analyze = () =>
    analyzeCurriculum(f.root, f.runtime, { resamples: 100 });
  const change = (name, mutate) => {
    const path = resolve(f.root, name),
      before = readFileSync(path);
    const data = JSON.parse(before);
    mutate(data);
    writeFileSync(path, JSON.stringify(data));
    try {
      assert.throws(analyze);
    } finally {
      writeFileSync(path, before);
    }
  };
  try {
    change('status.json', (x) => {
      x.status = 'running';
    });
    change('status.json', (x) => {
      x.completed[1] = x.completed[0];
    });
    change('manifest.json', (x) => {
      x.provenance[12].arm = 'control';
    });
    change('team-0.json', (x) => {
      x.pairs[0].pair = 999;
    });
    change('team-0-0000.json', (x) => {
      x.pairs[0].results[0].margin = 999;
    });
    change('team-0.json', (x) => {
      x.report.meanMargin = 999;
    });
    writeFileSync(resolve(f.runtime, 'source.js'), 'changed');
    assert.throws(analyze, /Runtime changed/);
    writeFileSync(resolve(f.runtime, 'source.js'), 'source');
    writeFileSync(resolve(f.root, 'input.json'), '{"changed":true}');
    assert.throws(analyze, /Input artifact changed/);
  } finally {
    rmSync(f.root, { recursive: true, force: true });
  }
});

test('residual analysis uses all seventeen policies and parent reference without arm aliases', () => {
  const f = fixture('residual');
  try {
    const report = analyzeResidual(f.root, f.runtime, { resamples: 100 });
    for (const scenario of Object.values(report.scenarios)) {
      assert.equal(scenario.candidates.length, 17);
      for (const candidate of scenario.candidates) {
        assert.equal(candidate.comparisons.length, 1);
        assert.equal(candidate.comparisons[0].referenceIndex, 16);
        assert.equal(candidate.comparisons[0].matchedOtherArm, false);
      }
    }
    assert.equal(
      report.scenarios.team.candidates[0].comparisons[0].meanMarginChange,
      7.5,
    );
    assert.ok(!JSON.stringify(report).includes('/private/'));
    const file = resolve(f.root, 'manifest.json'),
      data = JSON.parse(readFileSync(file));
    data.models[0].parentPath = '/private/different.json';
    writeFileSync(file, JSON.stringify(data));
    assert.throws(() => analyzeResidual(f.root, f.runtime, { resamples: 100 }));
  } finally {
    rmSync(f.root, { recursive: true, force: true });
  }
});

test('expanded analysis requires all twenty policies and matches the same rate/seed/epoch zero anchor', () => {
  const f = fixture('expanded');
  try {
    const run = () =>
      analyzeDevelopment(f.root, f.runtime, { resamples: 100 }, 'expanded');
    const report = run();
    for (const scenario of Object.values(report.scenarios)) {
      assert.equal(scenario.candidates.length, 20);
      for (const candidate of scenario.candidates) {
        assert.equal(candidate.comparisons[0].referenceIndex, 16);
        const matched = candidate.comparisons.find((c) => c.matchedZeroAnchor);
        if (candidate.index < 16)
          assert.equal(
            matched.referenceIndex,
            Math.floor(candidate.index / 8) * 8 + (candidate.index % 4),
          );
        else assert.equal(matched, undefined);
      }
    }
    const path = resolve(f.root, 'manifest.json'),
      raw = readFileSync(path);
    for (const mutate of [
      (m) => {
        m.provenance[8].rate = 0.000003;
      },
      (m) => {
        m.provenance[0].engineering = true;
      },
      (m) => {
        m.models[19].declarations.large = 5.5;
      },
      (m) => {
        m.models[0].declarations = { large: 3.5, small: 7 };
      },
    ]) {
      const m = JSON.parse(raw);
      mutate(m);
      writeFileSync(path, JSON.stringify(m));
      assert.throws(run);
    }
  } finally {
    rmSync(f.root, { recursive: true, force: true });
  }
});
