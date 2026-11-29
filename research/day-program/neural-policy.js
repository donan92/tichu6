import { botAction } from '../../src/game.js';
import { createChooser } from './policy.js';
import { calibratedPolicy } from './declaration-policy.js';
import {
  FEATURE_COUNT,
  FEATURE_VERSION,
  featureBuilder,
} from './neural-features.js';

/** Portable CPU inference for actual-engine evaluation; never imported by production yet. */
export function predictor(model) {
  const sizes = [FEATURE_COUNT, 256, 128, 64, 1];
  if (
    model.featureVersion !== FEATURE_VERSION ||
    model.layers?.length !== 4 ||
    model.mean?.length !== FEATURE_COUNT ||
    model.scale?.length !== FEATURE_COUNT ||
    !model.mean.every(Number.isFinite) ||
    !model.scale.every((n) => Number.isFinite(n) && n >= 0.05 - 1e-8)
  )
    throw TypeError('Invalid choice network normalization');
  const layers = model.layers.map((layer, index) => {
    if (
      layer.weight?.length !== sizes[index + 1] ||
      layer.bias?.length !== sizes[index + 1] ||
      !layer.bias.every(Number.isFinite) ||
      layer.weight.some(
        (row) => row.length !== sizes[index] || !row.every(Number.isFinite),
      )
    )
      throw TypeError('Invalid choice network layer');
    return {
      weight: layer.weight.map((row) => Float64Array.from(row)),
      bias: Float64Array.from(layer.bias),
    };
  });
  const mean = Float64Array.from(model.mean),
    scale = Float64Array.from(model.scale);
  return (features) => {
    if (features.length !== FEATURE_COUNT || !features.every(Number.isFinite))
      throw TypeError('Invalid choice input');
    let values = Float64Array.from(
      features,
      (value, i) => (value - mean[i]) / scale[i],
    );
    for (let i = 0; i < layers.length; i++) {
      const { weight, bias } = layers[i],
        output = new Float64Array(bias.length);
      for (let target = 0; target < bias.length; target++) {
        let value = bias[target];
        const row = weight[target];
        for (let source = 0; source < values.length; source++)
          value += values[source] * row[source];
        output[target] = i === layers.length - 1 ? value : Math.tanh(value);
      }
      values = output;
    }
    const points = values[0] * 400;
    if (!Number.isFinite(points)) throw Error('Nonfinite choice prediction');
    return points;
  };
}

export function neuralPolicy(model, parameters, threshold = 0, declarations) {
  const chooser = neuralChooser(model, parameters, threshold);
  const action = (state, seat, { allowDeclarations = true } = {}) =>
    botAction(state, seat, {
      allowDeclarations,
      chooseOption: chooser(state, seat),
    });
  return declarations === undefined
    ? action
    : calibratedPolicy(action, declarations);
}

/** The same chooser is used by policy execution and counterfactual collection. */
export function neuralChooser(model, parameters, threshold = 0) {
  if (!Number.isFinite(threshold) || threshold < 0)
    throw TypeError('Invalid threshold');
  const predict = predictor(model),
    reference = createChooser(parameters);
  return (state, seat) => (hand, shapes, options, context) => {
    const base = reference(hand, shapes, options, context);
    if (options.length < 2) return base;
    const encode = featureBuilder(state, seat, shapes);
    const baseValue = predict(encode(base));
    let best = base,
      bestValue = baseValue + threshold;
    for (const option of options)
      if (option !== base) {
        const value = predict(encode(option));
        if (value > bestValue) {
          best = option;
          bestValue = value;
        }
      }
    return best;
  };
}
