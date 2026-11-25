import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { playBombRound } from '../research/torch/bomb-actor.mjs';
import { playStructureRound } from '../research/torch/structure-actor.mjs';

const task = {
  id: 0,
  kind: 'evaluation',
  model: 'calibrated-zero-reserve',
  modelTeam: 0,
  modelSeats: 3,
  opponent: 'baseline',
  namespace: 'bomb-adapter-parity',
  seed: 0,
  callScenarios: true,
  behaviorMetrics: true,
};
const comparable = ({ timings: _timings, ...result }) => result;

function predictor(width, transcript) {
  return async ({ rows }) => {
    const buffer = Buffer.from(rows, 'base64');
    assert.equal(buffer.length % (width * 4), 0);
    const values = new Float32Array(
      buffer.buffer,
      buffer.byteOffset,
      buffer.byteLength / 4,
    );
    const baseRows = [],
      scores = [];
    for (let offset = 0; offset < values.length; offset += width) {
      const row = Array.from(values.subarray(offset, offset + 222));
      if (width === 223) assert.ok([0, 1].includes(values[offset + 222]));
      baseRows.push(row);
      // A nonzero residual head must survive the extra, zero-weight input.
      scores.push(
        -row.slice(52, 104).reduce((sum, n) => sum + n, 0) - row[221],
      );
    }
    const index = scores.indexOf(Math.max(...scores));
    transcript.update(JSON.stringify({ baseRows, index }));
    return { index };
  };
}

test('zero reserve adapter preserves all 222 inputs, choices and outcomes across call contexts', async () => {
  for (let seed = 0; seed < 7; seed++) {
    for (const modelTeam of [0, 1]) {
      const state = { ...task, seed, modelTeam };
      const priorHash = createHash('sha256');
      const reserveHash = createHash('sha256');
      const prior = await playStructureRound(state, predictor(222, priorHash));
      const reserve = await playBombRound(state, predictor(223, reserveHash));
      assert.equal(priorHash.digest('hex'), reserveHash.digest('hex'));
      assert.deepEqual(comparable(reserve), comparable(prior));
      assert.equal(reserve.rows, null);
      assert.deepEqual(reserve.targets, []);
    }
  }
});

test('bomb teacher reference remains local and shares the original action adapter', async () => {
  const state = { ...task, seed: 4, teacherReference: true };
  const forbidden = () => {
    throw Error('Teacher reference must not request inference');
  };
  const previous = await playStructureRound(state, forbidden);
  const reserve = await playBombRound(state, forbidden);
  assert.deepEqual(comparable(reserve), comparable(previous));
  assert.equal(reserve.timings.predictionCalls, 0);
});

test('bomb wrapper cannot enable training or bypass strict evaluation task flags', async () => {
  for (const change of [{ kind: 'train' }, { teacherReference: 'yes' }])
    await assert.rejects(
      playBombRound({ ...task, ...change }, () => {}),
      /evaluation task/,
    );
});
