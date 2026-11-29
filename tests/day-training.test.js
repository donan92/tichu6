import test from 'node:test';
import assert from 'node:assert/strict';
import * as tf from '@tensorflow/tfjs';
import { newGame, startRound } from '../src/game.js';
import {
  features,
  makeModel,
  optionsFor,
  trainBatch,
} from '../research/dmc/policy.mjs';
import {
  deal,
  observation,
  round,
  imitate,
  optimizerState,
  restoreOptimizer,
} from '../research/day/experiment.mjs';

test('day experiment partitions deals by namespace and hides opponent identities', () => {
  assert.deepEqual(deal('train', 1), deal('train', 1));
  assert.notDeepEqual(deal('train', 1), deal('validation', 1));
  assert.notDeepEqual(deal('validation', 1), deal('sealed-final', 1));
  const s = startRound(newGame(), deal('test', 4));
  s.phase = 'play';
  const visible = observation(s, 0);
  assert.equal(visible.hands[1].length, 18);
  assert.ok(visible.hands[1].every((c) => c === null));
  assert.equal('exchanges' in visible, false);
  assert.equal('trickHistory' in visible, false);
  const o = optionsFor(visible, 0)[0];
  assert.deepEqual(features(visible, 0, o), features(s, 0, o));
});

test('teacher round obeys current engine and imitation actually changes weights', () => {
  const data = round({ namespace: 'unit-imitation', seed: 1, imitation: true });
  assert.equal(data.delta.length, 2);
  assert.ok(data.demonstrations.length > 0);
  const model = makeModel(411),
    optimizer = tf.train.adam(0.0003);
  try {
    const before = Array.from(model.getWeights()[0].dataSync());
    assert.ok(
      Number.isFinite(
        imitate(model, optimizer, data.demonstrations.slice(0, 2)),
      ),
    );
    assert.notDeepEqual(Array.from(model.getWeights()[0].dataSync()), before);
    const retained = tf.memory().numTensors;
    for (let i = 0; i < 3; i++)
      imitate(model, optimizer, data.demonstrations.slice(0, 2));
    assert.equal(tf.memory().numTensors, retained);
  } finally {
    optimizer.dispose();
    model.dispose();
  }
});

test('Adam checkpoint restores the next update and does not leak moment tensors', async () => {
  const a = makeModel(411),
    b = makeModel(411);
  const oa = tf.train.adam(0.0003),
    ob = tf.train.adam(0.0003);
  const s = startRound(newGame(), deal('unit-optimizer', 2));
  s.phase = 'play';
  const samples = [{ row: features(s, 0, optionsFor(s, 0)[0]), team: 0 }];
  try {
    trainBatch(a, oa, samples, [100, -100]);
    b.setWeights(a.getWeights());
    const memory = tf.memory().numTensors;
    const state = await optimizerState(oa);
    await optimizerState(oa);
    assert.equal(tf.memory().numTensors, memory);
    await restoreOptimizer(ob, state);
    trainBatch(a, oa, samples, [-100, 100]);
    trainBatch(b, ob, samples, [-100, 100]);
    const aw = a.getWeights(),
      bw = b.getWeights();
    for (let i = 0; i < aw.length; i++) {
      const av = aw[i].dataSync(),
        bv = bw[i].dataSync();
      assert.ok(av.every((v, j) => Math.abs(v - bv[j]) < 1e-6));
    }
  } finally {
    oa.dispose();
    ob.dispose();
    a.dispose();
    b.dispose();
  }
});

test('parallel worker preserves serial DMC weights and Adam updates', async () => {
  const { ModelWorker, exportWeights } =
    await import('../research/day/parallel.mjs');
  const model = makeModel(411),
    optimizer = tf.train.adam(0.0003);
  const worker = new ModelWorker();
  try {
    await worker.call('init', {
      seed: 411,
      learningRate: 0.0003,
      weights: exportWeights(model),
      optimizer: await optimizerState(optimizer),
    });
    for (let seed = 0; seed < 2; seed++) {
      const args = {
        namespace: 'worker-parity',
        seed,
        modelTeam: seed % 2,
        opponent: 'production',
        epsilon: 0.1,
      };
      const game = round({ ...args, model });
      const loss = trainBatch(model, optimizer, game.samples, game.delta);
      const actual = await worker.call('train', args);
      assert.equal(actual.moves, game.moves);
      assert.equal(actual.loss, loss);
      assert.deepEqual(actual.weights, exportWeights(model));
    }
    const moments = (entries) =>
      entries.map(({ shape, dtype, data }) => ({ shape, dtype, data }));
    assert.deepEqual(
      moments(await worker.call('optimizer')),
      moments(await optimizerState(optimizer)),
    );
  } finally {
    await worker.close();
    optimizer.dispose();
    model.dispose();
  }
});
