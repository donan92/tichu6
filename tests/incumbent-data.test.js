import test from 'node:test';
import assert from 'node:assert/strict';
import {
  canonicalIncumbentRows,
  generateIncumbentRound,
  incumbentBranch,
  incumbentDecision,
  incumbentPairIndices,
  sampleIncumbentRound,
} from '../research/torch/incumbent-data.mjs';

const choose = async (rows) => {
  const scores = rows.map((row) => -row[221]);
  return scores.indexOf(Math.max(...scores));
};
const config = {
  namespace: 'unit-incumbent-private',
  seed: 3,
  deadline: Infinity,
  maxSamples: 2,
};

test('canonical negatives are uniform unique rows, preserve raw argmax and flip independently', () => {
  const row = (n) => {
    const result = Array(223).fill(0);
    result[0] = n;
    return result;
  };
  const rows = [row(0), row(0), row(1), row(2)];
  assert.deepEqual(canonicalIncumbentRows(rows), {
    representatives: [0, 2, 3],
    mapping: [0, 0, 1, 2],
  });
  assert.deepEqual(incumbentPairIndices(rows, 1, 0.1, 0.1), {
    chosen: 1,
    other: 2,
    indices: [1, 2],
  });
  assert.deepEqual(incumbentPairIndices(rows, 1, 0.9, 0.9), {
    chosen: 1,
    other: 3,
    indices: [3, 1],
  });
  rows[1][222] = 1;
  assert.throws(() => canonicalIncumbentRows(rows), /derived features/);
  assert.throws(
    () => incumbentPairIndices([row(0), row(0)], 0, 0.1, 0.2),
    /distinct/,
  );
});

test('source replay is deterministic and features exclude other hidden card identities', async () => {
  const source = await sampleIncumbentRound(config, choose);
  const replay = await sampleIncumbentRound(config, choose);
  assert.deepEqual(replay, source);
  assert.equal(source.samples.length, 2);
  assert.ok(source.moves <= 2000);
  for (const sample of source.samples) {
    const before = incumbentDecision(
      sample.state,
      sample.seat,
      sample.history,
    ).rows;
    const changed = structuredClone(sample.state);
    changed.hands = changed.hands.map((hand, seat) =>
      seat === sample.seat
        ? hand
        : hand.map((_, i) => ({
            id: `hidden-${seat}-${i}`,
            rank: 14,
            suit: 3,
          })),
    );
    assert.deepEqual(
      incumbentDecision(changed, sample.seat, sample.history).rows,
      before,
    );
  }
});

test('both continuation policies clone the same state and repeat exactly', async () => {
  const source = await sampleIncumbentRound(config, choose),
    sample = source.samples[0];
  const original = structuredClone(sample);
  for (const mode of ['incumbent', 'teacher']) {
    const a = await incumbentBranch(sample, sample.index, source, mode, choose);
    const b = await incumbentBranch(sample, sample.index, source, mode, choose);
    assert.deepEqual(a, b);
    assert.deepEqual(sample, original);
    assert.ok(Number.isFinite(a.value) && a.moves <= 2000);
  }
  await assert.rejects(
    incumbentBranch(
      sample,
      sample.index,
      { ...source, deadline: 1 },
      'incumbent',
      choose,
    ),
    /deadline/,
  );
  await assert.rejects(
    incumbentBranch(
      sample,
      sample.index,
      { ...source, side: 1 - source.side },
      'teacher',
      choose,
    ),
    /controlled team/,
  );
});

test('label arms share every non-outcome field and anchors use an independent namespace', async () => {
  for (let seed = 0; seed < 7; seed++) {
    const result = await generateIncumbentRound(
      { ...config, seed, kind: 'pairs', maxSamples: 1 },
      choose,
    );
    assert.equal(result.groups.length, 1);
    for (const group of result.groups) {
      const { returnA: _a, returnB: _b, ...incumbent } = group.incumbent;
      const { returnA: _c, returnB: _d, ...teacher } = group.teacher;
      assert.deepEqual(teacher, incumbent);
      assert.equal(incumbent.rowA.length, 223);
      assert.notDeepEqual(
        incumbent.rowA.slice(0, 221),
        incumbent.rowB.slice(0, 221),
      );
      assert.ok(
        ['self', 'partner', 'opponent', 'none'].includes(group.callRole),
      );
      assert.deepEqual(Object.keys(incumbent).sort(), [
        'roundId',
        'rowA',
        'rowB',
        'scenario',
        'seat',
      ]);
    }
  }
  const anchors = await generateIncumbentRound(
    {
      ...config,
      namespace: config.namespace + ':anchor-train',
      kind: 'anchors',
    },
    choose,
  );
  assert.equal(anchors.groups.length, 2);
  for (const row of anchors.groups) {
    assert.ok(row.roundId.startsWith(config.namespace + ':anchor-train:'));
    assert.equal(row.chosen.length, 223);
    assert.ok(row.chosen[221] <= row.other[221]);
  }
});
