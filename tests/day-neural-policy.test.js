import test from 'node:test';
import assert from 'node:assert/strict';
import {
  predictor,
  neuralPolicy,
} from '../research/day-program/neural-policy.js';
import { BASELINE } from '../research/day-program/policy.js';
import { generateChoices } from '../research/day-program/choice-data.mjs';
import { botAction } from '../src/game.js';

function zeroModel() {
  const sizes = [401, 256, 128, 64, 1];
  return {
    featureVersion: 'day-choice-public-v1',
    mean: Array(401).fill(0),
    scale: Array(401).fill(1),
    layers: sizes.slice(1).map((size, index) => ({
      bias: Array(size).fill(0),
      weight: Array.from({ length: size }, () => Array(sizes[index]).fill(0)),
    })),
  };
}

test('portable neural layers and normalization produce the expected numeric result', () => {
  const model = zeroModel();
  model.mean[0] = 1;
  model.scale[0] = 2;
  for (const layer of model.layers) layer.weight[0][0] = 1;
  model.layers[3].bias[0] = 0.5;
  const input = Array(401).fill(0);
  input[0] = 3;
  assert.ok(
    Math.abs(
      predictor(model)(input) -
        (Math.tanh(Math.tanh(Math.tanh(1))) + 0.5) * 400,
    ) < 1e-10,
  );
  model.layers[0].weight[0][0] = Infinity;
  assert.throws(() => predictor(model), /Invalid/);
});

test('neutral neural scores preserve the actual reference action and reject bad inputs', () => {
  const policy = neuralPolicy(zeroModel(), BASELINE);
  const game = generateChoices({
    namespace: 'unit-neural-policy',
    game: 0,
    parameters: BASELINE,
    audit: true,
  });
  for (const sample of game.samples)
    assert.deepEqual(
      policy(sample.state, sample.seat),
      botAction(sample.state, sample.seat),
    );
  assert.throws(() => predictor(zeroModel())([NaN]), /Invalid/);
  assert.throws(() => neuralPolicy(zeroModel(), BASELINE, -1), /threshold/);
});

test('prepared prefixes preserve exact arithmetic and reject cross-hand reuse or malformed prefixes', () => {
  const model = zeroModel();
  for (const layer of model.layers)
    for (let target = 0; target < layer.bias.length; target++) {
      layer.bias[target] = ((target % 7) - 3) * 0.01;
      layer.weight[target] = layer.weight[target].map(
        (_, source) => (((source * 17 + target * 31) % 29) - 14) * 0.003,
      );
    }
  const predict = predictor(model);
  const input = Array.from({ length: 401 }, (_, i) => Math.sin(i));
  for (const count of [0, 1, 122, 401]) {
    const prepared = predict.withPrefix(input, count);
    for (let sample = 0; sample < 10; sample++) {
      const row = input.map((value, index) =>
        index < count ? value : Math.cos(index + sample),
      );
      assert.ok(Object.is(prepared(row), predict(row)));
    }
    if (count) {
      const wrong = [...input];
      wrong[0] = -0;
      assert.throws(() => prepared(wrong), /Changed.*prefix/);
    }
  }
  for (const count of [-1, 402, 0.5, NaN])
    assert.throws(() => predict.withPrefix(input, count), /prefix length/);
  const prepared = predict.withPrefix(input, 122);
  input[0] = 0.5;
  assert.throws(() => prepared(input), /Changed.*prefix/);
  assert.throws(() => predict.withPrefix([NaN], 0), /Invalid choice input/);
});
